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
from livrables import EDGE, build_deck  # noqa: E402
from note_simple import SIGNATURE, build_note, image  # noqa: E402

T, FIG, OUT = ROOT / "tables", ROOT / "figures", ROOT / "livrables"
OUT.mkdir(exist_ok=True)
DATE = "24 décembre 2026"
AUTHOR = "Ronald Oladé Dossou-Kohi"
TO = "Toute personne qui prépare une prévision annuelle de croissance ou d'inflation"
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
# Plus petit p parmi les méthodes qui font mieux que le repère (naïf ou moyenne depuis 1990)
_g = er[er.variable == "Croissance"]
g_pmin = min(_g[_g.rmse < g_naif].p_dm_contre_naif.min(), _g[_g.rmse < g_moy].p_dm_contre_moyenne.min())
fen = rd("10e_sensibilite_fenetre_et_source.csv").set_index(["variable", "source", "annees_dans_la_moyenne"])
f6, f7, f5 = (fen.loc[("Croissance", "FMI", k)] for k in (6, 7, 5))
i_p_bm = fen.loc[("Inflation", "Banque mondiale", 5)].p_dm_contre_naif
g_best_other = er[(er.variable == "Croissance") & (er.methode != M5)].rmse.min()
meilleure_g = er[er.variable == "Croissance"].sort_values("rmse").methode.iloc[0]
choc = rd("10d_erreurs_selon_les_periodes.csv")
mens = rd("12c_erreurs_inflation_selon_les_mois_connus.csv")


def mm(meth, m):
    return mens[(mens.methode == meth) & (mens.mois_connus == m)].rmse.iloc[0]


s0, s3, s6, s8, s9 = (mm("Prix au dernier niveau connu", m) for m in (0, 3, 6, 8, 9))
p6, p8 = (mens[(mens.methode == "Prix au dernier niveau connu") & (mens.mois_connus == m)].p_contre_naif.iloc[0] for m in (6, 8))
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


gm = {a: s_("Croissance", a, "Moyenne") for a in (2026, 2027)}
im_a = {a: s_("Inflation", a, "Moyenne") for a in (2026, 2027)}
im_m = {a: s_("Inflation", a, "Prix mensuels") for a in (2026, 2027)}
fmi_g = {a: gm[a].fmi for a in gm}
fmi_i = {a: im_a[a].fmi for a in im_a}
cum_rythme, cum_retour, cum_fmi = sc_g["cumul 2026-2027"][0], sc_g["cumul 2026-2027"][1], sc_g["cumul 2026-2027"][2]
g_ap, g_av = sc_g["2026"][0], sc_g["2026"][1]
choc1 = sc_i.iloc[0]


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
BREF = (f"Sur 20 prévisions à un an (2005-2024), aucune méthode ne prévoit nettement mieux la croissance du Bénin qu'une simple moyenne des 5 dernières années (erreur de {fr(g_m5)} point). "
        f"Pour l'inflation, les prix mensuels font nettement mieux que l'inflation de l'an dernier à partir de 8 mois connus : l'erreur tombe de {fr(a_naif12)} à {fr(s8)} point. "
        f"Des trimestres estimés à partir de chiffres annuels n'améliorent pas la prévision.")

