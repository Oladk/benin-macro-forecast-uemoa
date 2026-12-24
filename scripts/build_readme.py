"""Écrit README.md. Tous les chiffres viennent des tableaux (via build_deliverables.py, qui les lit)."""
from pathlib import Path

import build_deliverables as b
from build_deliverables import fr

ROOT = Path(__file__).resolve().parents[1]
reco = "\n".join(f"{i}. {t} {x}" for i, (t, x) in enumerate(b.RECO, 1))

txt = f"""# Bénin : aucune méthode ne prévoit nettement mieux la croissance qu'une simple moyenne, et les prix mensuels n'aident nettement à prévoir l'inflation qu'à partir de 8 mois connus

**Données réelles et publiques :** FMI (Perspectives de l'économie mondiale et prix mensuels) et Banque mondiale, huit pays de l'UEMOA et le Nigeria. Étude indépendante, sans lien avec une administration réelle.

**La question.** Quelle méthode prévoit le mieux la croissance et l'inflation du Bénin ? Des prix mensuels ou des trimestres estimés à partir de données annuelles améliorent-ils la prévision ? Quelle fourchette donner pour 2026 et 2027 ?

**Ce que montrent les chiffres.**
- Sur 20 prévisions à un an (2005-2024), la moyenne des 5 dernières années est la plus précise : erreur de {fr(b.g_m5)} point sur la croissance et de {fr(b.i_m5)} points sur l'inflation. Pour la croissance, aucune différence entre méthodes n'est significative (p d'au moins {fr(b.g_pmin, 2)} pour les méthodes qui font mieux que les deux repères). Depuis 2017, cette moyenne prévoit trop bas, de {fr(-b.f5.biais_depuis_2017, 2)} point en moyenne.
- Des prix mensuels réels réduisent l'erreur sur l'inflation de l'année : {fr(b.s0, 2)} point sans mois connu, {fr(b.s6, 2)} avec 6 mois, {fr(b.s8, 2)} avec 8 mois. Répéter l'inflation de l'an dernier donne {fr(b.a_naif12, 2)}. Le gain est possible, pas prouvé, à 6 mois (p = {fr(b.p6, 2)}) et net à 8 mois (p = {fr(b.p8, 2)}).
- Des trimestres estimés à partir de l'annuel n'ajoutent pas d'information : corrélation de {fr(b.cl.correlation_croissance, 2)} avec les vrais trimestres, et pas de gain de prévision.
- 2026-2027 : croissance {fr(b.gm[2026].prevision)} % par an (fourchette 2026 à 80 % : {fr(b.gm[2026].bas80)} à {fr(b.gm[2026].haut80)} %), contre {fr(b.fmi_g[2026])} % et {fr(b.fmi_g[2027])} % pour le FMI. Inflation 2026 : {fr(b.im_m[2026].prevision)} %, avec dix mois de prix connus.

![Erreur sur l'inflation de l'année selon le nombre de mois connus](figures/03_mois_connus_et_erreur.png)

**Recommandations :**
{reco}

**Livrables :** [note d'une page](livrables/Note_previsions_macro_Benin.pdf) · [rapport complet](livrables/Rapport_previsions_macro_Benin.pdf) · [support de présentation](livrables/Benin_previsions_macro.pdf) ([PowerPoint](livrables/Benin_previsions_macro.pptx)) · [classeur Excel](livrables/Benin_previsions_macro.xlsx) · [journal des vérifications](docs/journal_des_controles.md)

> **In short (English).** Can simple methods forecast Benin's growth and inflation? Over 20 one-year-ahead forecasts (2005-2024), no method clearly beats a five-year average for growth (typical error: {b.g_m5:.1f} points). For inflation, monthly prices clearly help once eight months of the year are known: the error falls from {b.a_naif12:.1f} to {b.s8:.1f} points. The rule is simple: assume prices stay at their last known level. Quarters estimated from annual data do not improve the forecast. For 2026, growth is put at {b.gm[2026].prevision:.1f}% (80% range: {b.gm[2026].bas80:.1f} to {b.gm[2026].haut80:.1f}%). Official quarterly data exist but were not used here.

---

## Quelques mots utilisés ici

- **Prévision pseudo hors échantillon.** Une prévision refaite pour une année passée avec les seules données connues à l'époque, comparée ensuite au réalisé.
- **RMSE.** L'erreur moyenne d'une méthode, en points de pourcentage ; les grosses erreurs pèsent plus.
- **p-value (test de Diebold-Mariano).** La probabilité d'un écart au moins aussi grand entre deux méthodes si elles étaient aussi précises l'une que l'autre. Un p supérieur à 0,10 : on ne peut pas dire qu'une méthode fait mieux.
- **Désagrégation temporelle.** Le passage d'une série annuelle à des trimestres (méthodes de Chow-Lin, Fernández, Litterman, Denton). Les trimestres obtenus sont des estimations.

## 1. Le contexte

Une équipe d'économistes (cas fictif) prépare ses prévisions de fin d'année. Elle doit choisir une méthode, dire si des données plus fréquentes l'aideraient, et donner une fourchette plutôt qu'un chiffre unique.

## 2. Les questions et la décision éclairée

1. Quelle méthode simple prévoit le mieux la croissance et l'inflation à un an ?
2. Les prix mensuels, une fois quelques mois de l'année connus, améliorent-ils la prévision de l'inflation de l'année ?
3. Des trimestres estimés à partir de données annuelles (désagrégation temporelle) améliorent-ils la prévision ?
4. Où se place la prévision 2026-2027 par rapport aux projections du FMI, et que changent deux scénarios de croissance ?

Ce que cela aide à décider : garder une méthode de référence simple, savoir à quel moment de l'année publier une prévision d'inflation plus précise, ne pas fabriquer de trimestres, et présenter une fourchette.

## 3. Les données

| | |
|---|---|
| Sources | [FMI, base DataMapper](https://www.imf.org/external/datamapper) (annuel) ; [FMI, base CPI](https://data.imf.org) (indice mensuel des prix à la consommation) ; [Banque mondiale, WDI](https://data.worldbank.org) (contrôle) |
| Licence | Données publiques, libres d'usage en citant la source. Les fichiers ne sont pas copiés dans ce dépôt : `scripts/get_data.py` les télécharge et consigne leur empreinte SHA-256 dans `data/raw/MANIFEST.csv` |
| Période | Annuel : 1990 à 2024 pour juger les méthodes ; 2025 sert de départ aux prévisions 2026-2027 ; 2026 et après sont des projections du FMI, jamais utilisées dans un modèle. Mensuel : janvier 2008 à octobre 2026 pour le Bénin, sans lacune (226 mois) |
| Pays | Bénin, Burkina Faso, Côte d'Ivoire, Guinée-Bissau, Mali, Niger, Sénégal, Togo, plus le Nigeria |
| Ce qui n'est pas utilisé | Les chiffres trimestriels publiés pour le Bénin : [BCEAO](https://www.bceao.int/sites/default/files/2026-09/Bulletin%20Trimestriel%20des%20Statistiques%20-%20juin%202026.pdf) (tableaux 7.1 et 8.6) et [INStaD](https://instad.bj/publications/publications-trimestrielles). La croissance est donc prévue avec des données annuelles seulement |

## 4. La méthode, et pourquoi

- **Prévisions pseudo hors échantillon, fenêtre croissante.** Chaque année de 2005 à 2024 est prévue avec les données antérieures seulement. Limite : on utilise l'édition actuelle des données, pas celles de l'époque.
- **Méthodes simples.** Naïf, moyenne depuis 1990, moyenne des 5 dernières années, AR(1), ARIMA choisi par BIC, AR(1) avec les partenaires, combinaison. Avec 35 années, un modèle plus riche ne se justifie pas.
- **Test de Diebold-Mariano avec la correction de Harvey, Leybourne et Newbold**, adaptée aux petits échantillons.
- **Prix mensuels.** Prix gardés au dernier niveau connu, ou hausse sur un an conservée, de 0 à 11 mois connus, sur 12 années (2014-2025).
- **Désagrégation temporelle avec le paquet `tempdisagg`.** Testée là où on connaît la vérité (les prix du Bénin), puis sur la prévision, puis sur la croissance sans indicateur.
- **Fourchettes tirées des erreurs passées**, pas d'une formule.
- **Outils.** R pour les analyses, Python pour la mise en page des livrables et pour recalculer les chiffres clés comme contrôle.

## 5. Les contrôles de qualité qui changent les chiffres

- **Deux séries d'inflation qui diffèrent.** L'inflation annuelle tirée des prix mensuels et celle du FMI diffèrent de plus d'un demi-point pour {len(b.ecart_src)} années sur 17 (par exemple 2017 et 2019). L'évaluation annuelle utilise la série du FMI et l'évaluation mensuelle celle des prix, pour comparer les méthodes à la même cible.
- **Un classement qui dépend de la période.** Sur 2005-2024, la moyenne des 5 dernières années fait mieux que le naïf pour l'inflation ; sur 2014-2025 avec la série tirée des prix, c'est l'inverse. Aucune méthode ne gagne partout.
- **Un biais lié à 1994.** La dévaluation du franc CFA (inflation de 38,5 % en 1994) gonfle la moyenne depuis 1990 : cette méthode prévoit une inflation trop forte.
- **Des projections du FMI jamais utilisées dans un modèle.** Elles servent de repère après coup.

## 6. Résultats clés

| Résultat | Chiffre | Où |
|---|---|---|
| Erreur, croissance, moyenne des 5 dernières années | {fr(b.g_m5, 2)} point (naïf : {fr(b.g_naif, 2)}) | rapport 3.1, `tables/10b_erreurs_de_prevision_annuelles.csv` |
| Erreur, inflation, moyenne des 5 dernières années | {fr(b.i_m5, 2)} points (naïf : {fr(b.i_naif, 2)}) | rapport 3.1, `tables/10b_erreurs_de_prevision_annuelles.csv` |
| Erreur sur l'inflation de l'année avec 0, 6 et 8 mois connus | {fr(b.s0, 2)}, {fr(b.s6, 2)} puis {fr(b.s8, 2)} point | rapport 3.2, `tables/12c_erreurs_inflation_selon_les_mois_connus.csv` |
| Trimestres estimés contre vrais trimestres | corrélation {fr(b.cl.correlation_croissance, 2)} | rapport 3.3, `tables/14_retrouver_les_trimestres_caches.csv` |
| Prévision de l'inflation, trimestres estimés | {fr(b.rB.loc['Trimestres estimés (Chow-Lin)'].rmse, 2)} contre {fr(b.rB.loc['Annuel : naïf'].rmse, 2)} sans | rapport 3.3, `tables/15b_erreurs_trimestres_estimes_ou_vrais.csv` |
| Croissance 2026 | {fr(b.gm[2026].prevision)} % (80 % : {fr(b.gm[2026].bas80)} à {fr(b.gm[2026].haut80)} %) ; FMI {fr(b.fmi_g[2026])} % | rapport 3.4, `tables/17_synthese_previsions_et_projections_fmi.csv` |
| Inflation 2026 | {fr(b.im_m[2026].prevision)} % ; FMI {fr(b.fmi_i[2026])} % | rapport 3.4, `tables/13_inflation_2026_2027_depuis_prix_mensuels.csv` |
| Écart de PIB fin 2027 entre deux rythmes de croissance | {fr(b.cum_rythme - b.cum_retour)} points | rapport 3.5, `tables/18_scenarios_croissance.csv` |

## 7. Graphiques

Six figures dans [`figures/`](figures) : erreurs par méthode, prévu contre réalisé, effet des mois connus, trimestres estimés contre vrais, prévisions et projections du FMI, scénarios de croissance. Chaque titre dit le message ; bleu marine en base, rouge seulement pour un vrai problème, vert pour un vrai point fort.

## 8. Interprétation et recommandations

Voir le haut de cette page et le chapitre 4 du [rapport](livrables/Rapport_previsions_macro_Benin.pdf). Les scénarios disent ce qui arriverait sous une hypothèse, pas ce qui est le plus probable.

## 9. Limites

- Vingt prévisions annuelles et douze années avec prix mensuels : les écarts entre méthodes sont souvent à la limite de ce qu'on peut affirmer.
- Les valeurs sont celles de l'édition actuelle, pas celles de l'époque ; les anciennes éditions du FMI existent, mais leurs prévisions ne sont pas évaluées ici.
- La fourchette de croissance à 80 %, refaite année par année, a contenu la vraie valeur 11 à 13 fois sur 15, selon les années d'erreurs prises en compte.
- De vrais chiffres trimestriels d'activité existent (BCEAO, INStaD). Ils ne sont pas testés ici : c'est la limite principale.
- Le PIB est dans l'ancienne base. En juin 2026, l'INStaD a revu le PIB de 2023 en hausse de 25,2 %. Le niveau change ; les taux de croissance passés pourront être révisés.
- Le lien entre l'inflation des partenaires et celle du Bénin est une association, pas une cause démontrée.

## 10. Outils

R 4.4 ou plus : `tempdisagg`, `forecast`, `sandwich`, `lmtest`, `MASS`, `ggplot2`, `openxlsx` (liste complète dans `scripts/install_packages.R`). Python : `pandas`, `statsmodels` et `pymupdf` pour les contrôles ; Node.js (`pptxgenjs`) pour le PowerPoint ; PowerPoint et Microsoft Edge pour les PDF.

## 11. Relancer l'analyse

```
Rscript scripts/install_packages.R
cd scripts/support && npm install && cd ../..
pip install -r requirements.txt
python scripts/run_all.py
```

`run_all.py` télécharge les données, lance les sept scripts R, nettoie le classeur Excel, construit la note, le rapport et le support, écrit ce README, puis écrit `docs/journal_des_controles.md` (vérifications recalculées en Python).

## Carte du dépôt

```
data/raw/        données téléchargées, jamais modifiées, avec MANIFEST.csv (adresse, date, SHA-256)
data/clean/      séries et panel propres (écrits par 01_prepare.R)
scripts/         get_data.py, 01 à 07 en R, fix_xlsx.py, build_deliverables.py, build_readme.py, check_results.py, run_all.py
tables/          un CSV par résultat cité
figures/         six PNG
livrables/       note, rapport, support (PowerPoint et PDF), classeur Excel
docs/            journal des vérifications
```

Dans le classeur Excel, les feuilles « Données brutes » (valeurs telles que publiées) sont séparées des feuilles « Données nettoyées » ; la feuille « Scénarios » contient des formules : on change les cellules jaunes et tout se recalcule.

## Description GitHub proposée

Quelle méthode prévoit le mieux la croissance et l'inflation du Bénin ? Comparaison de méthodes simples, prix mensuels et désagrégation temporelle, en R, données FMI et Banque mondiale.

Topics : `data-analysis`, `r`, `statistics`, `time-series`, `forecasting`, `econometrics`, `case-study`, `benin`, `uemoa`.

## Licence

MIT pour le code. Les données restent soumises aux conditions de leurs sources (FMI, Banque mondiale).
"""
(ROOT / "README.md").write_text(txt, encoding="utf-8")
print("README écrit.")
