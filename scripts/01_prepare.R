# Lit les fichiers bruts (jamais modifiés) et construit le tableau de travail data/clean/panel_annuel.csv.
# Série principale : FMI (WEO), une seule source et une seule édition pour les huit pays, ce qui évite
# de mélanger des méthodes. La Banque mondiale (WDI) sert de contrôle croisé (tableau 00b) et de source
# pour la population, les exportations et les transferts.
source("scripts/00_config.R")

lire_wdi <- function(code, nom) {
  f <- file.path(RAW, paste0("wdi_", code, ".json"))
  if (!file.exists(f)) return(tibble(pays = character(), annee = integer(), valeur = numeric(), variable = character(), source = character()))
  j <- fromJSON(f, simplifyDataFrame = TRUE)
  d <- j[[2]]
  tibble(pays = d$countryiso3code, annee = as.integer(d$date), valeur = as.numeric(d$value)) |>
    filter(!is.na(valeur)) |> mutate(variable = nom, source = "WDI")
}
lire_weo <- function(code, nom) {
  j <- fromJSON(file.path(RAW, paste0("weo_", code, ".json")), simplifyVector = FALSE)$values[[code]]
  bind_rows(lapply(intersect(names(j), c(PAYS_UEMOA, "NGA")), function(p) {
    tibble(pays = p, annee = as.integer(names(j[[p]])), valeur = as.numeric(unlist(j[[p]])))
  })) |> mutate(variable = nom, source = "WEO")
}

wdi <- bind_rows(
  lire_wdi("NY.GDP.MKTP.KD.ZG", "croissance"),
  lire_wdi("FP.CPI.TOTL.ZG", "inflation"),
  lire_wdi("NY.GDP.MKTP.KD", "pib_reel_usd_2015"),
  lire_wdi("NY.GDP.PCAP.KD", "pib_hab_usd_2015"),
  lire_wdi("SP.POP.TOTL", "population"),
  lire_wdi("NE.EXP.GNFS.ZS", "exportations_pct_pib"),
  lire_wdi("BX.TRF.PWKR.DT.GD.ZS", "transferts_pct_pib")
)
weo <- bind_rows(
  lire_weo("NGDP_RPCH", "croissance_weo"),
  lire_weo("PCPIPCH", "inflation_weo"),
  lire_weo("GGXCNL_NGDP", "solde_budgetaire_pct_pib"),
  lire_weo("GGXWDG_NGDP", "dette_pct_pib"),
  lire_weo("BCA_NGDPD", "compte_courant_pct_pib"),
  lire_weo("NGDPD", "pib_nominal_milliards_usd")
)
long <- bind_rows(wdi, weo)
write.csv(long, file.path(CLEAN, "series_longues.csv"), row.names = FALSE, fileEncoding = "UTF-8")

panel <- long |> select(-source) |>
  pivot_wider(names_from = variable, values_from = valeur) |>
  arrange(pays, annee)
write.csv(panel, file.path(CLEAN, "panel_annuel.csv"), row.names = FALSE, fileEncoding = "UTF-8")

# Contrôle de couverture : première et dernière année, nombre d'années, par pays et variable
couv <- long |> group_by(variable, pays) |>
  summarise(debut = min(annee), fin = max(annee), n = n(), .groups = "drop")
write.csv(couv, file.path(TAB, "00_couverture_donnees.csv"), row.names = FALSE, fileEncoding = "UTF-8")
print(couv |> filter(pays == "BEN"), n = 30)

# ---------- Prix à la consommation mensuels (FMI, base CPI) : indice, un fichier par pays ----------
lire_cpi <- function(iso) {
  d <- fromJSON(file.path(RAW, paste0("cpi_mensuel_", iso, ".json")), simplifyVector = FALSE)
  per <- vapply(d$structure$dimensions$observation[[1]]$values, function(v) v$id, "")
  obs <- d$dataSets[[1]]$series[[1]]$observations
  tibble(pays = iso, periode = per[as.integer(names(obs)) + 1],
         indice = vapply(obs, function(o) if (is.null(o[[1]])) NA_real_ else as.numeric(o[[1]]), 0)) |>
    filter(!is.na(indice)) |>
    mutate(annee = as.integer(substr(periode, 1, 4)), mois = as.integer(substr(periode, 7, 8)),
           trimestre = (mois - 1) %/% 3 + 1)
}
cpi <- bind_rows(lapply(c(PAYS_UEMOA, "NGA"), lire_cpi)) |> arrange(pays, annee, mois)
write.csv(cpi, file.path(CLEAN, "cpi_mensuel.csv"), row.names = FALSE, fileEncoding = "UTF-8")
cat("\nCouverture des prix mensuels :\n")
print(cpi |> group_by(pays) |> summarise(debut = min(periode), fin = max(periode), n = n()))
