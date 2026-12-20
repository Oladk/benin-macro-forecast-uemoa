# Étude 2, partie E : classeur Excel. « Données brutes » (telles que publiées) et « Données nettoyées » sont séparées.
# Les feuilles « Scénarios » contiennent des formules : on peut changer les hypothèses (cellules jaunes) et tout se recalcule.
source("scripts/00_config.R")
suppressPackageStartupMessages(library(openxlsx))
wb <- createWorkbook()
bleu <- createStyle(fontName = "Arial", fontSize = 10, fontColour = "#FFFFFF", fgFill = BLEU, textDecoration = "bold", halign = "center", wrapText = TRUE)
corps <- createStyle(fontName = "Arial", fontSize = 10)
saisie <- createStyle(fontName = "Arial", fontSize = 10, fgFill = "#FFF2CC", fontColour = "#0000FF")
ajoute <- function(nom, df, largeur = NULL) {
  addWorksheet(wb, nom, gridLines = FALSE); writeData(wb, nom, df, headerStyle = bleu)
  addStyle(wb, nom, corps, rows = 2:(nrow(df) + 1), cols = seq_len(ncol(df)), gridExpand = TRUE)
  setColWidths(wb, nom, cols = seq_len(ncol(df)), widths = if (is.null(largeur)) "auto" else largeur); freezePane(wb, nom, firstRow = TRUE)
}
lisez <- data.frame(Rubrique = c("Objet", "Sources", "Données brutes", "Données nettoyées", "Scénarios", "Années", "Limites"),
  Contenu = c("Prévoir la croissance et l'inflation du Bénin : erreurs de prévision, prix mensuels, trimestres estimés, scénarios (étude de cas).",
              "FMI, Perspectives de l'économie mondiale (annuel) ; Banque mondiale, WDI (annuel, contrôle) ; FMI, base CPI (prix à la consommation mensuels). Voir data/raw/MANIFEST.csv.",
              "Feuilles « Données brutes » : valeurs telles que publiées, jamais modifiées (annuelles et mensuelles).",
              "Feuilles « Données nettoyées » : annuel du Bénin et partenaires, et prix mensuels du Bénin avec glissement annuel et moyennes annuelles.",
              "Feuille « Scénarios » : cellules jaunes à modifier (croissance 2026 et 2027, choc d'inflation chez les partenaires) ; le reste est calculé par formules.",
              "Annuel observé jusqu'en 2024 ; 2025 est une estimation du FMI ; 2026 et après sont des projections du FMI, citées en repère et jamais utilisées pour estimer un modèle. Les prix mensuels vont jusqu'en octobre 2026.",
              "Vingt prévisions à un an seulement pour l'évaluation annuelle, douze années pour l'évaluation mensuelle. Voir le rapport."))
ajoute("Lisez-moi", lisez, c(22, 130))
long <- read.csv(file.path(CLEAN, "series_longues.csv")) |> arrange(variable, pays, annee) |> transmute(variable, pays, annee, valeur, source)
ajoute("Données brutes annuelles", long, c(34, 8, 8, 12, 8))
cpi <- read.csv(file.path(CLEAN, "cpi_mensuel.csv"))
ajoute("Données brutes mensuelles", cpi |> transmute(pays, periode, indice), c(8, 12, 12))
p <- read.csv(file.path(CLEAN, "panel_annuel.csv")) |> filter(annee >= 1990, pays %in% c(PAYS_UEMOA, "NGA"))
ajoute("Données nettoyées annuelles", p |> transmute(pays, annee, croissance = croissance_weo, inflation = inflation_weo, solde_budgetaire_pct_pib, dette_pct_pib,
         statut = ifelse(annee <= 2024, "observé", ifelse(annee == 2025, "estimation", "projection FMI"))))
