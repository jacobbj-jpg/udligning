"""Ren statistisk udligningsmodel (målepunkt, ikke forslag).

Spørgsmål: Hvis vægtene i udgiftsbehovet blev sat ud fra, hvad kommunerne
faktisk bruger, i stedet for ud fra politiske aftaler, hvordan ville
udligningen af udgiftsbehov så se ud?

Metode (åben og uden egne valg af kriterier):
- Samme kriterier som loven: lovens aldersbestemte udgiftsbehov (tabel 3.1)
  og de 18 sociale kriterier (tabel 3.2).
- Afhængig variabel: kommunernes budgetterede nettodriftsudgifter 2026
  (Danmarks Statistik, BUDK32, hovedkonto 0-6, dranst 1+2).
- Vægtet regression pr. indbygger (vægt = indbyggertal), vægte kan ikke
  blive negative (ikke-negative mindste kvadrater).
- Kontrol for kommunens rigdom, så "kan bruge mere" ikke tælles som
  "har brug for mere". Hovedvariant: beskatningsgrundlag (tabel 2), som ikke
  selv afhænger af udligningen. Kontrollen sættes til landsgennemsnittet, når
  udgiftsbehovet beregnes. Norge kontrollerer for "frie inntekter" (KRD 2010);
  den variant (indkomstskat + samlet udligning) regnes som følsomhedstjek.
- To modeller: A "kun fordelingen": lovens aldersbeløb og sociale vægte
  beholdes, data afgør kun forholdet alder/socialt (lov: 67/33).
  B "alle vægte frie": hver af de 18 sociale vægte afgøres af data.
- Det statistiske udgiftsbehov skaleres til ministeriets samlede
  udgiftsbehov (476,3 mia. kr.), så kun fordelingen ændres.
- Udligning af udgiftsbehov = 93 % af forskellen til landsgennemsnittet
  (samletabel 1, kolonne 7). Tillæg for højt udgiftsbehov (kol. 8-9) er
  ikke med, hverken i loven eller i modellen, så sammenligningen er fair.
- Usikkerhed: 1.000 bootstrap-gentagelser (kommuner trukket med
  tilbagelægning). Spændet er 5-95 %.

Kør: python scripts/statistisk_model.py  (skriver data/statistisk-model-2027.csv)
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import lsq_linear

ROD = Path(__file__).resolve().parent.parent
DATA = ROD / "data"
UDLIGNINGSGRAD = 0.93
BOOTSTRAP = 1000


def indlaes():
    d = pd.read_csv(DATA / "udligning-2027.csv")
    u = pd.read_csv(DATA / "nettodrift-budget-2026.csv")
    d = d.merge(u, on="kommune", validate="one_to_one")
    if len(d) != 98:
        raise SystemExit(f"Forventede 98 kommuner, fik {len(d)}")
    vaegte = pd.read_csv(DATA / "sociale-vaegte-2027.csv")
    return d, vaegte


KONTROLLER = {
    "ingen": None,
    "beskatningsgrundlag": lambda d: d.beskatningsgrundlag_1000kr,
    "indtaegter_inkl_udligning": lambda d: d.indkomstskat_1000kr + d.samlet_udligning_1000kr,
}


def byg_matrix(d, vaegte, model="B", kontrol="beskatningsgrundlag"):
    """Søjle 0 = alder, søjle 1..k = sociale dele, sidste = kontrol (hvis valgt)."""
    n = d.indbyggere.to_numpy(float)
    social_pulje = d.udgiftsbehov_socialt_1000kr.sum()
    kol = [d.udgiftsbehov_alder_1000kr.to_numpy(float)]
    if model == "A":
        kol.append(d.udgiftsbehov_socialt_1000kr.to_numpy(float))
    else:
        # Hvert kriterium som kommunens andel af landet x hele den sociale pulje,
        # så koefficienterne direkte kan læses som vægte.
        for k in vaegte.kolonne:
            kol.append(d[k].to_numpy(float) / d[k].sum() * social_pulje)
    nedre = [0.0] * len(kol)
    if KONTROLLER[kontrol] is not None:
        ind = KONTROLLER[kontrol](d).to_numpy(float)
        kol.append(ind - n * ind.sum() / n.sum())
        nedre.append(-np.inf)
    return np.column_stack(kol), np.array(nedre), len(kol) - (KONTROLLER[kontrol] is not None)


def estimer(M, y, n, nedre, ix=None):
    ix = np.arange(len(y)) if ix is None else ix
    sw = np.sqrt(n[ix])
    return lsq_linear(M[ix] / sw[:, None], y[ix] / sw, bounds=(nedre, np.inf)).x


def r2(pred, y, n):
    m = np.average(y / n, weights=n)
    return 1 - np.sum(n * (y / n - pred / n) ** 2) / np.sum(n * (y / n - m) ** 2)


def udligning(behov, n):
    return UDLIGNINGSGRAD * (behov - n * behov.sum() / n.sum())


def behov_fra(b, M, k, total):
    behov = M[:, :k] @ b[:k]
    return behov * total / behov.sum(), (M[:, 1:k] @ b[1:k]).sum() / behov.sum()


def koer(d, vaegte, y, n, lov_udl, total, model, kontrol, bootstrap, seed=2027):
    M, nedre, k = byg_matrix(d, vaegte, model, kontrol)
    b = estimer(M, y, n, nedre)
    behov, socialandel = behov_fra(b, M, k, total)
    forskel = (udligning(behov, n) - lov_udl) / 1000  # mio. kr.
    rng = np.random.default_rng(seed)
    bs, bs_social, bs_vaegte = [], [], []
    for _ in range(bootstrap):
        bb = estimer(M, y, n, nedre, rng.integers(0, len(y), len(y)))
        be, sa = behov_fra(bb, M, k, total)
        bs.append((udligning(be, n) - lov_udl) / 1000)
        bs_social.append(sa)
        sv = bb[1:k].sum()
        bs_vaegte.append(bb[1:k] / sv * 100 if sv > 0 else np.zeros(k - 1))
    return dict(M=M, b=b, k=k, nedre=nedre, behov=behov, socialandel=socialandel,
                forskel=forskel, bs=np.array(bs), bs_social=np.array(bs_social),
                bs_vaegte=np.array(bs_vaegte))


def main():
    d, vaegte = indlaes()
    y = d.nettodriftsudgifter_budget2026_1000kr.to_numpy(float)
    n = d.indbyggere.to_numpy(float)
    lov_behov = d.udgiftsbehov_i_alt_1000kr.to_numpy(float)
    total = lov_behov.sum()
    lov_udl = udligning(lov_behov, n)
    r2_lov = r2(lov_behov * y.sum() / total, y, n)

    # Følsomhed: begge modeller x tre kontroller (uden bootstrap, undtagen hovedvarianterne)
    varianter, res = [], {}
    for model in ("A", "B"):
        for kontrol in KONTROLLER:
            hoved = kontrol == "beskatningsgrundlag"
            r = koer(d, vaegte, y, n, lov_udl, total, model, kontrol, BOOTSTRAP if hoved else 0)
            res[(model, kontrol)] = r
            f = r["forskel"]
            ix = {k: int(np.flatnonzero(d.kommune == k)[0]) for k in
                  ("København", "Gentofte", "Randers", "Lolland", "Ishøj")}
            varianter.append({
                "model": model, "kontrol": kontrol, "hovedvariant": hoved,
                "socialandel_pct": round(100 * r["socialandel"], 1),
                "forklaringsgrad_r2": round(r2(r["M"] @ r["b"], y, n), 3),
                "flyttet_mio": round(float(f[f > 0].sum())),
                **{f"{k}_mio": round(float(f[i])) for k, i in ix.items()},
            })
    pd.DataFrame(varianter).to_csv(DATA / "statistisk-model-varianter-2027.csv", index=False)

    ud = pd.DataFrame({"kommunekode": d.kommunekode, "kommune": d.kommune,
                       "indbyggere": d.indbyggere,
                       "lov_udligning_udgiftsbehov_mio": (lov_udl / 1000).round(1)})
    noegletal = {"r2_lovens_udgiftsbehov": round(float(r2_lov), 3), "bootstrap": BOOTSTRAP}
    for model in ("A", "B"):
        r = res[(model, "beskatningsgrundlag")]
        f, lav_hoej = r["forskel"], np.percentile(r["bs"], [5, 95], axis=0)
        ud[f"model{model}_forskel_mio"] = f.round(1)
        ud[f"model{model}_forskel_kr_pr_indbygger"] = (f * 1e6 / n).round(0).astype(int)
        ud[f"model{model}_spaend_lav_mio"] = lav_hoej[0].round(1)
        ud[f"model{model}_spaend_hoej_mio"] = lav_hoej[1].round(1)
        sikker = (lav_hoej[0] > 0) | (lav_hoej[1] < 0)
        ud[f"model{model}_sikker_retning"] = sikker
        loo = np.array([r["M"][i] @ estimer(r["M"], y, n, r["nedre"], np.delete(np.arange(98), i))
                        for i in range(98)])
        noegletal[f"model{model}"] = {
            "socialandel": round(float(r["socialandel"]), 3),
            "socialandel_spaend": [round(float(x), 3) for x in np.percentile(r["bs_social"], [5, 95])],
            "aldersfaktor": round(float(r["b"][0]), 3),
            "kontrol_koef": round(float(r["b"][-1]), 4),
            "r2": round(float(r2(r["M"] @ r["b"], y, n)), 3),
            "r2_udeladt_en_ad_gangen": round(float(r2(loo, y, n)), 3),
            "flyttet_mio": round(float(f[f > 0].sum())),
            "kommuner_sikker_retning": int(sikker.sum()),
        }
    ud.to_csv(DATA / "statistisk-model-2027.csv", index=False)

    r = res[("B", "beskatningsgrundlag")]
    sv = r["b"][1:r["k"]] / r["b"][1:r["k"]].sum() * 100
    pd.DataFrame({
        "kolonne": vaegte.kolonne, "tekst": vaegte.tekst, "lov_vaegt_pct": vaegte.vaegt_pct,
        "statistisk_vaegt_pct": sv.round(1),
        "spaend_lav_pct": np.percentile(r["bs_vaegte"], 5, axis=0).round(1),
        "spaend_hoej_pct": np.percentile(r["bs_vaegte"], 95, axis=0).round(1),
    }).to_csv(DATA / "statistisk-model-vaegte-2027.csv", index=False)

    (DATA / "statistisk-model-2027.noegletal.json").write_text(
        json.dumps(noegletal, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(noegletal, ensure_ascii=False, indent=2))
    print(pd.DataFrame(varianter).to_string(index=False))


if __name__ == "__main__":
    main()
