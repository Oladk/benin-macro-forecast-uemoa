"""Journal des vérifications : recalcule en Python (autre outil que R) les chiffres clés et contrôle les fichiers.

Écrit docs/journal_des_controles.md. Sort avec une erreur si une vérification échoue.
"""
import hashlib
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
T, RAW, CLEAN, OUT = ROOT / "tables", ROOT / "data" / "raw", ROOT / "data" / "clean", ROOT / "livrables"
UEMOA = ["BEN", "BFA", "CIV", "GNB", "MLI", "NER", "SEN", "TGO"]
rows = []


def check(nom, attendu, obtenu, ok):
    rows.append((nom, str(attendu), str(obtenu), bool(ok)))


def proche(a, b, tol):
    return abs(float(a) - float(b)) <= tol


def rmse(x):
    return float(np.sqrt(np.mean(np.square(x))))


# 1. Données brutes : empreintes
man = pd.read_csv(RAW / "MANIFEST.csv")
cols = list(man.columns)
nom_fichier = []
for r in man.itertuples():
    ind = r.indicateur
    if str(ind).startswith("CPI_"):
        nom_fichier.append(f"cpi_mensuel_{ind[4:]}.json")
    else:
        nom_fichier.append(("weo_" if "FMI" in r.source else "wdi_") + ind + ".json")
man["fichier"] = nom_fichier
bons = sum((RAW / r.fichier).exists() and hashlib.sha256((RAW / r.fichier).read_bytes()).hexdigest() == r.sha256 for r in man.itertuples())
check("Fichiers bruts : empreinte SHA-256 conforme au manifeste", f"{len(man)} sur {len(man)}", f"{bons} sur {len(man)}", bons == len(man))

p = pd.read_csv(CLEAN / "panel_annuel.csv")
ben = p[p.pays == "BEN"].set_index("annee")
cpi = pd.read_csv(CLEAN / "cpi_mensuel.csv")
cb = cpi[cpi.pays == "BEN"].sort_values(["annee", "mois"]).reset_index(drop=True)

# 2. Prix mensuels du Bénin : aucune lacune, couverture
attendu_mois = len(pd.period_range("2008-01", "2026-10", freq="M"))
check("Prix mensuels du Bénin : 2008-01 à 2026-10 sans lacune", str(attendu_mois), str(len(cb)), len(cb) == attendu_mois)

# 3. Évaluation annuelle recalculée (méthodes simples, fenêtre croissante, prévision à un an, 2005-2024)
def eval_annuelle(col):
    s = ben[col].loc[1990:2024]
    err_m5, err_naif = [], []
    for t in range(2005, 2025):
        passe = s.loc[:t - 1]
        err_m5.append(passe.tail(5).mean() - s.loc[t])
        err_naif.append(passe.iloc[-1] - s.loc[t])
    return rmse(err_m5), rmse(err_naif)


er = pd.read_csv(T / "10b_erreurs_de_prevision_annuelles.csv").set_index(["variable", "methode"])
for var, col in (("Croissance", "croissance_weo"), ("Inflation", "inflation_weo")):
    m5, nv = eval_annuelle(col)
    check(f"{var} : erreur de la moyenne des 5 dernières années, recalculée", f"{er.loc[(var, 'Moyenne des 5 dernières'), 'rmse']:.2f}", f"{m5:.2f}", proche(m5, er.loc[(var, 'Moyenne des 5 dernières'), 'rmse'], 0.01))
    check(f"{var} : erreur de la prévision naïve, recalculée", f"{er.loc[(var, 'Naïf (dernière année)'), 'rmse']:.2f}", f"{nv:.2f}", proche(nv, er.loc[(var, 'Naïf (dernière année)'), 'rmse'], 0.01))
    best = er.loc[var].rmse.idxmin()
    check(f"{var} : la meilleure méthode est la moyenne des 5 dernières", "Moyenne des 5 dernières", best, best == "Moyenne des 5 dernières")

