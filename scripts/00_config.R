# Réglages communs aux scripts R. Lancer depuis la racine du dépôt : Rscript scripts/01_prepare.R
lib <- Sys.getenv("R_LIB_OSAW", unset = "")
if (nzchar(lib)) .libPaths(c(lib, .libPaths()))
suppressPackageStartupMessages({
  library(jsonlite); library(dplyr); library(tidyr)
})
RAW   <- "data/raw"
CLEAN <- "data/clean"
TAB   <- "tables"
FIG   <- "figures"
for (d in c(CLEAN, TAB, FIG)) dir.create(d, showWarnings = FALSE, recursive = TRUE)

PAYS_UEMOA <- c("BEN", "BFA", "CIV", "GNB", "MLI", "NER", "SEN", "TGO")
NOMS <- c(BEN = "Bénin", BFA = "Burkina Faso", CIV = "Côte d'Ivoire", GNB = "Guinée-Bissau",
          MLI = "Mali", NER = "Niger", SEN = "Sénégal", TGO = "Togo", NGA = "Nigeria")

# Couleurs validées : bleu marine comme base, rouge seulement pour un vrai problème, vert pour un vrai point fort
BLEU <- "#1F4E79"; ROUGE <- "#C0392B"; VERT <- "#2E7D4F"; GRIS <- "#9AA5B1"; CLAIR <- "#AFC4DA"
