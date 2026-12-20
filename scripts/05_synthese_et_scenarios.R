# Étude 2, partie D : synthèse des prévisions 2025-2027, comparaison avec les projections du FMI et scénarios.
# Les projections du FMI sont un point de repère : elles ne sont jamais utilisées pour estimer un modèle.
source("scripts/00_config.R")
suppressPackageStartupMessages({ library(sandwich); library(lmtest) })

p <- read.csv(file.path(CLEAN, "panel_annuel.csv"))
fmi <- p |> filter(pays == "BEN", annee >= 2025, annee <= 2027) |> transmute(annee, Croissance = croissance_weo, Inflation = inflation_weo)
pa <- read.csv(file.path(TAB, "11_previsions_annuelles_2025_2027.csv")) |> filter(methode == "Moyenne des 5 dernières") |>
  transmute(variable, annee, source = "Moyenne des 5 dernières années (données annuelles)", prevision, bas80, haut80, bas50, haut50)
mens <- read.csv(file.path(TAB, "13_inflation_2026_2027_depuis_prix_mensuels.csv")) |>
  transmute(variable = "Inflation", annee, source = "Prix mensuels, modèle SARIMA", prevision = mediane, bas80 = p10, haut80 = p90, bas50 = p25, haut50 = p75)
infl25 <- read.csv(file.path(TAB, "13b_situation_octobre_2026.csv"))$valeur[1]
obs25 <- data.frame(variable = "Inflation", annee = 2025, source = "Observé (prix mensuels)", prevision = infl25, bas80 = NA, haut80 = NA, bas50 = NA, haut50 = NA)
syn <- bind_rows(pa, mens, obs25) |> arrange(variable, annee, source)
syn$fmi <- ifelse(syn$variable == "Croissance", fmi$Croissance[match(syn$annee, fmi$annee)], fmi$Inflation[match(syn$annee, fmi$annee)])
syn$dans_fourchette_80 <- ifelse(is.na(syn$bas80), NA, syn$fmi >= syn$bas80 & syn$fmi <= syn$haut80)
write.csv(syn, file.path(TAB, "17_synthese_previsions_et_projections_fmi.csv"), row.names = FALSE, fileEncoding = "UTF-8")
print(syn)

# ---------- Scénarios ----------
# Croissance : deux régimes tirés de l'étude 1 (1990-2016 et 2017-2024) ; trajectoire du FMI en repère.
g <- p |> filter(pays == "BEN", annee >= 1990, annee <= 2024)
m_av <- mean(g$croissance_weo[g$annee <= 2016]); m_ap <- mean(g$croissance_weo[g$annee >= 2017])
sc_g <- data.frame(scenario = c("Le rythme depuis 2017 se poursuit", "Retour au rythme de 1990-2016", "Projection du FMI (repère)"),
  `2026` = c(m_ap, m_av, fmi$Croissance[2]), `2027` = c(m_ap, m_av, fmi$Croissance[3]), check.names = FALSE)
sc_g$`cumul 2026-2027` <- round(((1 + sc_g$`2026` / 100) * (1 + sc_g$`2027` / 100) - 1) * 100, 1)
sc_g[, 2:3] <- round(sc_g[, 2:3], 2)
write.csv(sc_g, file.path(TAB, "18_scenarios_croissance.csv"), row.names = FALSE, fileEncoding = "UTF-8")
print(sc_g)

# Inflation : lien estimé entre l'inflation du Bénin et celle de ses partenaires (1998-2024), appliqué à un choc de +1, +2 et +3 points.
w <- p |> filter(pays %in% PAYS_UEMOA, annee >= 1998, annee <= 2024) |> dplyr::select(pays, annee, inflation_weo) |> pivot_wider(names_from = pays, values_from = inflation_weo)
d <- data.frame(annee = w$annee, y = w$BEN, x = rowMeans(w[, setdiff(PAYS_UEMOA, "BEN")]))
fit <- lm(y ~ x, data = d)
V <- NeweyWest(fit, lag = 2, prewhite = FALSE)
b <- coef(fit)["x"]; se <- sqrt(V["x", "x"])
base27 <- read.csv(file.path(TAB, "13_inflation_2026_2027_depuis_prix_mensuels.csv")) |> filter(annee == 2027) |> pull(mediane)
choc <- c(1, 2, 3)
sc_i <- data.frame(choc_partenaires_points = choc, effet_sur_le_benin = round(b * choc, 2), bas95 = round((b - 1.96 * se) * choc, 2), haut95 = round((b + 1.96 * se) * choc, 2))
sc_i$inflation_2027_si_choc <- round(base27 + sc_i$effet_sur_le_benin, 2)
sc_i$coefficient <- round(b, 3); sc_i$erreur_type_newey_west <- round(se, 3); sc_i$base_2027 <- base27
write.csv(sc_i, file.path(TAB, "19_scenario_inflation_choc_partenaires.csv"), row.names = FALSE, fileEncoding = "UTF-8")
print(sc_i)
cat("\nFait.\n")
