"""Udtræk af ministeriets udligningstal for 2027 fra PDF til CSV.

Kilde: Økonomi- og Indenrigsministeriet, "Tabeller vedr. kommunal udligning
og generelle tilskud 2027" (juli 2026). Se KILDE_URL nedenfor.

Scriptet læser tre tabeller for alle 98 kommuner:
  - Samletabel 1: Det generelle kommunale udligningssystem (11 kolonner, 1.000 kr.)
  - Tabel 2: Data til opgørelse af beskatningsgrundlag (10 kolonner)
  - Tabel 3.1: Data vedr. udgiftsbehov (5 kolonner)
  - Tabel 3.2: Data vedr. socioøkonomiske udgiftsbehov (18 kriterier + indeks)
  - Tabel 1.3: Vægtene for de 18 kriterier (til data/sociale-vaegte-2027.csv)

og skriver dem til data/udligning-2027.csv (én række pr. kommune).

Kontroller (scriptet stopper med fejl, hvis én af dem fejler):
  1. Hver tabel har præcis 98 kommuner, og det er de samme kommuner.
  2. For hver kolonne passer summen over kommunerne med ministeriets
     række "HELE LANDET". Samletabel 1 skal passe præcist. I tabel 2 og 3.1
     afrunder ministeriet hver kommune for sig, så der tillades en
     afrundingsforskel på højst en halv enhed pr. kommune (49).
  3. Samlet udligning (kolonne 11) summer til 0 for hele landet.
  4. Kolonne 11 = summen af kolonne 1-10 for hver kommune.
  5. Udgiftsbehov i alt = socioøkonomisk + aldersbestemt (+-1 for afrunding).
  6. Indbyggertal er ens i tabel 2 og tabel 3.1.

Brug:
    python scripts/udtraek.py [sti-til-pdf] [sti-til-csv]

Kræver: pdfplumber (pip install pdfplumber).
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from pathlib import Path

import pdfplumber

RODMAPPE = Path(__file__).resolve().parent.parent
STANDARD_PDF = RODMAPPE / "kilder" / "3-tabeller-vedr-kommunal-udligning-og-generelle-tilskud-2027.pdf"
STANDARD_CSV = RODMAPPE / "data" / "udligning-2027.csv"
KILDE_URL = (
    "https://www.oim.dk/Media/639245825202058054/"
    "3-tabeller-vedr-kommunal-udligning-og-generelle-tilskud-2027.pdf"
)
KILDE_SIDE = (
    "https://www.oim.dk/publikationer/oekonomiske-publikationer/2026/jul/"
    "tilskud-og-udligning-for-kommuner-i-2027"
)
ANTAL_KOMMUNER = 98

# Hver tabel: titel, som siden starter med, og kolonnenavne i rækkefølge.
TABELLER = {
    "samletabel1": {
        "titel": "Samletabel 1. Det generelle kommunale udligningssystem for 2027",
        "kolonner": [
            "udligning_beskatningsgrundlag_1000kr",          # (1)
            "tillaeg_lavt_beskatningsgrundlag_1000kr",       # (2)
            "tillaeg_hoejt_beskatningsgrundlag_1000kr",      # (3)
            "finansiering_tillaeg_beskatningsgrundlag_1000kr",  # (4)
            "overudligning_1000kr",                          # (5)
            "korrektion_overudligning_1000kr",               # (6)
            "udligning_udgiftsbehov_1000kr",                 # (7)
            "tillaeg_hoejt_udgiftsbehov_1000kr",             # (8)
            "finansiering_tillaeg_udgiftsbehov_1000kr",      # (9)
            "saerlig_kompensation_1000kr",                   # (10)
            "samlet_udligning_1000kr",                       # (11)
        ],
    },
    "tabel2": {
        "titel": "Tabel 2. Data til opgørelse af beskatningsgrundlag 2027",
        "kolonner": [
            "udskrivningsprocent",                           # (1)
            "indkomstskat_1000kr",                           # (2)
            "udskrivningsgrundlag_1000kr",                   # (3)
            "grundvaerdier_produktionsjord_1000kr",          # (4)
            "bidrag_produktionsjord_1000kr",                 # (5)
            "grundvaerdier_oevrige_ejendomme_1000kr",        # (6)
            "bidrag_oevrige_ejendomme_1000kr",               # (7)
            "beskatningsgrundlag_1000kr",                    # (8)
            "indbyggere_tabel2",                             # (9)
            "beskatningsgrundlag_pr_indbygger_1000kr",       # (10)
        ],
    },
    "tabel3": {
        "titel": "Tabel 3.1. Data vedr. udgiftsbehov 2027",
        "kolonner": [
            "udgiftsbehov_socialt_1000kr",                   # (1) socioøkonomisk
            "udgiftsbehov_alder_1000kr",                     # (2) aldersbestemt
            "udgiftsbehov_i_alt_1000kr",                     # (3)
            "indbyggere",                                    # (4)
            "udgiftsbehov_pr_indbygger_kr",                  # (5)
        ],
    },
    "tabel32": {
        "titel": "Tabel 3.2. Data vedr. socioøkonomiske udgiftsbehov 2027",
        # Samme rækkefølge som vægtene i tabel 1.3, pkt. 02-19.
        "kolonner": [
            "krit_uden_beskaeftigelse",                      # (1)
            "krit_uden_erhvervsuddannelse",                  # (2)
            "krit_billige_boliger",                          # (3)
            "krit_psykiatriske_patienter",                   # (4)
            "krit_almene_familieboliger",                    # (5)
            "krit_boern_kort_uddannelse",                    # (6)
            "krit_enlige_over_65",                           # (7)
            "krit_lav_indkomst",                             # (8)
            "krit_handicappede",                             # (9)
            "krit_indvandrere",                              # (10)
            "krit_grundniveau",                              # (11)
            "krit_boern_enlige_forsoergere",                 # (12)
            "krit_boern_flyttet_tre_gange",                  # (13)
            "krit_afstand_arbejdspladser",                   # (14)
            "krit_regional_ledighed",                        # (15)
            "krit_begraenset_erhvervserfaring",              # (16)
            "krit_befolkningstaethed",                       # (17)
            "krit_lav_middellevetid",                        # (18)
            "socialt_indeks",                                # (19) hele landet = 100
        ],
    },
    "tabel33": {
        "titel": "Tabel 3.3. Data vedr. aldersbestemte udgiftsbehov 2027",
        # Samme rækkefølge som enhedsbeløbene i tabel 1.2, pkt. 06-21.
        "kolonner": [
            "alder_00_05", "alder_06_16", "alder_17_19", "alder_20_24",   # (1)-(4)
            "alder_25_29", "alder_30_34", "alder_35_39", "alder_40_44",   # (5)-(8)
            "alder_45_49", "alder_50_54", "alder_55_59", "alder_60_64",   # (9)-(12)
            "alder_65_74", "alder_75_84", "alder_85_",                    # (13)-(15)
            "nedgang_befolkning",                            # (16) 3-års gennemsnit
            "udgiftsbehov_alder_t33_1000kr",                 # (17) kontrol mod tabel 3.1
        ],
    },
}

# Vægtene i tabel 1.3 (pkt. 02-19) hører til kolonnerne i tabel 3.2 i samme rækkefølge.
VAEGT_TITEL = "Tabel 1.3. Grundparametre 2027"
VAEGT_RAEKKE = re.compile(r"^(\d\d)\. Vægt: (.+?) (\d+,\d+)$")

# Aldersvægte og enhedsbeløb i tabel 1.2 (pkt. 06-21) hører til kolonnerne i tabel 3.3.
BELOEB_TITEL = "Tabel 1.2. Grundparametre 2027"
BELOEB_RAEKKE = re.compile(r"^(\d\d)\. Vægt / Enhedsbeløb: (.+?) (\d+,\d+) ([\d.]+,\d+)$")

# Kolonner, der er gennemsnit eller satser, og derfor ikke kan summeres.
IKKE_SUMMERBARE = {
    "udskrivningsprocent",
    "beskatningsgrundlag_pr_indbygger_1000kr",
    "udgiftsbehov_pr_indbygger_kr",
    "socialt_indeks",
}

KOMMUNE_RAEKKE = re.compile(r"^(\d{3}) (\S+(?: \S+)*?) ((?:-?[\d.]+(?:,\d+)? ?)+)$")
DELT_NAVN = re.compile(r"^\d{3} [^\d\s][^\d]*$")
LANDS_RAEKKE = re.compile(r"^HELE LANDET ((?:-?[\d.]+(?:,\d+)? ?)+)$")


class KontrolFejl(Exception):
    """Et tal passer ikke. Scriptet stopper hellere end at skrive forkerte data."""


def tal(tekst: str) -> int | float:
    """Dansk talformat til Python: '1.234.567' -> 1234567, '25,05' -> 25.05."""
    renset = tekst.replace(".", "").replace(",", ".")
    return float(renset) if "." in renset else int(renset)


def laes_tabel(pdf, titel: str, kolonner: list[str]) -> tuple[dict, dict]:
    """Returnerer (kommuner, hele_landet) for alle sider, der starter med titel."""
    kommuner: dict[str, dict] = {}
    hele_landet: dict | None = None
    sider = 0
    for side in pdf.pages:
        tekst = side.extract_text() or ""
        if not tekst.startswith(titel):
            continue
        sider += 1
        linjer = [l.strip() for l in tekst.splitlines()]
        # Lange kommunenavne kan være brudt over to linjer, fx "400 Bornholms" / "kommune 2.550 ...".
        samlet = []
        for linje in linjer:
            if samlet and DELT_NAVN.match(samlet[-1]):
                samlet[-1] = samlet[-1] + " " + linje
            else:
                samlet.append(linje)
        for linje in samlet:
            if m := KOMMUNE_RAEKKE.match(linje):
                kode, navn, talstreng = m.groups()
                vaerdier = [tal(t) for t in talstreng.split()]
                if len(vaerdier) != len(kolonner):
                    raise KontrolFejl(
                        f"{titel}: {kode} {navn} har {len(vaerdier)} tal, ventede {len(kolonner)}"
                    )
                if kode in kommuner:
                    raise KontrolFejl(f"{titel}: kommune {kode} optræder to gange")
                kommuner[kode] = {"navn": navn, **dict(zip(kolonner, vaerdier))}
            elif m := LANDS_RAEKKE.match(linje):
                vaerdier = [tal(t) for t in m.group(1).split()]
                if len(vaerdier) != len(kolonner):
                    raise KontrolFejl(f"{titel}: HELE LANDET har {len(vaerdier)} tal")
                hele_landet = dict(zip(kolonner, vaerdier))
    if sider == 0:
        raise KontrolFejl(f"Fandt ingen sider med titlen '{titel}'")
    if hele_landet is None:
        raise KontrolFejl(f"{titel}: fandt ikke rækken HELE LANDET")
    return kommuner, hele_landet


def find_regioner(pdf, titel: str) -> dict[str, str]:
    """Kommunekode -> region, ud fra 'REGION,X'-rækkerne i samletabel 1."""
    region = ""
    regioner = {}
    for side in pdf.pages:
        tekst = side.extract_text() or ""
        if not tekst.startswith(titel):
            continue
        for linje in tekst.splitlines():
            if linje.startswith("REGION,"):
                region = "Region " + linje.split()[0].split(",", 1)[1].capitalize()
            elif m := KOMMUNE_RAEKKE.match(linje.strip()):
                regioner[m.group(1)] = region
    return regioner


def laes_vaegte(pdf) -> list[dict]:
    """De 18 sociale vægte fra tabel 1.3, koblet til kolonnerne i tabel 3.2."""
    vaegte = []
    for side in pdf.pages:
        tekst = side.extract_text() or ""
        if VAEGT_TITEL not in tekst:
            continue
        for linje in tekst.splitlines():
            if (m := VAEGT_RAEKKE.match(linje.strip())) and "i alt" not in m.group(2):
                vaegte.append({"punkt": m.group(1), "tekst": m.group(2), "vaegt_pct": tal(m.group(3))})
        break
    kol = TABELLER["tabel32"]["kolonner"][:18]
    if len(vaegte) != len(kol):
        raise KontrolFejl(f"Tabel 1.3: fandt {len(vaegte)} vægte, ventede {len(kol)}")
    if abs(sum(v["vaegt_pct"] for v in vaegte) - 100) > 1e-9:
        raise KontrolFejl("Tabel 1.3: vægtene summer ikke til 100")
    for v, k in zip(vaegte, kol):
        v["kolonne"] = k
    return vaegte


def laes_beloeb(pdf) -> list[dict]:
    """De 16 aldersvægte og enhedsbeløb fra tabel 1.2, koblet til kolonnerne i tabel 3.3."""
    beloeb = []
    for side in pdf.pages:
        tekst = side.extract_text() or ""
        if BELOEB_TITEL not in tekst:
            continue
        for linje in tekst.splitlines():
            if m := BELOEB_RAEKKE.match(linje.strip()):
                beloeb.append({"punkt": m.group(1), "tekst": m.group(2),
                               "aldersvaegt": tal(m.group(3)), "enhedsbeloeb_kr": tal(m.group(4))})
        break
    kol = TABELLER["tabel33"]["kolonner"][:16]
    if len(beloeb) != len(kol):
        raise KontrolFejl(f"Tabel 1.2: fandt {len(beloeb)} enhedsbeløb, ventede {len(kol)}")
    if abs(sum(b["aldersvaegt"] for b in beloeb) - 1) > 1e-3:
        raise KontrolFejl("Tabel 1.2: aldersvægtene summer ikke til 1")
    for b, k in zip(beloeb, kol):
        b["kolonne"] = k
    return beloeb


def kontroller(tabeller: dict) -> None:
    """Alle kontroller. Kaster KontrolFejl ved første afvigelse."""
    koder = None
    for navn, (kommuner, hele_landet) in tabeller.items():
        # 1. Antal og samme kommuner
        if len(kommuner) != ANTAL_KOMMUNER:
            raise KontrolFejl(f"{navn}: {len(kommuner)} kommuner, ventede {ANTAL_KOMMUNER}")
        if koder is None:
            koder = set(kommuner)
        elif set(kommuner) != koder:
            raise KontrolFejl(f"{navn}: kommunelisten afviger fra samletabel 1")
        # 2. Kolonnesummer = HELE LANDET
        for kol, total in hele_landet.items():
            if kol in IKKE_SUMMERBARE:
                continue
            summen = sum(k[kol] for k in kommuner.values())
            tolerance = 0 if navn == "samletabel1" else ANTAL_KOMMUNER // 2
            if abs(summen - total) > tolerance:
                raise KontrolFejl(
                    f"{navn}, {kol}: summen af kommunerne er {summen}, "
                    f"ministeriets total er {total}"
                )

    st1, st1_land = tabeller["samletabel1"]
    # 3. Udligningen summer til 0
    if st1_land["samlet_udligning_1000kr"] != 0:
        raise KontrolFejl("Samlet udligning for hele landet er ikke 0")
    # 4. Kolonne 11 = sum af kolonne 1-10
    kol = TABELLER["samletabel1"]["kolonner"]
    for kode, k in st1.items():
        if sum(k[c] for c in kol[:10]) != k[kol[10]]:
            raise KontrolFejl(f"Samletabel 1, {kode}: kolonne 1-10 summer ikke til kolonne 11")

    t3, _ = tabeller["tabel3"]
    t2, _ = tabeller["tabel2"]
    for kode in t3:
        # 5. Udgiftsbehov i alt = socialt + alder (ministeriet afrunder hver for sig)
        a = t3[kode]
        if abs(a["udgiftsbehov_socialt_1000kr"] + a["udgiftsbehov_alder_1000kr"]
               - a["udgiftsbehov_i_alt_1000kr"]) > 1:
            raise KontrolFejl(f"Tabel 3.1, {kode}: udgiftsbehov i alt passer ikke")
        # 6. Samme indbyggertal
        if t2[kode]["indbyggere_tabel2"] != a["indbyggere"]:
            raise KontrolFejl(f"{kode}: indbyggertal afviger mellem tabel 2 og 3.1")


def main(pdf_sti: Path = STANDARD_PDF, csv_sti: Path = STANDARD_CSV) -> list[dict]:
    with pdfplumber.open(pdf_sti) as pdf:
        tabeller = {
            navn: laes_tabel(pdf, t["titel"], t["kolonner"]) for navn, t in TABELLER.items()
        }
        regioner = find_regioner(pdf, TABELLER["samletabel1"]["titel"])
        vaegte = laes_vaegte(pdf)
        beloeb = laes_beloeb(pdf)

    kontroller(tabeller)

    raekker = []
    st1, _ = tabeller["samletabel1"]
    for kode in sorted(st1):
        raekke = {"kommunekode": kode, "kommune": st1[kode]["navn"], "region": regioner[kode]}
        for navn in TABELLER:
            data = dict(tabeller[navn][0][kode])
            data.pop("navn")
            raekke.update(data)
        raekke.pop("indbyggere_tabel2")  # kontrolleret ens med tabel 3.1
        if abs(raekke.pop("udgiftsbehov_alder_t33_1000kr") - raekke["udgiftsbehov_alder_1000kr"]) > 1:
            raise KontrolFejl(f"{kode}: aldersbestemt udgiftsbehov afviger mellem tabel 3.1 og 3.3")
        # Afledt tal: samlet udligning pr. indbygger i hele kroner.
        raekke["samlet_udligning_pr_indbygger_kr"] = round(
            raekke["samlet_udligning_1000kr"] * 1000 / raekke["indbyggere"]
        )
        raekker.append(raekke)

    csv_sti.parent.mkdir(parents=True, exist_ok=True)
    with open(csv_sti, "w", newline="", encoding="utf-8") as f:
        skriver = csv.DictWriter(f, fieldnames=list(raekker[0]))
        skriver.writeheader()
        skriver.writerows(raekker)

    with open(csv_sti.with_name("sociale-vaegte-2027.csv"), "w", newline="", encoding="utf-8") as f:
        skriver = csv.DictWriter(f, fieldnames=["kolonne", "punkt", "tekst", "vaegt_pct"])
        skriver.writeheader()
        skriver.writerows(vaegte)
    with open(csv_sti.with_name("alders-beloeb-2027.csv"), "w", newline="", encoding="utf-8") as f:
        skriver = csv.DictWriter(f, fieldnames=["kolonne", "punkt", "tekst", "aldersvaegt", "enhedsbeloeb_kr"])
        skriver.writeheader()
        skriver.writerows(beloeb)

    # Kildeoplysninger ved siden af datafilen (bruges på siden om metode og kilder).
    sha = hashlib.sha256(Path(pdf_sti).read_bytes()).hexdigest()
    kilde = {
        "kilde": "Økonomi- og Indenrigsministeriet: Tabeller vedr. kommunal udligning "
                 "og generelle tilskud 2027 (juli 2026)",
        "url": KILDE_URL,
        "side": KILDE_SIDE,
        "tabeller": ["Samletabel 1", "Tabel 2", "Tabel 3.1", "Tabel 3.2", "Tabel 1.3 (vægte)"],
        "pdf_sha256": sha,
        "antal_kommuner": len(raekker),
        "afledte_kolonner": {
            "region": "Fra REGION-rækkerne i samletabel 1",
            "samlet_udligning_pr_indbygger_kr":
                "samlet_udligning_1000kr * 1000 / indbyggere, afrundet til hele kroner",
        },
    }
    csv_sti.with_suffix(".kilde.json").write_text(
        json.dumps(kilde, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"OK: {len(raekker)} kommuner skrevet til {csv_sti}. Alle kontroller bestået.")
    return raekker


if __name__ == "__main__":
    argumenter = [Path(a) for a in sys.argv[1:3]]
    try:
        main(*argumenter)
    except KontrolFejl as fejl:
        print(f"STOP: {fejl}", file=sys.stderr)
        sys.exit(1)
