"""Construit les livrables à partir des tableaux de tables/ et des figures de figures/ (écrits par les scripts R).

    1. livrables/Rapport_previsions_macro_Benin.pdf  (rapport complet)
    2. livrables/Note_previsions_macro_Benin.pdf     (note d'une page)
    3. livrables/Benin_previsions_macro.pptx et .pdf (support de restitution)

Aucun chiffre n'est écrit à la main : ils viennent tous des tableaux. Règle d'écriture : langage simple,
un titre qui se comprend seul, chaque terme technique expliqué à sa première apparition.
Prérequis : Node.js et `npm install` dans scripts/support/ ; PowerPoint (PDF du support) ; Microsoft Edge (PDF du rapport et de la note).
"""
import base64
import shutil
import struct
import subprocess
import sys
import time
from html import escape
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "support"))
from livrables import EDGE, build_deck, build_memo  # noqa: E402

T, FIG, OUT = ROOT / "tables", ROOT / "figures", ROOT / "livrables"
OUT.mkdir(exist_ok=True)
DATE = "20 décembre 2026"
AUTHOR = "Ronald Oladé Dossou-Kohi"
TO = "Cellule de conjoncture d'un ministère de l'Économie (mission fictive)"
NB = [(" :", "\u00a0:"), (" ;", "\u00a0;"), (" ?", "\u00a0?"), (" %", "\u00a0%"), ("« ", "«\u00a0"), (" »", "\u00a0»")]
MOINS = "\u2212"


def nb(x):
    """Espaces insécables de la typographie française, appliqués à tout texte."""
    if isinstance(x, str):
        for a, b in NB:
            x = x.replace(a, b)
        return x
    if isinstance(x, list):
        return [nb(v) for v in x]
    if isinstance(x, tuple):
        return tuple(nb(v) for v in x)
    if isinstance(x, dict):
        return {k: nb(v) for k, v in x.items()}
    return x


def fr(x, d=1):
    return f"{float(x):.{d}f}".replace(".", ",").replace("-", MOINS)


def pv(p):
    p = float(p)
    return "< 0,001" if p < 0.001 else fr(p, 3 if p < 0.1 else 2)


def rd(name):
    return pd.read_csv(T / name)


def png_b64(name):
    return base64.b64encode((FIG / name).read_bytes()).decode()


def ratio(name):
    with open(FIG / name, "rb") as f:
        h = f.read(24)
    w, ht = struct.unpack(">II", h[16:24])
    return ht / w


# ------------------------------------------------------------------ chiffres (tous lus dans tables/)
M5, NAIF, MOY90 = "Moyenne des 5 dernières", "Naïf (dernière année)", "Moyenne depuis 1990"
er = rd("10b_erreurs_de_prevision_annuelles.csv")


def e(var, meth, col="rmse"):
    return er[(er.variable == var) & (er.methode == meth)][col].iloc[0]


g_m5, g_naif, g_moy = e("Croissance", M5), e("Croissance", NAIF), e("Croissance", MOY90)
i_m5, i_naif, i_moy = e("Inflation", M5), e("Inflation", NAIF), e("Inflation", MOY90)
i_p_naif, i_p_moy = e("Inflation", M5, "p_dm_contre_naif"), e("Inflation", M5, "p_dm_contre_moyenne")
g_pmin = er[(er.variable == "Croissance") & er.p_dm_contre_naif.notna()].p_dm_contre_naif.min()
g_best_other = er[(er.variable == "Croissance") & (er.methode != M5)].rmse.min()
meilleure_g = er[er.variable == "Croissance"].sort_values("rmse").methode.iloc[0]
choc = rd("10d_erreurs_selon_les_periodes.csv")
mens = rd("12c_erreurs_inflation_selon_les_mois_connus.csv")


def mm(meth, m):
    return mens[(mens.methode == meth) & (mens.mois_connus == m)].rmse.iloc[0]


s0, s3, s6, s9 = (mm("SARIMA mensuel", m) for m in (0, 3, 6, 9))
gl0, gl9 = mm("Glissement constant", 0), mm("Glissement constant", 9)
a_naif12, a_m5_12 = mm("Annuel : naïf", 0), mm("Annuel : moyenne des 5 dernières", 0)
dA = rd("14_retrouver_les_trimestres_caches.csv").set_index("methode")
cl, den = dA.loc["Chow-Lin, indicateur partenaires"], dA.loc["Interpolation sans indicateur (Denton-Cholette)"]
nga = dA.loc["Chow-Lin, indicateur Nigeria"]
rB = rd("15b_erreurs_trimestres_estimes_ou_vrais.csv").set_index("methode")
dB = rd("15c_tests_de_precision_trimestres.csv").set_index("comparaison").p_diebold_mariano
rC = rd("16_croissance_trimestres_estimes_sans_indicateur.csv").set_index("methode")
syn = rd("17_synthese_previsions_et_projections_fmi.csv")
sc_g = rd("18_scenarios_croissance.csv")
sc_i = rd("19_scenario_inflation_choc_partenaires.csv")
infl_m = rd("13_inflation_2026_2027_depuis_prix_mensuels.csv").set_index("annee")
sit = rd("13b_situation_octobre_2026.csv").valeur
infl25_obs, gliss_oct26 = sit[0], sit[1]
ann_m = rd("12_inflation_annuelle_depuis_prix_mensuels.csv").set_index("annee")
panel = pd.read_csv(ROOT / "data" / "clean" / "panel_annuel.csv")
weo = panel[panel.pays == "BEN"].set_index("annee").inflation_weo
ecart_src = [(int(a), float(ann_m.loc[a, "inflation_depuis_prix_mensuels"]), float(weo[a])) for a in ann_m.index if a <= 2025 and abs(ann_m.loc[a, "inflation_depuis_prix_mensuels"] - weo[a]) > 0.5]


def s_(var, annee, source):
    return syn[(syn.variable == var) & (syn.annee == annee) & syn.source.str.startswith(source)].iloc[0]


