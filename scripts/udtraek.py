"""Udtræk af ministeriets udligningstal for 2027 fra PDF til CSV.

Kilde: Økonomi- og Indenrigsministeriet, "Tabeller vedr. kommunal udligning
og generelle tilskud 2027" (juli 2026). Se KILDE_URL nedenfor.

Scriptet læser tre tabeller for alle 98 kommuner:
  - Samletabel 1: Det generelle kommunale udligningssystem (11 kolonner, 1.000 kr.)
  - Tabel 2: Data til opgørelse af beskatningsgrundlag (10 kolonner)
  - Tabel 3.1: Data vedr. udgiftsbehov (5 kolonner)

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
}

# Kolonner, der er gennemsnit eller satser, og derfor ikke kan summeres.
IKKE_SUMMERBARE = {
    "udskrivningsprocent",
    "beskatningsgrundlag_pr_indbygger_1000kr",
    "udgiftsbehov_pr_indbygger_kr",
}

KOMMUNE_RAEKKE = re.compile(r"^(\d{3}) (\S+(?: \S+)*?) ((?:-?[\d.]+(?:,\d+)? ?)+)$")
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
        for linje in tekst.splitlines():
            linje = linje.strip()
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

    # Kildeoplysninger ved siden af datafilen (bruges på siden om metode og kilder).
    sha = hashlib.sha256(Path(pdf_sti).read_bytes()).hexdigest()
    kilde = {
        "kilde": "Økonomi- og Indenrigsministeriet: Tabeller vedr. kommunal udligning "
                 "og generelle tilskud 2027 (juli 2026)",
        "url": KILDE_URL,
        "side": KILDE_SIDE,
        "tabeller": ["Samletabel 1", "Tabel 2", "Tabel 3.1"],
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
