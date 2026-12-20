# Journal des vérifications

Produit par `scripts/check_results.py`. Les chiffres clés sont recalculés en Python (pandas, statsmodels) à partir des données propres, indépendamment des scripts R. 35 vérifications sur 35 réussies.

| Vérification | Attendu | Obtenu | Résultat |
|---|---|---|---|
| Fichiers bruts : empreinte SHA-256 conforme au manifeste | 23 sur 23 | 23 sur 23 | OK |
| Prix mensuels du Bénin : 2008-01 à 2026-10 sans lacune | 226 | 226 | OK |
| Croissance : erreur de la moyenne des 5 dernières années, recalculée | 1.89 | 1.89 | OK |
| Croissance : erreur de la prévision naïve, recalculée | 2.11 | 2.11 | OK |
| Croissance : la meilleure méthode est la moyenne des 5 dernières | Moyenne des 5 dernières | Moyenne des 5 dernières | OK |
| Inflation : erreur de la moyenne des 5 dernières années, recalculée | 2.31 | 2.31 | OK |
| Inflation : erreur de la prévision naïve, recalculée | 3.16 | 3.16 | OK |
| Inflation : la meilleure méthode est la moyenne des 5 dernières | Moyenne des 5 dernières | Moyenne des 5 dernières | OK |
| Croissance, Annuel : moyenne des 5 dernières : même erreur dans les deux scripts R | 1.89 | 1.89 | OK |
| Croissance, Annuel : naïf : même erreur dans les deux scripts R | 2.11 | 2.11 | OK |
| Prévision de croissance 2026 = moyenne 2020-2024 (observé seulement) | 6.24 | 6.24 | OK |
| Inflation annuelle tirée des prix mensuels, 2009-2025 (écart maximal, points) | < 0,01 | 0.0047 | OK |
| Glissement annuel conservé, 0 mois connus : erreur recalculée (12 années) | 2.01 | 2.01 | OK |
| Glissement annuel conservé, 6 mois connus : erreur recalculée (12 années) | 0.88 | 0.88 | OK |
| Glissement annuel conservé, 9 mois connus : erreur recalculée (12 années) | 0.45 | 0.45 | OK |
| Prévision annuelle naïve (inflation tirée des prix mensuels) : erreur recalculée | 1.14 | 1.14 | OK |
| Plus on connaît de mois, moins l'erreur du modèle mensuel est grande | 0 mois > 3 > 6 > 9 | 1.53 > 1.33 > 0.78 > 0.43 | OK |
| Chow-Lin : la moyenne annuelle des trimestres estimés égale la moyenne des vrais (écart maximal, points d'indice) | < 0,001 | 0.00000 | OK |
| Chow-Lin : corrélation des variations trimestrielles recalculée | 0.44 | 0.44 | OK |
| Scénario d'inflation : coefficient des partenaires recalculé | 0.578 | 0.578 | OK |
| Scénario d'inflation : erreur type de Newey-West recalculée | 0.219 | 0.219 | OK |
| Scénario de croissance : moyenne depuis 2017 | 6.31 | 6.31 | OK |
| Scénario de croissance : moyenne 1990-2016 | 4.42 | 4.42 | OK |
| Excel : feuilles « Données brutes » et « Données nettoyées » séparées | au moins 2 de chaque | 2 brutes, 2 nettoyées | OK |
| Excel : lignes des données brutes annuelles = série longue source | 6198 | 6198 | OK |
| Excel : lignes des données brutes mensuelles = fichier source | 2332 | 2332 | OK |
| Excel : formules vivantes dans « Scénarios » | au moins 15 | 18 | OK |
| Note : une seule page | 1 | 1 | OK |
| Rapport : présent, plus de 10 pages | > 10 | 14 | OK |
| Figures : six fichiers | 6 | 6 | OK |
| Aucun tiret long dans le code, les tableaux et les textes | 0 fichier | 0 fichier(s) [] | OK |
| Aucun adresse e-mail dans le code, les tableaux et les textes | 0 fichier | 0 fichier(s) [] | OK |
| Aucun téléphone dans le code, les tableaux et les textes | 0 fichier | 0 fichier(s) [] | OK |
| PDF : aucun tiret long ni adresse e-mail | 0 | 0 | OK |
| PDF : aucun tiret long ni adresse e-mail | 0 | 0 | OK |