gm = {a: s_("Croissance", a, "Moyenne") for a in (2025, 2026, 2027)}
im_a = {a: s_("Inflation", a, "Moyenne") for a in (2025, 2026, 2027)}
im_m = {a: s_("Inflation", a, "Prix mensuels") for a in (2026, 2027)}
fmi_g = {a: gm[a].fmi for a in gm}
fmi_i = {a: im_a[a].fmi for a in im_a}
cum_rythme, cum_retour, cum_fmi = sc_g["cumul 2026-2027"][0], sc_g["cumul 2026-2027"][1], sc_g["cumul 2026-2027"][2]
g_ap, g_av = sc_g["2026"][0], sc_g["2026"][1]
choc1 = sc_i.iloc[0]
err_2025_annuel = im_a[2025].prevision - infl25_obs


# ------------------------------------------------------------------ outils HTML
CSS = """
@page { size: A4; margin: 17mm 18mm 16mm 18mm; }
body { font-family: Calibri, 'Segoe UI', sans-serif; font-size: 10.5pt; color: #1F2733; line-height: 1.42; margin: 0; }
h1 { font-family: Cambria, Georgia, serif; font-size: 22pt; color: #14213D; margin: 0 0 6px 0; line-height: 1.15; }
h2 { font-family: Cambria, Georgia, serif; font-size: 14pt; color: #14213D; border-bottom: 2px solid #1F4E79; padding-bottom: 3px; margin: 22px 0 8px 0; page-break-after: avoid; }
h3 { font-family: Cambria, Georgia, serif; font-size: 11.5pt; color: #1F4E79; margin: 14px 0 4px 0; page-break-after: avoid; }
p { margin: 0 0 7px 0; }
.sub { color: #4A5568; font-size: 12pt; margin-bottom: 14px; }
.cover { page-break-after: always; padding-top: 70mm; }
.cover .lab { color: #4A5568; font-size: 10.5pt; margin-top: 26px; line-height: 1.7; }
.bl { background: #F2F4F7; border-left: 4px solid #1F4E79; padding: 9px 12px; margin: 10px 0; }
figure { margin: 10px 0 12px 0; page-break-inside: avoid; }
figure img { width: 100%; }
figcaption { font-size: 8.5pt; color: #4A5568; margin-top: 2px; }
table { border-collapse: collapse; font-size: 9pt; width: 100%; margin: 6px 0 12px 0; page-break-inside: avoid; }
th { background: #14213D; color: #fff; padding: 4px 6px; text-align: left; font-weight: bold; }
td { padding: 3px 6px; border-bottom: 1px solid #C9CED6; vertical-align: top; }
td.n, th.n { text-align: right; }
ul, ol { margin: 2px 0 8px 0; padding-left: 20px; }
li { margin-bottom: 4px; }
.small { font-size: 8.5pt; color: #4A5568; }
.pb { page-break-before: always; }
code { font-size: 9.5pt; background: #F2F4F7; padding: 0 3px; }
"""