CONSTATS = [
    ("Les modèles ne battent guère une moyenne simple.",
     f"Pour la croissance, aucune méthode n'est significativement meilleure que la prévision naïve ou que la moyenne depuis 1990 (test de Diebold-Mariano : p d'au moins {fr(g_pmin, 2)}). "
     f"Pour l'inflation, la moyenne des 5 dernières années fait mieux que la prévision naïve ({fr(i_m5)} contre {fr(i_naif)} points, à la limite du significatif : p = {fr(i_p_naif, 2)}) et que la moyenne depuis 1990 ({fr(i_moy)} points, p = {fr(i_p_moy, 2)})."),
    ("Les prix mensuels aident, mais tard dans l'année.",
     f"Erreur sur l'inflation de l'année : {fr(s0, 2)} point sans aucun mois connu, {fr(s6, 2)} avec 6 mois, {fr(s8, 2)} avec 8 mois, contre {fr(a_naif12, 2)} si l'on répète l'inflation de l'an dernier. Le gain est possible, pas prouvé, à 6 mois (p = {fr(p6, 2)}) et net à 8 mois (p = {fr(p8, 2)})."),
    ("Les trimestres estimés n'améliorent pas la prévision.",
     f"Avec les vrais trimestres cachés, on mesure qu'ils sont retrouvés avec une corrélation de {fr(cl.correlation_croissance, 2)} seulement. Pour la croissance, sans indicateur trimestriel, l'erreur monte à {fr(rC.loc['Trimestres estimés (Denton)'].rmse)} points contre {fr(rC.loc['Annuel : moyenne des 5 dernières'].rmse)}."),
    ("Pour 2026 et 2027, la règle simple et le FMI donnent presque la même croissance.",
     f"Croissance : {fr(gm[2026].prevision)} % par an (fourchette 2026 à 80 % : {fr(gm[2026].bas80)} à {fr(gm[2026].haut80)} %), contre {fr(fmi_g[2026])} % et {fr(fmi_g[2027])} % pour le FMI en 2026 et 2027. "
     f"Inflation 2026 : {fr(im_m[2026].prevision)} %, avec dix mois de prix connus ; le FMI donne {fr(fmi_i[2026])} %."),
]
RECO = [
    ("Croissance : partir de la moyenne des 5 dernières années, toujours avec une fourchette.",
     "Un modèle plus compliqué ne la remplace que s'il fait nettement mieux sur les prévisions passées."),
    ("Inflation : attendre 8 mois de prix publiés avant de resserrer la prévision.",
     f"Ensuite, supposer que les prix restent au dernier niveau connu (erreur de {fr(s8)} point). Avant, donner deux repères : l'inflation de l'an dernier et la moyenne des 5 dernières années."),
    ("Trimestres : ne pas présenter des trimestres estimés comme des observations.",
     "La BCEAO et l'INStaD publient de vrais chiffres trimestriels pour le Bénin. Les tester est la prochaine étape."),
    ("Budget : partir d'une fourchette de croissance, pas d'un seul chiffre.",
     f"Pour 2026, retenir {fr(gm[2026].bas80)} à {fr(gm[2026].haut80)} %, autour de {fr(gm[2026].prevision)} %, et tester le budget avec {fr(g_av)} % (moyenne de 1990-2016) : le PIB de fin 2027 serait alors {fr(cum_rythme - cum_retour)} points plus bas qu'au rythme depuis 2017."),
]
BASE = ("Données publiques du FMI et de la Banque mondiale, édition actuelle, PIB en ancienne base. Vingt prévisions pour l'annuel, douze pour les prix mensuels : "
        "peu pour départager des méthodes proches. Étude indépendante, sans lien avec une administration réelle.")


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
<p>Une équipe d'économistes (cas fictif) doit chaque année annoncer la croissance et l'inflation à venir. Elle se demande trois choses : quel modèle utiliser, si des prix mensuels ou des trimestres peuvent améliorer ses prévisions, et dans quelle fourchette placer sa prévision.</p>
<h3>Ce qu'on a cherché, et ce qu'on a trouvé</h3>
<ul>
<li><b>Annuel (FMI et Banque mondiale).</b> Croissance et inflation de 1990 à 2024, soit 35 années. Les huit pays de l'UEMOA et le Nigeria. C'est peu pour estimer un modèle.</li>
<li><b>Prix mensuels (FMI, base CPI).</b> Un indice des prix du Bénin existe chaque mois de janvier 2008 à octobre 2026, sans aucune lacune (226 mois). Les prix des huit pays de l'UEMOA et du Nigeria sont aussi disponibles, à partir de 1997 à 2010 selon les pays.</li>
<li><b>PIB trimestriel : publié, mais non utilisé ici.</b> La BCEAO (Bulletin trimestriel des statistiques) donne la croissance trimestrielle du Bénin : 6,9 % puis 6,6 % aux deux premiers trimestres de 2026, soit 6,75 % en moyenne, proche de notre prévision pour l'année ({fr(gm[2026].prevision)} %). Elle donne aussi la production industrielle. L'INStaD publie des comptes trimestriels. L'étude teste seulement des trimestres estimés.</li>
</ul>
<p>L'évaluation va jusqu'en 2024. Les prévisions 2026-2027 partent de 2025, dont la valeur est aussi publiée par la Banque mondiale. Les valeurs du FMI pour 2026 et après sont des projections : elles servent de point de comparaison et ne sont jamais utilisées pour estimer un modèle. Les prix mensuels, eux, sont observés jusqu'en octobre 2026. Les fichiers bruts sont dans <code>data/raw/</code>, jamais modifiés, avec leur empreinte SHA-256.</p>
<h3>Deux séries d'inflation qui ne se superposent pas toujours</h3>
<p>L'inflation annuelle calculée à partir des prix mensuels (moyenne de l'indice d'une année sur l'autre) et celle publiée par le FMI diffèrent de plus d'un demi-point pour {len(ecart_src)} années sur 17 : {ecart_txt}. Pour le reste, elles s'accordent. L'évaluation annuelle utilise la série du FMI (comme l'étude précédente) ; l'évaluation mensuelle utilise celle des prix mensuels, pour que les méthodes soient comparées à la même cible.</p>"""

    sec2 = """
<h2>2. La méthode en bref</h2>
<ul>
<li><b>Prévisions « pseudo hors échantillon ».</b> Pour chaque année de 2005 à 2024, on prévoit l'année avec les seules données connues l'année précédente, puis on compare au réalisé. On ne triche pas avec le futur. Limite : on utilise l'édition actuelle des données, pas celles de l'époque, qui ont pu être révisées.</li>
<li><b>Méthodes volontairement simples.</b> Naïf (la dernière valeur), moyenne depuis 1990, moyenne des 5 dernières années, AR(1) (la valeur de l'an dernier pèse sur celle de cette année), ARIMA choisi par le critère BIC, AR(1) avec l'inflation des partenaires, et la moyenne de trois d'entre elles (« combinaison »). Avec 35 années, un modèle plus riche ne se justifie pas.</li>
<li><b>Mesure d'erreur.</b> L'erreur quadratique moyenne (RMSE) en points de pourcentage : plus elle est petite, mieux c'est. Les grosses erreurs y pèsent plus. On donne aussi l'erreur absolue moyenne et le biais (prévision trop haute ou trop basse en moyenne).</li>
<li><b>Test de Diebold-Mariano.</b> Il dit si l'écart d'erreur entre deux méthodes est assez net pour ne pas venir du hasard (correction de Harvey, Leybourne et Newbold, utile avec peu de prévisions).</li>
<li><b>Prix mensuels.</b> Pour 0 à 11 mois connus d'une année passée, on prévoit l'inflation de l'année avec les mois déjà connus, de deux façons : les prix restent au dernier niveau connu, ou leur hausse sur un an reste celle du dernier mois connu. Un modèle SARIMA choisi automatiquement donnait exactement la première règle (marche aléatoire).</li>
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
<p><b>Trois fragilités.</b> Le choix de 5 années est une convention : avec 6 ou 7 années, l'erreur sur la croissance serait un peu plus faible ({fr(f6.rmse, 2)} et {fr(f7.rmse, 2)} contre {fr(f5.rmse, 2)}), sans différence nette avec le naïf. Depuis 2017, cette moyenne prévoit trop bas : {fr(-f5.biais_depuis_2017, 2)} point de moins que la croissance réelle, en moyenne. Enfin, avec l'inflation de la Banque mondiale, l'avantage sur le naïf n'est plus à la limite du significatif (p = {fr(i_p_bm, 2)}).</p>
<p><b>Les années de chocs.</b> Les années du Covid et du choc des prix (2020 à 2022) ne sont pas les pires : l'erreur est de {fr(choc[(choc.variable=='Croissance') & (choc.periode.str.startswith('Covid'))].rmse.iloc[0], 2)} point sur la croissance et de {fr(choc[(choc.variable=='Inflation') & (choc.periode.str.startswith('Covid'))].rmse.iloc[0], 2)} sur l'inflation, contre {fr(choc[(choc.variable=='Croissance') & (choc.periode.str.startswith('Autres'))].rmse.iloc[0], 2)} et {fr(choc[(choc.variable=='Inflation') & (choc.periode.str.startswith('Autres'))].rmse.iloc[0], 2)} les autres années (calculs faits avec la combinaison des méthodes). Trois années seulement : on ne peut pas en conclure grand-chose, sinon que ces chocs n'ont pas dégradé la méthode de façon visible.</p>
{t_choc}

<h3>3.2 Prix mensuels : un vrai gain, mais seulement quand l'année est bien avancée</h3>
{fig('03_mois_connus_et_erreur.png', "Figure 3. Erreur sur l'inflation de l'année, selon le nombre de mois connus.")}
<p>Sans aucun mois connu, la règle mensuelle ne fait pas mieux qu'une simple prévision annuelle naïve ({fr(s0, 2)} contre {fr(a_naif12, 2)} point). Avec 3 mois, l'erreur reste de {fr(s3, 2)} point. Avec 6 mois, elle tombe à {fr(s6, 2)} point, et à {fr(s9, 2)} avec 9 mois. Garder les prix au dernier niveau est meilleur que garder leur hausse sur un an les premiers mois ({fr(s0, 2)} contre {fr(gl0, 2)} sans mois connu), puis les deux se rejoignent ({fr(s9, 2)} contre {fr(gl9, 2)} à 9 mois). <b>Les prix mensuels améliorent surtout ce qu'on sait déjà : plus on connaît de mois, moins il reste à prévoir.</b></p>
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
<p><b>Et pour la croissance ?</b> Des chiffres trimestriels existent (BCEAO, INStaD), mais ils ne sont pas utilisés ici. On teste donc seulement une interpolation sans indicateur (Denton-Cholette), qui lisse l'annuel.</p>
{t_C}
<p>Les trimestres lissés font nettement moins bien que la moyenne des 5 dernières années ({fr(rC.loc['Trimestres estimés (Denton)'].rmse, 2)} contre {fr(rC.loc['Annuel : moyenne des 5 dernières'].rmse, 2)} point). Sans information trimestrielle réelle, cette technique n'aide pas à prévoir la croissance.</p>"""

    sec4 = f"""
<h2 class="pb">3.4 Prévisions 2026-2027 et comparaison avec le FMI</h2>
{fig('05_previsions_et_fmi.png', 'Figure 5. Croissance et inflation du Bénin : historique, prévisions avec fourchettes et projections du FMI.')}
{t_syn}
<p><b>Croissance.</b> La moyenne des 5 dernières années donne {fr(gm[2026].prevision)} % par an, avec une fourchette à 80 % de {fr(gm[2026].bas80)} à {fr(gm[2026].haut80)} %. Le FMI donne {fr(fmi_g[2026])} % en 2026 et {fr(fmi_g[2027])} % en 2027 : presque la même chose. La fourchette de 2026 vient des erreurs à un an, celle de 2027 des erreurs à deux ans. Refaite année par année avec les seules erreurs déjà connues, la fourchette à 80 % a contenu la vraie croissance 11 à 13 fois sur 15, selon les années d'erreurs prises en compte.</p>
<p><b>Inflation.</b> 2025 se connaît maintenant : {fr(infl25_obs)} %. Pour 2026, avec dix mois de prix connus, un modèle mensuel donne {fr(im_m[2026].prevision)} % (fourchette à 80 % : {fr(im_m[2026].bas80, 2)} à {fr(im_m[2026].haut80, 2)} %), très près des {fr(fmi_i[2026])} % du FMI. Le glissement annuel d'octobre 2026 est de {fr(gliss_oct26)} % : il est plus haut que la moyenne de l'année, ce qui laisse attendre une inflation plus forte en 2027. Pour 2027, le modèle mensuel donne {fr(im_m[2027].prevision)} %, mais avec une fourchette très large ({fr(im_m[2027].bas80, 1)} à {fr(im_m[2027].haut80, 1)} %) : à un an d'horizon, les prix mensuels n'apportent presque plus rien.</p>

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
<li><b>Données non datées de l'époque.</b> Les valeurs sont celles de l'édition actuelle. Une vraie évaluation « en temps réel » demanderait les éditions anciennes : elles existent, mais ne sont pas utilisées ici.</li>
<li><b>Les prévisions du FMI ne sont pas évaluées.</b> Les anciennes éditions existent, mais elles ne sont pas utilisées ici : on compare seulement les valeurs de l'édition actuelle à nos fourchettes.</li>
<li><b>Fourchettes à plusieurs années.</b> Celle de 2026 vient des erreurs passées à un an, celle de 2027 des erreurs à deux ans. Avec si peu d'années, elles restent approximatives.</li>
<li><b>Une seule inflation de référence selon l'évaluation.</b> L'annuel utilise la série du FMI, le mensuel celle des prix ; elles diffèrent de plus d'un demi-point pour {len(ecart_src)} années sur 17.</li>
<li><b>Vrais trimestres non utilisés.</b> La BCEAO et l'INStaD publient des chiffres trimestriels d'activité pour le Bénin. Ne pas les avoir testés est la limite principale de l'étude.</li>
<li><b>PIB en ancienne base.</b> En juin 2026, l'INStaD a revu le PIB de 2023 en hausse de 25,2 % (nouvelle base 2023). Les données du FMI utilisées ici sont encore dans l'ancienne base. Cela change le niveau du PIB. Les taux de croissance passés pourront être révisés.</li>
<li><b>Scénarios.</b> Ils sont illustratifs. Aucun ne dit pourquoi la croissance a changé de rythme.</li>
<li><b>Étude de cas.</b> Le lecteur est fictif. Rien ici n'est une position officielle.</li>
</ul>
<h2>Annexes</h2>
<h3>A. Écarts entre prévisions et réalisations, année par année</h3>
<p>Même principe que les tableaux « écarts entre prévisions et réalisations » des rapports de politique monétaire. Chaque case donne la prévision faite un an plus tôt et, entre parenthèses, l'écart avec le réalisé (prévu moins réalisé, en points) ; un écart positif est une prévision trop haute.</p>
{t_ec}
<h3>B. Reproduire l'analyse</h3>
<p><code>python scripts/run_all.py</code> télécharge les données (ou réutilise celles de <code>data/raw/</code>), lance les sept scripts R, construit le classeur Excel, les livrables et le journal des vérifications. Prérequis : R 4.4 ou plus avec les paquets de <code>scripts/install_packages.R</code>, Python avec pandas et statsmodels, Node.js, PowerPoint et Microsoft Edge pour les PDF.</p>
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
def graphique_croissance():
    """Croissance observée depuis 2010, puis prévision 2026-2027 avec sa fourchette."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    obs = panel[(panel.pays == "BEN") & panel.annee.between(2010, 2025)].set_index("annee").croissance
    f_, ax = plt.subplots(figsize=(7.4, 1.95))
    ax.bar(obs.index, obs, color="#1F4E79", width=0.66)
    ax.bar([2026, 2027], [gm[a].prevision for a in (2026, 2027)], color="#A9C1DA", width=0.66)
    for a in (2026, 2027):
        ax.plot([a, a], [gm[a].bas80, gm[a].haut80], color="#14213D", linewidth=1.6)
        ax.text(a, gm[a].haut80 + 0.25, fr(gm[a].haut80), ha="center", fontsize=9.5, color="#14213D")
        ax.text(a, gm[a].bas80 - 1.35, fr(gm[a].bas80), ha="center", fontsize=9.5, color="#14213D")
    for a, v in obs.items():
        ax.text(a, v + 0.2, fr(v), ha="center", fontsize=9, color="#14213D")
    ax.text(2027.5, gm[2027].prevision, f"prévision\n{fr(gm[2027].prevision)} %", va="center", fontsize=10, color="#14213D")
    ax.set(xlim=(2009.4, 2029), ylim=(0, 11.2), xticks=list(range(2010, 2028)), yticks=[])
    ax.tick_params(length=0, labelsize=9.5)
    for c in ("top", "right", "left"):
        ax.spines[c].set_visible(False)
    f_.tight_layout(pad=0.3)
    return image(f_)