# 3b. Croissance : la comparaison de la désagrégation utilise la même cible que l'évaluation annuelle
r16 = pd.read_csv(T / "16_croissance_trimestres_estimes_sans_indicateur.csv").set_index("methode")
for m, var_m in (("Annuel : moyenne des 5 dernières", "Moyenne des 5 dernières"), ("Annuel : naïf", "Naïf (dernière année)")):
    a16, a10 = r16.loc[m, "rmse"], er.loc[("Croissance", var_m), "rmse"]
    check(f"Croissance, {m} : même erreur dans les deux scripts R", f"{a10:.2f}", f"{a16:.2f}", proche(a16, a10, 0.01))

# 4. Prévision 2025-2027 : pas de projection dans l'échantillon d'estimation
syn = pd.read_csv(T / "17_synthese_previsions_et_projections_fmi.csv")
g_prev = syn[(syn.variable == "Croissance") & syn.source.str.startswith("Moyenne")].prevision.iloc[0]
g_att = ben["croissance_weo"].loc[2021:2025].mean()
check("Prévision de croissance 2026 = moyenne 2021-2025", f"{g_att:.2f}", f"{g_prev:.2f}", proche(g_prev, g_att, 0.01))

# 5. Prix mensuels : inflation annuelle et évaluation avec les mois connus, recalculées sans R
cb["indice"] = cb.indice.astype(float)
moy = cb.groupby("annee").indice.mean()
infl = (moy / moy.shift(1) - 1) * 100
t12 = pd.read_csv(T / "12_inflation_annuelle_depuis_prix_mensuels.csv").set_index("annee")
ecart_max = max(abs(infl.loc[a] - t12.loc[a, "inflation_depuis_prix_mensuels"]) for a in t12.index if a <= 2025)
check("Inflation annuelle tirée des prix mensuels, 2009-2025 (écart maximal, points)", "< 0,01", f"{ecart_max:.4f}", ecart_max < 0.01)


def glissement_constant(t, m):
    avant = cb[cb.annee == t - 1].set_index("mois").indice
    connus = cb[(cb.annee == t) & (cb.mois <= m)].set_index("mois").indice
    if m == 0:
        gl = cb[cb.annee == t - 1].set_index("mois").indice.loc[12] / cb[cb.annee == t - 2].set_index("mois").indice.loc[12]
    else:
        gl = connus.loc[m] / avant.loc[m]
    fut = [avant.loc[m + i] * gl for i in range(1, 12 - m + 1)]
    return (np.mean(list(connus.values) + fut) / moy.loc[t - 1] - 1) * 100


me = pd.read_csv(T / "12c_erreurs_inflation_selon_les_mois_connus.csv")
for m in (0, 6, 9):
    e = [glissement_constant(t, m) - infl.loc[t] for t in range(2014, 2026)]
    att = me[(me.methode == "Glissement constant") & (me.mois_connus == m)].rmse.iloc[0]
    check(f"Glissement annuel conservé, {m} mois connus : erreur recalculée (12 années)", f"{att:.2f}", f"{rmse(e):.2f}", proche(rmse(e), att, 0.01))
e_n = [infl.loc[t - 1] - infl.loc[t] for t in range(2014, 2026)]
att = me[me.methode == "Annuel : naïf"].rmse.iloc[0]
check("Prévision annuelle naïve (inflation tirée des prix mensuels) : erreur recalculée", f"{att:.2f}", f"{rmse(e_n):.2f}", proche(rmse(e_n), att, 0.01))
check("Plus on connaît de mois, moins l'erreur est grande (prix au dernier niveau connu)", "0 mois > 3 > 6 > 9", " > ".join(f"{me[(me.methode == 'Prix au dernier niveau connu') & (me.mois_connus == m)].rmse.iloc[0]:.2f}" for m in (0, 3, 6, 9)),
      all(me[(me.methode == 'Prix au dernier niveau connu') & (me.mois_connus == a)].rmse.iloc[0] > me[(me.methode == 'Prix au dernier niveau connu') & (me.mois_connus == b)].rmse.iloc[0] for a, b in ((0, 3), (3, 6), (6, 9))))