yoy <- read.csv(file.path(TAB, "12d_glissement_annuel_mensuel.csv")) |> inner_join(cpi |> filter(pays == "BEN") |> dplyr::select(periode, indice), by = "periode")
ajoute("Prix mensuels Bénin nettoyés", yoy |> transmute(periode, annee, mois, indice, glissement_annuel_pct = glissement_annuel), c(12, 8, 8, 12, 22))
ajoute("Erreurs annuelles", read.csv(file.path(TAB, "10b_erreurs_de_prevision_annuelles.csv")))
ajoute("Prévu et réalisé annuels", read.csv(file.path(TAB, "10c_ecarts_previsions_realisations.csv")))
ajoute("Erreurs avec prix mensuels", read.csv(file.path(TAB, "12c_erreurs_inflation_selon_les_mois_connus.csv")))
ajoute("Trimestres retrouvés", read.csv(file.path(TAB, "14_retrouver_les_trimestres_caches.csv")))
ajoute("Trimestres et prévision", read.csv(file.path(TAB, "15b_erreurs_trimestres_estimes_ou_vrais.csv")))
ajoute("Prévisions 2025-2027", read.csv(file.path(TAB, "17_synthese_previsions_et_projections_fmi.csv")))

# Feuille Scénarios avec formules
addWorksheet(wb, "Scénarios", gridLines = FALSE)
sc <- read.csv(file.path(TAB, "18_scenarios_croissance.csv"), check.names = FALSE)
si <- read.csv(file.path(TAB, "19_scenario_inflation_choc_partenaires.csv"))
writeData(wb, "Scénarios", data.frame(Scénario = sc$scenario, `Croissance 2026 (%)` = sc$`2026`, `Croissance 2027 (%)` = sc$`2027`, `PIB fin 2027 (fin 2025 = 100)` = NA, `Cumul 2026-2027 (%)` = NA, check.names = FALSE), startRow = 2, headerStyle = bleu)
writeData(wb, "Scénarios", "Croissance : modifier les cellules jaunes", startCol = 1, startRow = 1)
for (i in 1:3) { r <- i + 2
  writeFormula(wb, "Scénarios", paste0("100*(1+B", r, "/100)*(1+C", r, "/100)"), startRow = r, startCol = 4)
  writeFormula(wb, "Scénarios", paste0("D", r, "-100"), startRow = r, startCol = 5) }
addStyle(wb, "Scénarios", saisie, rows = 3:5, cols = 2:3, gridExpand = TRUE)
writeData(wb, "Scénarios", "Inflation : choc chez les partenaires de l'UEMOA (points)", startCol = 1, startRow = 8)
writeData(wb, "Scénarios", data.frame(Paramètre = c("Coefficient estimé (1998-2024)", "Erreur type (Newey-West)", "Inflation 2027 de base (%)"), Valeur = c(si$coefficient[1], si$erreur_type_newey_west[1], si$base_2027[1])), startRow = 9, headerStyle = bleu)
addStyle(wb, "Scénarios", saisie, rows = 10:12, cols = 2, gridExpand = TRUE)
writeData(wb, "Scénarios", data.frame(`Choc des partenaires (points)` = c(1, 2, 3), `Effet sur le Bénin (points)` = NA, `Bas à 95 %` = NA, `Haut à 95 %` = NA, `Inflation 2027 avec choc (%)` = NA, check.names = FALSE), startRow = 14, headerStyle = bleu)
addStyle(wb, "Scénarios", saisie, rows = 15:17, cols = 1, gridExpand = TRUE)
for (i in 1:3) { r <- 14 + i
  writeFormula(wb, "Scénarios", paste0("$B$10*A", r), startRow = r, startCol = 2)
  writeFormula(wb, "Scénarios", paste0("($B$10-1.96*$B$11)*A", r), startRow = r, startCol = 3)
  writeFormula(wb, "Scénarios", paste0("($B$10+1.96*$B$11)*A", r), startRow = r, startCol = 4)
  writeFormula(wb, "Scénarios", paste0("$B$12+B", r), startRow = r, startCol = 5) }
writeData(wb, "Scénarios", "Lecture : lien observé entre l'inflation du Bénin et celle de ses partenaires, pas une cause démontrée. Scénario illustratif.", startCol = 1, startRow = 19)
setColWidths(wb, "Scénarios", cols = 1:5, widths = c(42, 22, 22, 28, 26))
dir.create("livrables", showWarnings = FALSE)
saveWorkbook(wb, "livrables/Benin_previsions_macro.xlsx", overwrite = TRUE)
cat("Classeur écrit.\n")