def note():
    """Écrite pour quelqu'un qui découvre l'étude : pas de terme technique sans explication."""
    build_note(
        OUT / "Note_previsions_macro_Benin.pdf",
        titre=f"Bénin : environ {fr(gm[2026].prevision, 0)} % de croissance attendue en 2026, et un budget à tester avec {fr(g_av)} %",
        qui=SIGNATURE + "J'ai refait 20 années de prévisions avec plusieurs méthodes, puis comparé chacune à ce qui s'est vraiment passé. Outils : R, Python, Excel.",
        question="Pour préparer son budget, un État doit prévoir deux chiffres : de combien l'économie va grandir (la croissance) et de combien les prix vont monter (l'inflation). "
                 "S'il prévoit trop haut, les impôts attendus n'arrivent pas. Quelle méthode se trompe le moins, et que donne-t-elle pour le Bénin ?",
        reponse=f"<b>Pour la croissance, la méthode la plus simple suffit : prendre la moyenne des cinq dernières années.</b> Elle donne {fr(gm[2026].prevision)} % en 2026 comme en 2027. "
                f"Comme elle se trompe souvent d'un à deux points, il faut garder en tête une fourchette : de {fr(gm[2026].bas80)} à {fr(gm[2026].haut80)} % en 2026. "
                f"Les prix, eux, monteraient peu en 2026 : {fr(im_m[2026].prevision)} %, d'après les prix déjà connus de janvier à octobre.",
        graphique_titre="Croissance du Bénin, en %. Trait noir : la fourchette calculée à partir des erreurs passées (8 chances sur 10)",
        graphique=graphique_croissance(),
        constats=[
            ("Les calculs plus compliqués n'apportent presque rien.",
             "J'ai essayé sept façons de prévoir la croissance, dont cette moyenne, avec les seuls chiffres connus avant chaque année à prévoir. Aucune ne fait nettement mieux qu'elle."),
            ("Pour les prix, on peut prévoir l'année dès que les chiffres d'août sont sortis.",
             f"Avec huit mois de prix connus, on se trompe de {fr(s8)} point en moyenne, contre {fr(a_naif12)} si l'on reprend le chiffre de l'année d'avant."),
            ("Un retour au rythme d'avant 2017 coûterait cher.",
             f"De 1990 à 2016, l'économie grandissait de {fr(g_av)} % par an. À ce rythme, elle grandirait de {fr(cum_retour, 0)} % au total en 2026 et 2027. Au rythme de 2017 à 2024 ({fr(g_ap)} % par an), ce serait {fr(cum_rythme, 0)} %."),
        ],
        recommandations=[
            (f"Écrire le budget avec {fr(gm[2026].prevision, 0)} % de croissance,", f"et indiquer à côté la fourchette : de {fr(gm[2026].bas80)} à {fr(gm[2026].haut80)} %."),
            (f"Vérifier que le budget tient encore avec {fr(g_av)} %,", "le rythme d'avant 2017, et choisir à l'avance les dépenses à reporter dans ce cas."),
            ("Refaire la prévision des prix chaque année en septembre,", "quand les prix de janvier à août sont publiés."),
        ],
        reserves=[
            f"Le Fonds monétaire international (FMI) prévoit presque la même croissance : {fr(fmi_g[2026], 0)} % en 2026, {fr(fmi_g[2027])} % en 2027. Les deux peuvent se tromper.",
            f"Aucune de ces méthodes ne voit venir une crise ou une sécheresse. Pour les prix de 2027, il est trop tôt : environ {fr(im_m[2027].prevision)} %, mais la fourchette va de {fr(im_m[2027].bas80)} à {fr(im_m[2027].haut80)} %.",
            "En juin 2026, le Bénin a revu la mesure de son économie. Ces prévisions, faites avec les anciens chiffres, seront à refaire.",
        ],
        sources="Sources : FMI et Banque mondiale. Étude indépendante, sans lien avec une administration. Rapport complet, tableaux et code : github.com/Oladk/benin-macro-forecast-uemoa")