# 6. Désagrégation : la moyenne des trimestres estimés égale la moyenne annuelle observée (contrainte de la méthode)
q = pd.read_csv(T / "14b_trimestres_vrais_et_estimes.csv")
q["annee"] = np.floor(q.t + 1e-6).astype(int)
est = "Chow-Lin, indicateur partenaires"
sub = q[q.annee <= 2025].dropna(subset=[est])
gap = (sub.groupby("annee")[est].mean() - sub.groupby("annee")["vrai"].mean()).abs().max()
check("Chow-Lin : la moyenne annuelle des trimestres estimés égale la moyenne des vrais (écart maximal, points d'indice)", "< 0,001", f"{gap:.5f}", gap < 0.001)
sub = q.dropna(subset=[est])
gv, ge = np.diff(np.log(sub["vrai"])) * 100, np.diff(np.log(sub[est])) * 100
sa = pd.read_csv(T / "14_retrouver_les_trimestres_caches.csv").set_index("methode")
cc = np.corrcoef(gv, ge)[0, 1]
att = sa.loc["Chow-Lin, indicateur partenaires", "correlation_croissance"]
check("Chow-Lin : corrélation des variations trimestrielles recalculée", f"{att:.2f}", f"{cc:.2f}", proche(cc, att, 0.02))

# 7. Scénario d'inflation : régression recalculée (partenaires UEMOA, 1998-2024, erreur de Newey-West à 2 retards)
w = p[p.pays.isin(UEMOA)].pivot(index="annee", columns="pays", values="inflation_weo").loc[1998:2024]
d = pd.DataFrame({"y": w["BEN"], "x": w.drop(columns="BEN").mean(axis=1)}).dropna()
fit = sm.OLS(d.y, sm.add_constant(d.x)).fit(cov_type="HAC", cov_kwds={"maxlags": 2})
si = pd.read_csv(T / "19_scenario_inflation_choc_partenaires.csv")
check("Scénario d'inflation : coefficient des partenaires recalculé", f"{si.coefficient.iloc[0]:.3f}", f"{fit.params['x']:.3f}", proche(fit.params["x"], si.coefficient.iloc[0], 0.002))
check("Scénario d'inflation : erreur type de Newey-West recalculée", f"{si.erreur_type_newey_west.iloc[0]:.3f}", f"{fit.bse['x']:.3f}", proche(fit.bse["x"], si.erreur_type_newey_west.iloc[0], 0.005))

# 8. Scénarios de croissance
sg = pd.read_csv(T / "18_scenarios_croissance.csv")
g_av, g_ap = ben["croissance_weo"].loc[1990:2016].mean(), ben["croissance_weo"].loc[2017:2024].mean()
check("Scénario de croissance : moyenne depuis 2017", f"{sg['2026'].iloc[0]:.2f}", f"{g_ap:.2f}", proche(g_ap, sg["2026"].iloc[0], 0.01))
check("Scénario de croissance : moyenne 1990-2016", f"{sg['2026'].iloc[1]:.2f}", f"{g_av:.2f}", proche(g_av, sg["2026"].iloc[1], 0.01))