def table(header, rows, num_cols=()):
    th = "".join(f'<th class="{"n" if i in num_cols else ""}">{escape(str(h))}</th>' for i, h in enumerate(header))
    body = "".join("<tr>" + "".join(f'<td class="{"n" if i in num_cols else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f"<table><tr>{th}</tr>{body}</table>"


def fig(name, caption):
    return f'<figure><img src="data:image/png;base64,{png_b64(name)}"><figcaption>{caption}</figcaption></figure>'


def to_pdf(html, pdf_path, work_name):
    work = OUT / work_name
    work.mkdir(exist_ok=True)
    page = work / "page.html"
    page.write_text(html, encoding="utf-8")
    if pdf_path.exists():
        pdf_path.unlink()
    subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--user-data-dir={work / 'profil'}", f"--print-to-pdf={pdf_path}", page.as_uri()],
                   check=True, capture_output=True, timeout=180)
    for _ in range(90):
        if pdf_path.exists() and pdf_path.stat().st_size > 0:
            break
        time.sleep(1)
    time.sleep(2)
    shutil.rmtree(work, ignore_errors=True)
    if not pdf_path.exists():
        raise SystemExit("Le PDF n'a pas été produit par Edge : " + str(pdf_path))


# ------------------------------------------------------------------ textes communs
TITRE = "Prévoir la croissance et l'inflation du Bénin : ce que valent les modèles, les prix mensuels et les trimestres estimés"
BREF = (f"Sur 20 prévisions à un an (2005-2024), la méthode la plus précise est la plus simple : la moyenne des 5 dernières années, avec une erreur de {fr(g_m5)} point sur la croissance "
        f"et de {fr(i_m5)} points sur l'inflation. Des prix mensuels réels réduisent l'erreur sur l'inflation de l'année à partir du 6e mois connu ({fr(s6)} point), pas avant. "
        f"Des trimestres estimés à partir de données annuelles n'apportent rien de plus : ils viennent des mêmes chiffres.")

CONSTATS = [
    ("Les modèles ne battent guère une moyenne simple.",
     f"Pour la croissance, aucune méthode n'est significativement meilleure que la prévision naïve ou que la moyenne depuis 1990 (le plus petit p du test de Diebold-Mariano est {fr(g_pmin, 2)}). "
     f"Pour l'inflation, la moyenne des 5 dernières années fait mieux que la prévision naïve ({fr(i_m5)} contre {fr(i_naif)} points, à la limite du significatif : p = {fr(i_p_naif, 2)}) et que la moyenne depuis 1990 ({fr(i_moy)} points, p = {fr(i_p_moy, 2)})."),
    ("Les prix mensuels aident, mais tard dans l'année.",
     f"Erreur sur l'inflation de l'année : {fr(s0, 2)} point sans aucun mois connu, {fr(s6, 2)} avec 6 mois, {fr(s9, 2)} avec 9 mois. Avant le 6e mois, une prévision annuelle naïve ({fr(a_naif12, 2)}) fait mieux."),
    ("Les trimestres estimés ne remplacent pas de vraies données trimestrielles.",
     f"Avec les vrais trimestres cachés, on mesure qu'ils sont retrouvés avec une corrélation de {fr(cl.correlation_croissance, 2)} seulement. Pour la croissance, sans indicateur trimestriel, l'erreur monte à {fr(rC.loc['Trimestres estimés (Denton)'].rmse)} points contre {fr(rC.loc['Annuel : moyenne des 5 dernières'].rmse)}."),
    ("Les projections du FMI sont dans nos fourchettes, mais plus hautes pour la croissance.",
     f"Croissance : {fr(gm[2026].prevision)} % par an (fourchette à 80 % : {fr(gm[2026].bas80)} à {fr(gm[2026].haut80)} %), contre {fr(fmi_g[2026])} % et {fr(fmi_g[2027])} % pour le FMI en 2026 et 2027. "
     f"Inflation 2026 : {fr(im_m[2026].prevision)} %, avec dix mois de prix connus ; le FMI donne {fr(fmi_i[2026])} %."),
]
RECO = [
    ("Cellule de conjoncture : garder la moyenne des 5 dernières années comme prévision de référence.",
     "Un modèle plus compliqué ne se publie que s'il fait mieux sur au moins 20 prévisions passées, avec une fourchette."),
    ("Service des prix : ne pas annoncer de gain avant le 6e mois de l'année.",
     f"Une fois six mois de prix publiés, donner l'inflation de l'année avec le modèle mensuel (erreur de {fr(s6)} point) ; avant, rester sur la prévision annuelle."),
    ("Comptes nationaux : ne pas fabriquer de trimestres, produire de vrais indicateurs trimestriels.",
     "Production, importations, recettes fiscales : un seul indicateur réel d'activité vaut mieux que des trimestres estimés."),
    ("Direction du budget : bâtir le budget sur une fourchette de croissance, pas sur un point.",
     f"Entre le rythme depuis 2017 ({fr(g_ap)} %) et le retour à la moyenne de 1990-2016 ({fr(g_av)} %), le PIB de fin 2027 diffère de {fr(cum_rythme - cum_retour)} points."),
]
BASE = ("Données publiques : FMI (annuel et prix mensuels du Bénin depuis 2008) et Banque mondiale, huit pays de l'UEMOA et le Nigeria. "
        "Vingt prévisions à un an pour l'évaluation annuelle, douze années pour l'évaluation avec prix mensuels : les écarts entre méthodes sont souvent à la limite de ce qu'on peut affirmer. "
        "Les chiffres du FMI sont ceux de l'édition actuelle, pas de celles de l'époque. Étude indépendante, sans lien avec une administration réelle.")


# ------------------------------------------------------------------ rapport complet
def rapport():
    t_er = table(["Variable", "Méthode", "Erreur (RMSE)", "Erreur absolue (MAE)", "Biais", "Rapport au naïf", "p contre naïf", "p contre moyenne 1990"],
                 [[r.variable, r.methode, fr(r.rmse, 2), fr(r.mae, 2), fr(r.biais, 2), fr(r.theil_u_naif, 2),
                   "" if pd.isna(r.p_dm_contre_naif) else fr(r.p_dm_contre_naif, 3), "" if pd.isna(r.p_dm_contre_moyenne) else fr(r.p_dm_contre_moyenne, 3)] for r in er.itertuples()], num_cols=(2, 3, 4, 5, 6, 7))
    t_choc = table(["Variable", "Période", "Erreur (RMSE)", "Prévisions"], [[r.variable, r.periode, fr(r.rmse, 2), int(r.n)] for r in choc.itertuples()], num_cols=(2, 3))
    t_mens = table(["Méthode", "Mois connus", "Erreur (RMSE)", "Erreur absolue", "Biais"],
                   [[r.methode, int(r.mois_connus), fr(r.rmse, 2), fr(r.mae, 2), fr(r.biais, 2)] for r in mens.sort_values(["methode", "mois_connus"]).itertuples()], num_cols=(1, 2, 3, 4))
    t_A = table(["Méthode", "Erreur sur le niveau (points d'indice)", "Corrélation des variations trimestrielles", "Erreur sur les variations (points)", "Trimestres de 2026 extrapolés", "Erreur d'extrapolation"],
                [[m, fr(r.rmse_niveau_dans_l_echantillon, 2), fr(r.correlation_croissance, 2), fr(r.rmse_croissance_points, 2), int(r.trimestres_extrapoles),
                  "" if pd.isna(r.rmse_niveau_extrapolation_2026) else fr(r.rmse_niveau_extrapolation_2026, 2)] for m, r in dA.iterrows()], num_cols=(1, 2, 3, 4, 5))
    t_B = table(["Méthode", "Erreur (RMSE)", "Erreur absolue", "Biais"], [[m, fr(r.rmse, 2), fr(r.mae, 2), fr(r.biais, 2)] for m, r in rB.iterrows()], num_cols=(1, 2, 3))
    t_dm = table(["Comparaison", "p (Diebold-Mariano)"], [[c, fr(v, 3)] for c, v in dB.items()], num_cols=(1,))
    t_C = table(["Méthode", "Erreur (RMSE)", "Erreur absolue"], [[m, fr(r.rmse, 2), fr(r.mae, 2)] for m, r in rC.iterrows()], num_cols=(1, 2))
    t_syn = table(["Variable", "Année", "Source de la prévision", "Prévision", "Fourchette à 80 %", "FMI", "FMI dans la fourchette ?"],
                  [[r.variable, int(r.annee), r.source, fr(r.prevision, 2), "" if pd.isna(r.bas80) else f"{fr(r.bas80, 2)} à {fr(r.haut80, 2)}", fr(r.fmi, 1),
                    "" if pd.isna(r.dans_fourchette_80) else ("oui" if r.dans_fourchette_80 else "non")] for r in syn.itertuples()], num_cols=(1, 3, 5))
    t_scg = table(["Scénario", "Croissance 2026 (%)", "Croissance 2027 (%)", "Cumul 2026-2027 (%)"],
                  [[r.scenario, fr(r._2), fr(r._3), fr(r._4)] for r in sc_g.rename(columns={"2026": "_2", "2027": "_3", "cumul 2026-2027": "_4"}).itertuples()], num_cols=(1, 2, 3))
    t_sci = table(["Choc d'inflation chez les partenaires (points)", "Effet sur le Bénin (points)", "Intervalle à 95 %", "Inflation 2027 avec le choc (%)"],
                  [[int(r.choc_partenaires_points), fr(r.effet_sur_le_benin, 2), f"{fr(r.bas95, 2)} à {fr(r.haut95, 2)}", fr(r.inflation_2027_si_choc, 2)] for r in sc_i.itertuples()], num_cols=(0, 1, 3))
    ec = rd("10c_ecarts_previsions_realisations.csv")
    def cell(ecart, r):
        prev = r + ecart                      # le fichier donne l'écart (prévu moins réalisé)
        sg = '' if abs(ecart) < 0.05 else ('+' if ecart > 0 else MOINS)
        return f"{fr(prev)} ({sg}{fr(abs(ecart))})"
    cols = ["Naïf (dernière année)", "Moyenne des 5 dernières", "Moyenne depuis 1990", "AR(1)", "Combinaison"]
    t_ec = table(["Variable", "Année", "Réalisé", "Naïf", "Moyenne des 5 dernières", "Moyenne depuis 1990", "AR(1)", "Combinaison"],
                 [[r["variable"], int(r["annee"]), fr(r["realise"])] + [cell(r[c], r["realise"]) for c in cols] for _, r in ec.iterrows()], num_cols=(1, 2, 3, 4, 5, 6, 7))
    ecart_txt = ", ".join(f"{a} ({fr(m, 1)} % contre {fr(w, 1)} %)" for a, m, w in ecart_src)

    cov = f"""
<div class="cover">
<h1>{escape(TITRE)}</h1>
<div class="sub">Rapport d'étude de cas, {DATE}</div>
<div class="lab"><b>Auteur :</b> {AUTHOR}<br><b>Pour :</b> {TO}<br>
<b>Données :</b> réelles et publiques (FMI, Banque mondiale). Aucune donnée confidentielle.<br>
<b>Code :</b> R pour les analyses, Python pour la mise en page. Tout se relance avec <code>python scripts/run_all.py</code>.</div>
</div>"""
    resume = f"""
<h2>Résumé</h2>
<div class="bl"><b>En bref.</b> {BREF}</div>
<h3>Ce qu'on a trouvé</h3><ol>{''.join(f'<li><b>{t}</b> {x}</li>' for t, x in CONSTATS)}</ol>
<h3>Ce qu'on recommande</h3><ol>{''.join(f'<li><b>{t}</b> {x}</li>' for t, x in RECO)}</ol>
<h3>Ce qu'il faut garder en tête</h3>
<p>Une prévision se juge sur plusieurs années, pas sur une seule. Avec 20 prévisions, on ne peut pas départager des méthodes dont les erreurs sont proches. Ce rapport dit où l'écart est net et où il ne l'est pas.</p>"""

    sec1 = f"""
<h2 class="pb">1. La question et les données</h2>
<h3>La question</h3>
<p>Une cellule de conjoncture doit chaque année annoncer la croissance et l'inflation à venir. Elle se demande trois choses : quel modèle utiliser, si des prix mensuels ou des trimestres peuvent améliorer ses prévisions, et dans quelle fourchette placer sa prévision.</p>
<h3>Ce qu'on a cherché, et ce qu'on a trouvé</h3>
<ul>
<li><b>Annuel (FMI et Banque mondiale).</b> Croissance et inflation de 1990 à 2024, soit 35 années. Les huit pays de l'UEMOA et le Nigeria. C'est peu pour estimer un modèle.</li>
<li><b>Prix mensuels (FMI, base CPI).</b> Un indice des prix du Bénin existe chaque mois de janvier 2008 à octobre 2026, sans aucune lacune (226 mois). Les prix des huit pays de l'UEMOA et du Nigeria sont aussi disponibles, à partir de 1997 à 2010 selon les pays.</li>
<li><b>PIB trimestriel : introuvable.</b> Aucun PIB trimestriel du Bénin n'est disponible en libre accès, ni aucun indicateur d'activité mensuel ou trimestriel (production, importations, recettes). Les trimestres de croissance devraient donc être estimés, ce que l'étude teste.</li>
</ul>
<p>Les données sont observées jusqu'en 2024 pour l'annuel. Le FMI donne 2025 comme estimation et 2026 et suivants comme projections : elles servent de point de comparaison et ne sont jamais utilisées pour estimer un modèle. Les prix mensuels, eux, sont observés jusqu'en octobre 2026. Les fichiers bruts sont dans <code>data/raw/</code>, jamais modifiés, avec leur empreinte SHA-256.</p>
<h3>Deux séries d'inflation qui ne se superposent pas toujours</h3>
<p>L'inflation annuelle calculée à partir des prix mensuels (moyenne de l'indice d'une année sur l'autre) et celle publiée par le FMI diffèrent de plus d'un demi-point pour {len(ecart_src)} années sur 17 : {ecart_txt}. Pour le reste, elles s'accordent. L'évaluation annuelle utilise la série du FMI (comme l'étude précédente) ; l'évaluation mensuelle utilise celle des prix mensuels, pour que les méthodes soient comparées à la même cible.</p>"""

    sec2 = """
<h2>2. La méthode en bref</h2>
<ul>
<li><b>Prévisions « pseudo hors échantillon ».</b> Pour chaque année de 2005 à 2024, on prévoit l'année avec les seules données connues l'année précédente, puis on compare au réalisé. On ne triche pas avec le futur. Limite : on utilise l'édition actuelle des données, pas celles de l'époque, qui ont pu être révisées.</li>
<li><b>Méthodes volontairement simples.</b> Naïf (la dernière valeur), moyenne depuis 1990, moyenne des 5 dernières années, AR(1) (la valeur de l'an dernier pèse sur celle de cette année), ARIMA choisi par le critère BIC, AR(1) avec l'inflation des partenaires, et la moyenne de trois d'entre elles (« combinaison »). Avec 35 années, un modèle plus riche ne se justifie pas.</li>
<li><b>Mesure d'erreur.</b> L'erreur quadratique moyenne (RMSE) en points de pourcentage : plus elle est petite, mieux c'est. Les grosses erreurs y pèsent plus. On donne aussi l'erreur absolue moyenne et le biais (prévision trop haute ou trop basse en moyenne).</li>
<li><b>Test de Diebold-Mariano.</b> Il dit si l'écart d'erreur entre deux méthodes est assez net pour ne pas venir du hasard (correction de Harvey, Leybourne et Newbold, utile avec peu de prévisions).</li>
<li><b>Prix mensuels.</b> À chaque début de trimestre d'une année passée, on prévoit l'inflation de l'année avec les mois déjà connus, par un modèle saisonnier (SARIMA sur le logarithme de l'indice) ou en gardant le glissement annuel du dernier mois connu.</li>
<li><b>Désagrégation temporelle.</b> C'est la technique qui passe d'une série annuelle à une série trimestrielle, avec ou sans indicateur trimestriel (Denton-Cholette, Chow-Lin, Fernández, Litterman, par le paquet R <code>tempdisagg</code>). Ses trimestres sont des estimations : ils n'ajoutent pas d'information, et 120 trimestres estimés ne valent pas 120 observations.</li>
<li><b>Fourchettes.</b> Les intervalles à 50 % et 80 % viennent des erreurs passées de la méthode, pas d'une formule : ils disent ce qui s'est réellement passé.</li>
</ul>"""

    sec3 = f"""
<h2 class="pb">3. Résultats</h2>
<h3>3.1 Données annuelles : peu de méthodes font mieux qu'une moyenne</h3>
{fig('01_erreurs_methodes_annuelles.png', 'Figure 1. Erreur (RMSE) de chaque méthode, 20 prévisions à un an, 2005-2024.')}
{t_er}
<p>La moyenne des 5 dernières années est la plus précise pour les deux variables, de peu pour la croissance ({fr(g_m5, 2)} contre {fr(g_naif, 2)} pour le naïf et {fr(g_moy, 2)} pour la moyenne depuis 1990). Pour la croissance, aucune différence n'est significative : on ne peut pas dire qu'un modèle prévoit mieux qu'un autre. Pour l'inflation, la différence est nette contre la moyenne depuis 1990 (p = {fr(i_p_moy, 2)}) et à la limite contre le naïf (p = {fr(i_p_naif, 2)}). Les modèles longs font moins bien parce que 1994 (dévaluation du franc CFA, inflation de 38,5 %) pèse sur leur moyenne : ils prévoient une inflation trop forte (biais de {fr(e('Inflation', MOY90, 'biais'), 1)} points).</p>
{fig('02_prevu_contre_realise.png', 'Figure 2. Prévision de la moyenne des 5 dernières années, faite un an plus tôt, contre valeur réalisée.')}
<p><b>Les années de chocs.</b> Les années du Covid et du choc des prix (2020 à 2022) ne sont pas les pires : l'erreur est de {fr(choc[(choc.variable=='Croissance') & (choc.periode.str.startswith('Covid'))].rmse.iloc[0], 2)} point sur la croissance et de {fr(choc[(choc.variable=='Inflation') & (choc.periode.str.startswith('Covid'))].rmse.iloc[0], 2)} sur l'inflation, contre {fr(choc[(choc.variable=='Croissance') & (choc.periode.str.startswith('Autres'))].rmse.iloc[0], 2)} et {fr(choc[(choc.variable=='Inflation') & (choc.periode.str.startswith('Autres'))].rmse.iloc[0], 2)} les autres années (calculs faits avec la combinaison des méthodes). Trois années seulement : on ne peut pas en conclure grand-chose, sinon que ces chocs n'ont pas dégradé la méthode de façon visible.</p>
{t_choc}

<h3>3.2 Prix mensuels : un vrai gain, mais seulement quand l'année est bien avancée</h3>
{fig('03_mois_connus_et_erreur.png', "Figure 3. Erreur sur l'inflation de l'année, selon le nombre de mois connus.")}
<p>Sans aucun mois connu, le modèle mensuel ne fait pas mieux qu'une simple prévision annuelle naïve ({fr(s0, 2)} contre {fr(a_naif12, 2)} point). Avec 3 mois, l'erreur reste de {fr(s3, 2)} point. Avec 6 mois, elle tombe à {fr(s6, 2)} point, et à {fr(s9, 2)} avec 9 mois. Le modèle mensuel est meilleur que le glissement annuel conservé les premiers mois ({fr(s0, 2)} contre {fr(gl0, 2)} sans mois connu), puis les deux se rejoignent ({fr(s9, 2)} contre {fr(gl9, 2)} à 9 mois). <b>Les prix mensuels améliorent surtout ce qu'on sait déjà : plus on connaît de mois, moins il reste à prévoir.</b></p>
<p>Un résultat à noter : sur ces 12 années (2014-2025), la prévision annuelle naïve ({fr(a_naif12, 2)}) fait mieux que la moyenne des 5 dernières ({fr(a_m5_12, 2)}), alors que c'était l'inverse sur 2005-2024. Le classement des méthodes dépend de la période : un argument de plus pour ne pas se fier à un seul modèle.</p>
{t_mens}

<h3>3.3 Désagrégation temporelle : des trimestres estimés, mais pas d'information en plus</h3>
<p>Pour les prix, on connaît les vrais trimestres : on peut donc tester la technique. On calcule la moyenne annuelle de l'indice du Bénin, on la « désagrège » en trimestres avec l'indicateur des prix de la Côte d'Ivoire, du Sénégal et du Togo, puis on compare avec les vrais trimestres.</p>
{t_A}
{fig('04_trimestres_estimes_et_vrais.png', 'Figure 4. Variation trimestrielle des prix du Bénin : vrais trimestres et trimestres estimés.')}
<p>Le niveau de l'indice est assez bien retrouvé (erreur de {fr(cl.rmse_niveau_dans_l_echantillon, 2)} point d'indice), parce qu'il est fixé par les moyennes annuelles. Mais les variations d'un trimestre à l'autre, qui sont ce qui intéresse un prévisionniste, ne le sont pas : corrélation de {fr(cl.correlation_croissance, 2)} avec l'indicateur des partenaires, {fr(den.correlation_croissance, 2)} sans indicateur, {fr(nga.correlation_croissance, 2)} avec le Nigeria. L'indicateur aide un peu, sans changer le constat.</p>
<p><b>Cela améliore-t-il la prévision ?</b> On prévoit l'inflation annuelle de 12 années avec (1) l'annuel seul, (2) des trimestres estimés, (3) les vrais trimestres.</p>
{t_B}
{t_dm}
<p>Les trimestres estimés ({fr(rB.loc['Trimestres estimés (Chow-Lin)'].rmse, 2)}) ne font pas mieux que l'annuel naïf ({fr(rB.loc['Annuel : naïf'].rmse, 2)}). Les vrais trimestres non plus ({fr(rB.loc['Vrais trimestres'].rmse, 2)}) tant qu'aucun mois de l'année n'est connu : l'intérêt des données mensuelles vient des mois de l'année en cours (point 3.2), pas du nombre d'observations. Aucune de ces différences n'est significative avec 12 années. <b>Un trimestre estimé n'est pas une observation de plus.</b></p>
<p><b>Et pour la croissance ?</b> Il n'existe pas d'indicateur trimestriel d'activité du Bénin en libre accès. On ne peut donc faire qu'une interpolation sans indicateur (Denton-Cholette), qui lisse l'annuel.</p>
{t_C}
<p>Les trimestres lissés font nettement moins bien que la moyenne des 5 dernières années ({fr(rC.loc['Trimestres estimés (Denton)'].rmse, 2)} contre {fr(rC.loc['Annuel : moyenne des 5 dernières'].rmse, 2)} point). Sans information trimestrielle réelle, la désagrégation de la croissance n'a rien à offrir.</p>"""

    sec4 = f"""
<h2 class="pb">3.4 Prévisions 2025-2027 et comparaison avec le FMI</h2>
{fig('05_previsions_et_fmi.png', 'Figure 5. Croissance et inflation du Bénin : historique, prévisions avec fourchettes et projections du FMI.')}
{t_syn}
<p><b>Croissance.</b> La moyenne des 5 dernières années donne {fr(gm[2026].prevision)} % par an, avec une fourchette à 80 % de {fr(gm[2026].bas80)} à {fr(gm[2026].haut80)} %. Les valeurs du FMI ({fr(fmi_g[2025])} % en 2025, {fr(fmi_g[2026])} % en 2026 et {fr(fmi_g[2027])} % en 2027) sont dans cette fourchette, dans sa moitié haute. La fourchette est la même pour les trois années : elle vient d'erreurs à un an et sous-estime l'incertitude à deux et trois ans.</p>
<p><b>Inflation.</b> 2025 se connaît maintenant : {fr(infl25_obs)} %. Notre prévision annuelle, faite avec les données jusqu'en 2024, donnait {fr(im_a[2025].prevision)} %, soit {fr(err_2025_annuel)} point de trop, ce qui est dans l'ordre de grandeur des erreurs passées. Pour 2026, avec dix mois de prix connus, le modèle mensuel donne {fr(im_m[2026].prevision)} % (fourchette à 80 % : {fr(im_m[2026].bas80, 2)} à {fr(im_m[2026].haut80, 2)} %), très près des {fr(fmi_i[2026])} % du FMI. Le glissement annuel d'octobre 2026 est de {fr(gliss_oct26)} % : il est plus haut que la moyenne de l'année, ce qui laisse attendre une inflation plus forte en 2027. Pour 2027, le modèle mensuel donne {fr(im_m[2027].prevision)} %, mais avec une fourchette très large ({fr(im_m[2027].bas80, 1)} à {fr(im_m[2027].haut80, 1)} %) : à un an d'horizon, les prix mensuels n'apportent presque plus rien.</p>

<h3>3.5 Scénarios</h3>
<p>Un scénario n'est pas une prévision : il dit ce qui arriverait si une hypothèse se vérifiait, sans dire laquelle est la plus probable.</p>
{fig('06_scenarios_croissance.png', 'Figure 6. PIB réel selon trois scénarios de croissance, fin 2025 = 100.')}
{t_scg}
<p>Le rythme d'après 2017 et le retour à la moyenne de 1990-2016 viennent de l'étude précédente (l'accélération y était « probable, pas certaine »). La différence au bout de deux ans est de {fr(cum_rythme - cum_retour)} points de PIB. Le FMI est au-dessus des deux ({fr(cum_fmi)} %).</p>
<p><b>Un choc d'inflation chez les partenaires.</b> Dans les données de 1998 à 2024, un point d'inflation de plus chez les sept autres pays de l'UEMOA va avec {fr(choc1.coefficient, 2)} point de plus au Bénin (erreur type {fr(choc1.erreur_type_newey_west, 3)}). On l'applique à trois chocs, sur l'inflation de base de 2027 ({fr(choc1.base_2027, 2)} %). C'est un lien observé, pas une cause démontrée ; le coefficient est un peu plus faible que dans l'étude de diagnostic, où le Nigeria était aussi pris en compte.</p>
{t_sci}"""

    sec5 = f"""
<h2>4. Recommandations</h2>
<ol>{''.join(f'<li><b>{t}</b> {x}</li>' for t, x in RECO)}</ol>
<h2>5. Limites</h2>
<ul>
<li><b>Peu de prévisions.</b> 20 prévisions annuelles et 12 années avec prix mensuels : les écarts entre méthodes sont souvent à la limite de ce qu'on peut affirmer.</li>
<li><b>Données non datées de l'époque.</b> Les valeurs sont celles de l'édition actuelle. Une vraie évaluation « en temps réel » demanderait les éditions anciennes, qui ne sont pas disponibles ici.</li>
<li><b>Les prévisions du FMI ne sont pas évaluées.</b> Les projections passées n'étant pas disponibles, on compare seulement les valeurs de l'édition actuelle à nos fourchettes.</li>
<li><b>Fourchettes à plusieurs années.</b> Elles sont tirées d'erreurs à un an. Pour 2026 et 2027 en croissance, l'incertitude réelle est plus grande.</li>
<li><b>Une seule inflation de référence selon l'évaluation.</b> L'annuel utilise la série du FMI, le mensuel celle des prix ; elles diffèrent de plus d'un demi-point pour {len(ecart_src)} années sur 17.</li>
<li><b>Pas d'indicateur d'activité trimestriel.</b> La croissance ne peut pas être prévue avec des données plus fréquentes : c'est la limite principale de l'étude, et la première recommandation pour les statistiques nationales.</li>
<li><b>Scénarios.</b> Ils sont illustratifs. Aucun ne dit pourquoi la croissance a changé de rythme.</li>
<li><b>Étude de cas.</b> Le lecteur est fictif. Rien ici n'est une position officielle.</li>
</ul>
<h2>Annexes</h2>
<h3>A. Écarts entre prévisions et réalisations, année par année</h3>
<p>Même principe que les tableaux « écarts entre prévisions et réalisations » des rapports de politique monétaire. Chaque case donne la prévision faite un an plus tôt et, entre parenthèses, l'écart avec le réalisé (prévu moins réalisé, en points) ; un écart positif est une prévision trop haute.</p>
{t_ec}
<h3>B. Reproduire l'analyse</h3>
<p><code>python scripts/run_all.py</code> télécharge les données (ou réutilise celles de <code>data/raw/</code>), lance les six scripts R, construit le classeur Excel, les livrables et le journal des vérifications. Prérequis : R 4.4 ou plus avec les paquets de <code>scripts/install_packages.R</code>, Python avec pandas et statsmodels, Node.js, PowerPoint et Microsoft Edge pour les PDF.</p>
<h3>C. Glossaire</h3>
<ul>
<li><b>Prévision pseudo hors échantillon :</b> prévision faite avec les seules données connues à l'époque, comparée ensuite au réalisé.</li>
<li><b>RMSE :</b> erreur quadratique moyenne ; les grosses erreurs pèsent plus.</li>
<li><b>Biais :</b> erreur moyenne ; positive si on prévoit trop haut.</li>
<li><b>Diebold-Mariano :</b> test de l'égalité de précision de deux méthodes.</li>
<li><b>SARIMA :</b> modèle de série temporelle qui tient compte de la saison (le mois de l'année).</li>
<li><b>Glissement annuel :</b> variation des prix d'un mois par rapport au même mois un an plus tôt.</li>
<li><b>Désagrégation temporelle :</b> passage d'une série annuelle à une série plus fréquente.</li>
<li><b>Chow-Lin :</b> désagrégation qui s'appuie sur un indicateur de fréquence plus élevée.</li>
</ul>
<h3>D. Sources</h3>
<ul>
<li>FMI, Perspectives de l'économie mondiale, base DataMapper (NGDP_RPCH, PCPIPCH et autres).</li>
<li>FMI, base de données CPI (indice mensuel des prix à la consommation, api.imf.org).</li>
<li>Banque mondiale, indicateurs de développement dans le monde (contrôle croisé).</li>
<li>Sax, C. et Steiner, P. (2013), « Temporal disaggregation of time series », <i>The R Journal</i>. Chow, G. et Lin, A. (1971), <i>Review of Economics and Statistics</i>. Diebold, F. et Mariano, R. (1995), <i>Journal of Business and Economic Statistics</i>. Harvey, D., Leybourne, S. et Newbold, P. (1997), <i>International Journal of Forecasting</i>.</li>
</ul>"""
    html = f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>{escape(TITRE)}</title><style>{CSS}</style></head><body>{cov}{resume}{sec1}{sec2}{sec3}{sec4}{sec5}</body></html>'
    to_pdf(nb(html), OUT / "Rapport_previsions_macro_Benin.pdf", "_rapport_tmp")


# ------------------------------------------------------------------ note d'une page
def note():
    build_memo(OUT / "Note_previsions_macro_Benin.pdf", title="Note de prévision macroéconomique", topic="Bénin, 2005-2027", date=DATE,
               to=nb(TO), sender=AUTHOR, subject=nb("Quelle méthode pour prévoir la croissance et l'inflation, et que dire pour 2026-2027 ?"),
               bottom_line=nb(BREF), findings=nb(CONSTATS), chart=png_b64("03_mois_connus_et_erreur.png"),
               chart_caption=nb("Erreur sur l'inflation de l'année selon le nombre de mois connus. Ligne rouge : prévision annuelle naïve. Source : FMI."),
               recommendations=nb(RECO), base_and_limits=nb(BASE))


# ------------------------------------------------------------------ support PowerPoint
def deck():
    def img(name, title, heading, bullets, alt):
        return {"type": "image", "title": nb(title), "image": str(FIG / name), "ratio": round(ratio(name), 4), "heading": nb(heading),
                "bullets": nb(bullets), "alt": nb(alt), "boxSize": 12, "source": "Source : FMI (WEO et prix mensuels), Banque mondiale ; calculs de l'auteur."}
    sl = [
        {"type": "title", "title": nb("Prévoir la croissance et l'inflation du Bénin : que valent les modèles ?"),
         "subtitle": nb("Prévisions annuelles, prix mensuels, trimestres estimés et scénarios, de 2005 à 2027"),
         "note": nb(f"Pour : {TO}. Données réelles et publiques. {DATE}.")},
        {"type": "stats", "title": nb("Le plus simple est le plus précis, et les prix mensuels n'aident que tard dans l'année"),
         "stats": nb([{"value": f"{fr(g_m5)} pt", "label": "d'erreur sur la croissance avec la moyenne des 5 dernières années (20 prévisions)", "tone": "bleu"},
                      {"value": f"{fr(i_m5)} pts", "label": "d'erreur sur l'inflation avec la même méthode", "tone": "bleu"},
                      {"value": f"{fr(s6)} pt", "label": "d'erreur sur l'inflation de l'année avec 6 mois de prix connus", "tone": "bon"},
                      {"value": f"{fr(cl.correlation_croissance, 2)}", "label": "corrélation entre trimestres estimés et vrais trimestres", "tone": "mauvais"}]),
         "takeaway": nb("Un modèle compliqué ne se justifie pas avec 35 années. Des trimestres estimés ne sont pas des observations."),
         "source": "Source : FMI (WEO et prix mensuels), Banque mondiale ; calculs de l'auteur."},
        {"type": "process", "title": nb("Comment on juge une prévision"), "hSize": 13, "tSize": 11,
         "steps": nb([{"h": "Prévoir sans tricher", "t": "Pour chaque année de 2005 à 2024, on prévoit avec les seules données connues l'année d'avant."},
                      {"h": "Comparer", "t": "Sept méthodes simples. Erreur moyenne en points de pourcentage."},
                      {"h": "Tester", "t": "Le test de Diebold-Mariano dit si un écart est assez net pour ne pas venir du hasard.", "focus": True},
                      {"h": "Fourchettes", "t": "Elles viennent des erreurs passées de la méthode, pas d'une formule."}])},
        img("01_erreurs_methodes_annuelles.png", f"La moyenne des 5 dernières années est la plus précise, de peu : {fr(g_m5)} point sur la croissance", "Ce qu'il faut retenir",
            [f"Croissance : aucune méthode n'est significativement meilleure (plus petit p : {fr(g_pmin, 2)})", f"Inflation : {fr(i_m5)} point contre {fr(i_naif)} pour le naïf", "1994 fausse les modèles longs"], "Erreur de chaque méthode annuelle"),
        img("02_prevu_contre_realise.png", "La prévision reste près du niveau moyen et ne voit pas les à-coups", "Prévu et réalisé",
            ["Barres : valeur réalisée", "Ligne : prévision faite un an plus tôt", "Les erreurs viennent surtout de la variabilité courante"], "Prévu contre réalisé"),
        img("03_mois_connus_et_erreur.png", f"Les prix mensuels n'aident vraiment qu'à partir du 6e mois : de {fr(s0)} à {fr(s9)} point", "Mois connus",
            [f"0 mois : {fr(s0, 2)}", f"6 mois : {fr(s6, 2)}", f"9 mois : {fr(s9, 2)}", f"Prévision annuelle naïve : {fr(a_naif12, 2)}"], "Erreur selon les mois connus"),
        img("04_trimestres_estimes_et_vrais.png", f"Les trimestres estimés suivent mal les vrais : corrélation de {fr(cl.correlation_croissance, 2)}", "Désagrégation",
            ["Le niveau est assez bien retrouvé", "Les variations trimestrielles ne le sont pas", f"Prévision de l'inflation : {fr(rB.loc['Trimestres estimés (Chow-Lin)'].rmse, 2)} avec les trimestres estimés contre {fr(rB.loc['Annuel : naïf'].rmse, 2)} sans", "Aucun indicateur trimestriel d'activité pour la croissance"], "Trimestres estimés et vrais"),
        img("05_previsions_et_fmi.png", "Les projections du FMI sont dans nos fourchettes à 80 %, mais celles-ci sont larges", "2025-2027",
            [f"Croissance : {fr(gm[2026].prevision)} % (de {fr(gm[2026].bas80)} à {fr(gm[2026].haut80)} %), FMI {fr(fmi_g[2026])} % et {fr(fmi_g[2027])} %", f"Inflation 2026 : {fr(im_m[2026].prevision)} % avec 10 mois connus, FMI {fr(fmi_i[2026])} %", f"Glissement annuel d'octobre 2026 : {fr(gliss_oct26)} %"], "Prévisions et projections du FMI"),
        img("06_scenarios_croissance.png", f"Fin 2027, le PIB diffère de {fr(cum_rythme - cum_retour)} points entre les deux rythmes", "Scénarios",
            [f"Rythme depuis 2017 : {fr(g_ap)} % par an", f"Retour à 1990-2016 : {fr(g_av)} % par an", f"Choc de +1 point chez les partenaires : environ +{fr(choc1.effet_sur_le_benin, 1)} point au Bénin"], "Scénarios de croissance"),
        {"type": "bullets", "title": nb("Quatre recommandations"), "bullets": nb([{"text": t, "bold": True} for t, x in RECO]),
         "source": "Le détail de chaque recommandation est dans la note et le rapport."},
        {"type": "bullets", "title": nb("Limites : ce que cette étude ne dit pas"),
         "bullets": nb(["20 prévisions annuelles et 12 années avec prix mensuels : des écarts souvent à la limite", "Données de l'édition actuelle, pas celles de l'époque", "Prévisions passées du FMI non disponibles, donc non évaluées",
                        "Fourchettes à 2 et 3 ans tirées d'erreurs à un an : sous-estimées", "Pas d'indicateur d'activité trimestriel pour le Bénin", "Étude de cas fictive : aucune position officielle"]),
         "source": "Voir le rapport complet pour les tests et les tableaux."},
    ]
    spec = {"meta": {"title": nb(TITRE), "author": AUTHOR, "footer": nb("Prévisions macroéconomiques du Bénin | Données réelles et publiques | Étude de cas")}, "slides": sl}
    build_deck(spec, OUT / "Benin_previsions_macro.pptx", "contenu_support.json")


if __name__ == "__main__":
    rapport()
    print("Rapport écrit.")
    note()
    print("Note écrite.")
    deck()
    print("Support écrit.")