# ------------------------------------------------------------------ support PowerPoint
def deck():
    def img(name, title, heading, bullets, alt):
        return {"type": "image", "title": nb(title), "image": str(FIG / name), "ratio": round(ratio(name), 4), "heading": nb(heading),
                "bullets": nb(bullets), "alt": nb(alt), "boxSize": 12, "source": "Source : FMI (WEO et prix mensuels), Banque mondiale ; calculs de l'auteur."}
    sl = [
        {"type": "title", "title": nb("Prévoir la croissance et l'inflation du Bénin : que valent les modèles ?"),
         "subtitle": nb("Prévisions annuelles, prix mensuels, trimestres estimés et scénarios, de 2005 à 2027"),
         "note": nb(f"Pour : {TO}. Données réelles et publiques. {DATE}.")},
        {"type": "stats", "title": nb("Aucune méthode ne bat nettement une moyenne simple, et les prix mensuels n'aident que tard dans l'année"),
         "stats": nb([{"value": f"{fr(g_m5)} pt", "label": "d'erreur sur la croissance avec la moyenne des 5 dernières années (20 prévisions)", "tone": "bleu"},
                      {"value": f"{fr(i_m5)} pts", "label": "d'erreur sur l'inflation avec la même méthode", "tone": "bleu"},
                      {"value": f"{fr(s6)} pt", "label": "d'erreur sur l'inflation de l'année avec 6 mois de prix connus", "tone": "bon"},
                      {"value": f"{fr(cl.correlation_croissance, 2)}", "label": "corrélation entre trimestres estimés et vrais trimestres", "tone": "mauvais"}]),
         "takeaway": nb("Un modèle compliqué ne se justifie pas avec 35 années. Des trimestres estimés ne sont pas des observations."),
         "source": "Source : FMI (WEO et prix mensuels), Banque mondiale ; calculs de l'auteur."},
        {"type": "process", "title": nb("Comment on juge une prévision"), "hSize": 13, "tSize": 11,
         "steps": nb([{"h": "Prévoir sans tricher", "t": "Pour chaque année de 2005 à 2024, on prévoit avec les seules données connues l'année d'avant."},
                      {"h": "Comparer", "t": "Six méthodes simples et une combinaison ; l'une d'elles (ARIMA) revient à la moyenne depuis 1990. Erreur moyenne en points de pourcentage."},
                      {"h": "Tester", "t": "Le test de Diebold-Mariano dit si un écart est assez net pour ne pas venir du hasard.", "focus": True},
                      {"h": "Fourchettes", "t": "Elles viennent des erreurs passées de la méthode, pas d'une formule."}])},
        img("01_erreurs_methodes_annuelles.png", f"La moyenne des 5 dernières années est la plus précise, de peu : {fr(g_m5)} point sur la croissance", "Ce qu'il faut retenir",
            [f"Croissance : aucune méthode n'est significativement meilleure (p d'au moins {fr(g_pmin, 2)})", f"Inflation : {fr(i_m5)} points contre {fr(i_naif)} pour le naïf", "1994 fausse les modèles longs"], "Erreur de chaque méthode annuelle"),
        img("02_prevu_contre_realise.png", "La prévision reste près du niveau moyen et ne voit pas les à-coups", "Prévu et réalisé",
            ["Barres : valeur réalisée", "Ligne : prévision faite un an plus tôt", "Les erreurs viennent surtout de la variabilité courante"], "Prévu contre réalisé"),
        img("03_mois_connus_et_erreur.png", f"Les prix mensuels aident nettement à partir de 8 mois connus : {fr(s8)} point d'erreur", "Mois connus",
            [f"0 mois : {fr(s0, 2)}", f"6 mois : {fr(s6, 2)}", f"8 mois : {fr(s8, 2)}", f"Prévision annuelle naïve : {fr(a_naif12, 2)}"], "Erreur selon les mois connus"),
        img("04_trimestres_estimes_et_vrais.png", f"Les trimestres estimés suivent mal les vrais : corrélation de {fr(cl.correlation_croissance, 2)}", "Désagrégation",
            ["Le niveau est assez bien retrouvé", "Les variations trimestrielles ne le sont pas", f"Prévision de l'inflation : {fr(rB.loc['Trimestres estimés (Chow-Lin)'].rmse, 2)} avec les trimestres estimés contre {fr(rB.loc['Annuel : naïf'].rmse, 2)} sans", "Vrais trimestres publiés (BCEAO, INStaD), non utilisés ici"], "Trimestres estimés et vrais"),
        img("05_previsions_et_fmi.png", "Les projections du FMI sont dans nos fourchettes à 80 %, mais celles-ci sont larges", "2026-2027",
            [f"Croissance : {fr(gm[2026].prevision)} % (de {fr(gm[2026].bas80)} à {fr(gm[2026].haut80)} %), FMI {fr(fmi_g[2026])} % et {fr(fmi_g[2027])} %", f"Inflation 2026 : {fr(im_m[2026].prevision)} % avec 10 mois connus, FMI {fr(fmi_i[2026])} %", f"Glissement annuel d'octobre 2026 : {fr(gliss_oct26)} %"], "Prévisions et projections du FMI"),
        img("06_scenarios_croissance.png", f"Fin 2027, le PIB diffère de {fr(cum_rythme - cum_retour)} points entre les deux rythmes", "Scénarios",
            [f"Rythme depuis 2017 : {fr(g_ap)} % par an", f"Retour à 1990-2016 : {fr(g_av)} % par an", f"Choc de +1 point chez les partenaires : environ +{fr(choc1.effet_sur_le_benin, 1)} point au Bénin"], "Scénarios de croissance"),
        {"type": "table", "title": nb("Quatre recommandations"), "header": nb(["Recommandation", "Ce que cela veut dire"]), "rows": nb([[t, x] for t, x in RECO]),
         "colW": [3.4, 5.6], "fontSize": 11, "source": "Étude de cas indépendante."},
        {"type": "bullets", "title": nb("Limites : ce que cette étude ne dit pas"),
         "bullets": nb(["20 prévisions annuelles et 12 années avec prix mensuels : des écarts souvent à la limite", "Données de l'édition actuelle, pas celles de l'époque", "Anciennes prévisions du FMI : elles existent, mais ne sont pas évaluées ici",
                        "PIB en ancienne base : +25,2 % sur 2023 depuis juin 2026", "Vrais trimestres (BCEAO, INStaD) non utilisés", "Étude de cas fictive : aucune position officielle"]),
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