# 9. Classeur Excel
xl = OUT / "Benin_previsions_macro.xlsx"
x = pd.ExcelFile(xl)
brutes = [s for s in x.sheet_names if s.startswith("Données brutes")]
propres = [s for s in x.sheet_names if s.startswith("Données nettoyées") or "nettoyés" in s]
check("Excel : feuilles « Données brutes » et « Données nettoyées » séparées", "au moins 2 de chaque", f"{len(brutes)} brutes, {len(propres)} nettoyées", len(brutes) >= 2 and len(propres) >= 2)
lon = pd.read_csv(CLEAN / "series_longues.csv")
check("Excel : lignes des données brutes annuelles = série longue source", str(len(lon)), str(len(x.parse("Données brutes annuelles"))), len(lon) == len(x.parse("Données brutes annuelles")))
check("Excel : lignes des données brutes mensuelles = fichier source", str(len(cpi)), str(len(x.parse("Données brutes mensuelles"))), len(cpi) == len(x.parse("Données brutes mensuelles")))
with zipfile.ZipFile(xl) as z:
    nform = sum(z.read(n).decode("utf-8").count("<f>") for n in z.namelist() if n.startswith("xl/worksheets/sheet"))
check("Excel : formules vivantes dans « Scénarios »", "au moins 15", str(nform), nform >= 15)

# 10. Livrables
import pymupdf  # noqa: E402
note = pymupdf.open(OUT / "Note_previsions_macro_Benin.pdf")
check("Note : une seule page", "1", str(len(note)), len(note) == 1)
rap = pymupdf.open(OUT / "Rapport_previsions_macro_Benin.pdf")
check("Rapport : présent, plus de 10 pages", "> 10", str(len(rap)), len(rap) > 10)
nfig = len(list((ROOT / "figures").glob("*.png")))
check("Figures : six fichiers", "6", str(nfig), nfig == 6)

# 11. Texte : style et confidentialité
interdits = {"tiret long": "\u2014", "adresse e-mail": "@gmail", "téléphone": r"\+229"}
fichiers = [f for f in ROOT.rglob("*") if f.is_file() and f.suffix in {".R", ".py", ".md", ".csv", ".js", ".json"} and "node_modules" not in f.parts
            and "raw" not in f.parts and f.name not in {"check_results.py", "package-lock.json"}]
# Termes à tenir hors du dépôt : liste privée, une expression régulière par ligne, dans un fichier ignoré par git.
# Contrôle silencieux : il ne s'écrit pas dans le journal, il arrête le script si un terme est trouvé.
_liste = ROOT / "scripts" / "interdits_locaux.txt"
if _liste.exists():
    for _motif in [l.strip() for l in _liste.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]:
        _trouves = [f.name for f in fichiers if re.search(_motif, f.read_text(encoding="utf-8", errors="ignore"))]
        if _trouves:
            sys.exit(f"Terme de la liste locale trouvé dans : {_trouves}")
for nom, motif in interdits.items():
    trouves = [f.name for f in fichiers if re.search(motif, f.read_text(encoding="utf-8", errors="ignore"))]
    check(f"Aucun {nom} dans le code, les tableaux et les textes", "0 fichier", f"{len(trouves)} fichier(s) {trouves[:3]}", not trouves)
for pdf in (note, rap):
    txt = "".join(pg.get_text() for pg in pdf)
    check("PDF : aucun tiret long ni adresse e-mail", "0", str(txt.count("\u2014") + txt.count("@")), "\u2014" not in txt and "@" not in txt)

ok = sum(r[3] for r in rows)
md = ["# Journal des vérifications", "",
      f"Produit par `scripts/check_results.py`. Les chiffres clés sont recalculés en Python (pandas, statsmodels) à partir des données propres, indépendamment des scripts R. {ok} vérifications sur {len(rows)} réussies.", "",
      "| Vérification | Attendu | Obtenu | Résultat |", "|---|---|---|---|"]
md += [f"| {n} | {a} | {o} | {'OK' if k else 'ÉCHEC'} |" for n, a, o, k in rows]
(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs" / "journal_des_controles.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print(f"{ok} vérifications sur {len(rows)} réussies.")
for n, a, o, k in rows:
    if not k:
        print("ÉCHEC :", n, "| attendu", a, "| obtenu", o)
sys.exit(0 if ok == len(rows) else 1)
