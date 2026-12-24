# Étude 2, partie A : prévoir la croissance et l'inflation du Bénin avec des données annuelles.
# Évaluation « pseudo hors échantillon » : pour chaque année t de 2005 à 2024, on prévoit t avec les seules années jusqu'à t-1
# (fenêtre qui s'allonge). Les modèles sont volontairement simples : avec 35 observations, un modèle compliqué ne se justifie pas.
source("scripts/00_config.R")
suppressPackageStartupMessages({ library(forecast); library(sandwich); library(lmtest) })
set.seed(2026)

p <- read.csv(file.path(CLEAN, "panel_annuel.csv"))
DEB <- 1990; FIN <- 2024; PREM <- 2005            # première année prévue
ben <- p |> filter(pays == "BEN", annee >= DEB, annee <= FIN) |> arrange(annee)
part <- p |> filter(pays %in% setdiff(PAYS_UEMOA, "BEN"), annee >= DEB, annee <= FIN) |>
  group_by(annee) |> summarise(part_infl = mean(inflation_weo, na.rm = TRUE), part_crois = mean(croissance_weo, na.rm = TRUE))
ben <- left_join(ben, part, by = "annee")

# ---------- Les méthodes ----------
prevoir <- function(y, x, methode) {
  # y : valeurs connues jusqu'en t-1 ; x : variable explicative de l'année précédente (même longueur que y) ou NULL
  n <- length(y)
  switch(methode,
    "Naïf (dernière année)"   = y[n],
    "Moyenne depuis 1990"      = mean(y),
    "Moyenne des 5 dernières"  = mean(tail(y, 5)),
    "AR(1)"                    = as.numeric(forecast(Arima(y, order = c(1, 0, 0)), h = 1)$mean),
    "ARIMA choisi (BIC)"       = as.numeric(forecast(auto.arima(y, ic = "bic", max.p = 2, max.q = 1, max.d = 1, stepwise = FALSE, approximation = FALSE), h = 1)$mean),
    "AR(1) + partenaires"      = { d <- data.frame(y = y[-1], yl = y[-n], x = x[-n]); m <- lm(y ~ yl + x, data = d)
                                   as.numeric(predict(m, data.frame(yl = y[n], x = x[n]))) })
}
METH <- c("Naïf (dernière année)", "Moyenne depuis 1990", "Moyenne des 5 dernières", "AR(1)", "ARIMA choisi (BIC)", "AR(1) + partenaires")
COMBI <- c("Moyenne des 5 dernières", "AR(1)", "ARIMA choisi (BIC)")

evalue <- function(var, xvar) {
  an <- ben$annee; y <- ben[[var]]; x <- ben[[xvar]]
  res <- lapply(PREM:FIN, function(t) {
    k <- which(an < t)
    pr <- sapply(METH, function(m) prevoir(y[k], x[k], m))
    pr["Combinaison"] <- mean(pr[COMBI])
    data.frame(annee = t, methode = names(pr), prevision = as.numeric(pr), realise = y[an == t])
  })
  r <- bind_rows(res) |> mutate(erreur = prevision - realise, variable = var)
  r
}
rc <- evalue("croissance_weo", "part_crois")
ri <- evalue("inflation_weo", "part_infl")
tout <- bind_rows(rc, ri) |> mutate(variable = ifelse(variable == "croissance_weo", "Croissance", "Inflation"))
write.csv(tout, file.path(TAB, "10_previsions_pseudo_hors_echantillon.csv"), row.names = FALSE, fileEncoding = "UTF-8")

# ---------- Mesures d'erreur et test de Diebold-Mariano (correction de Harvey, Leybourne et Newbold, horizon 1) ----------
dm <- function(e1, e2) {                         # H0 : même précision ; e1 contre e2 ; erreur quadratique
  d <- e1^2 - e2^2; n <- length(d)
  stat <- mean(d) / sqrt(var(d) / n)
  stat <- stat * sqrt((n + 1 - 2 + 0) / n)       # correction HLN pour h = 1 : sqrt((n+1-2h+h(h-1)/n)/n)
  2 * pt(-abs(stat), df = n - 1)
}
mesures <- tout |> group_by(variable, methode) |>
  summarise(rmse = sqrt(mean(erreur^2)), mae = mean(abs(erreur)), biais = mean(erreur), n = n(), .groups = "drop")
naif <- mesures |> filter(methode == "Naïf (dernière année)") |> dplyr::select(variable, rmse_naif = rmse)
moy <- mesures |> filter(methode == "Moyenne depuis 1990") |> dplyr::select(variable, rmse_moy = rmse)
mesures <- mesures |> left_join(naif, by = "variable") |> left_join(moy, by = "variable") |>
  mutate(theil_u_naif = rmse / rmse_naif, ratio_moyenne = rmse / rmse_moy) |> dplyr::select(-rmse_naif, -rmse_moy)
pv <- tout |> group_by(variable, methode) |> group_modify(~ {
  e <- .x$erreur; en <- tout$erreur[tout$variable == .y$variable & tout$methode == "Naïf (dernière année)"]
  em <- tout$erreur[tout$variable == .y$variable & tout$methode == "Moyenne depuis 1990"]
  tibble(p_dm_contre_naif = if (.y$methode == "Naïf (dernière année)") NA else dm(e, en),
         p_dm_contre_moyenne = if (.y$methode == "Moyenne depuis 1990") NA else dm(e, em)) }) |> ungroup()
mesures <- mesures |> left_join(pv, by = c("variable", "methode")) |>
  mutate(across(c(rmse, mae, biais, theil_u_naif, ratio_moyenne), ~ round(.x, 2)), across(starts_with("p_dm"), ~ round(.x, 3))) |>
  arrange(variable, rmse)
write.csv(mesures, file.path(TAB, "10b_erreurs_de_prevision_annuelles.csv"), row.names = FALSE, fileEncoding = "UTF-8")
print(mesures, n = 30)

# ---------- Les erreurs année par année (à la manière du tableau « prévisions et réalisations » des banques centrales) ----------
ec <- tout |> filter(methode %in% c("Naïf (dernière année)", "Moyenne des 5 dernières", "Moyenne depuis 1990", "AR(1)", "Combinaison")) |>
  mutate(erreur = round(erreur, 2)) |> dplyr::select(variable, annee, realise, methode, erreur) |>
  pivot_wider(names_from = methode, values_from = erreur)
write.csv(ec, file.path(TAB, "10c_ecarts_previsions_realisations.csv"), row.names = FALSE, fileEncoding = "UTF-8")

# ---------- Ce que valent les 20 prévisions : l'erreur dépend-elle de l'année ? (périodes de chocs) ----------
chocs <- tout |> filter(methode == "Combinaison") |> mutate(periode = case_when(annee %in% c(2020, 2021, 2022) ~ "Covid et choc des prix (2020-2022)", TRUE ~ "Autres années")) |>
  group_by(variable, periode) |> summarise(rmse = round(sqrt(mean(erreur^2)), 2), n = n(), .groups = "drop")
write.csv(chocs, file.path(TAB, "10d_erreurs_selon_les_periodes.csv"), row.names = FALSE, fileEncoding = "UTF-8")
print(chocs)

# ---------- Le choix de 5 années et la source comptent-ils ? Moyenne des k dernières années, FMI et Banque mondiale ----------
fenetre <- function(var, nom, source, k) {
  v <- setNames(ben[[var]], ben$annee); t <- PREM:FIN
  e <- sapply(t, function(a) mean(v[as.character((a - k):(a - 1))]) - v[as.character(a)]); en <- v[as.character(t - 1)] - v[as.character(t)]
  data.frame(variable = nom, source = source, annees_dans_la_moyenne = k, rmse = round(sqrt(mean(e^2)), 2), rmse_naif = round(sqrt(mean(en^2)), 2),
             p_dm_contre_naif = round(dm(e, en), 2), biais_depuis_2017 = round(mean(e[t >= 2017]), 2))
}
sensib <- bind_rows(lapply(3:8, function(k) bind_rows(fenetre("croissance_weo", "Croissance", "FMI", k), fenetre("croissance", "Croissance", "Banque mondiale", k),
                                                      fenetre("inflation_weo", "Inflation", "FMI", k), fenetre("inflation", "Inflation", "Banque mondiale", k)))) |>
  arrange(variable, source, annees_dans_la_moyenne)
write.csv(sensib, file.path(TAB, "10e_sensibilite_fenetre_et_source.csv"), row.names = FALSE, fileEncoding = "UTF-8")
print(sensib)

# ---------- Prévisions pour 2026 et 2027 avec les données annuelles jusqu'en 2025 ----------
# Modèle retenu : moyenne des 5 dernières années (la plus faible erreur pour les deux variables). Fourchettes = erreurs observées hors échantillon.
proj <- function(var, nom) {
  d25 <- p |> filter(pays == "BEN", annee >= DEB, annee <= 2025) |> arrange(annee)
  y <- d25[[var]]                                  # 2025 inclus : valeur publiée aussi par la Banque mondiale
  f <- list("Moyenne des 5 dernières" = rep(mean(tail(y, 5)), 2), "Moyenne depuis 1990" = rep(mean(y), 2),
            "AR(1)" = as.numeric(forecast(Arima(y, order = c(1, 0, 0)), h = 2)$mean),
            "ARIMA choisi (BIC)" = as.numeric(forecast(auto.arima(y, ic = "bic", max.p = 2, max.q = 1, max.d = 1, stepwise = FALSE, approximation = FALSE), h = 2)$mean))
  f[["Combinaison"]] <- (f[["Moyenne des 5 dernières"]] + f[["AR(1)"]] + f[["ARIMA choisi (BIC)"]]) / 3
  # erreurs passées à 1 an (pour 2026) et à 2 ans (pour 2027), cibles 2005-2024
  v <- setNames(y, d25$annee)
  q <- sapply(1:2, function(h) quantile(sapply(PREM:FIN, function(t) mean(v[as.character((t - h - 4):(t - h))]) - v[as.character(t)]), c(0.1, 0.25, 0.75, 0.9), names = FALSE))
  b <- bind_rows(lapply(names(f), function(m) data.frame(variable = nom, methode = m, annee = 2026:2027, prevision = f[[m]])))
  k <- b$annee - 2025
  b |> mutate(bas80 = ifelse(methode == "Moyenne des 5 dernières", prevision - q[4, k], NA), bas50 = ifelse(methode == "Moyenne des 5 dernières", prevision - q[3, k], NA),
              haut50 = ifelse(methode == "Moyenne des 5 dernières", prevision - q[2, k], NA), haut80 = ifelse(methode == "Moyenne des 5 dernières", prevision - q[1, k], NA))
}
pj <- bind_rows(proj("croissance_weo", "Croissance"), proj("inflation_weo", "Inflation")) |> mutate(across(where(is.numeric) & !annee, ~ round(.x, 2)))
write.csv(pj, file.path(TAB, "11_previsions_annuelles_2026_2027.csv"), row.names = FALSE, fileEncoding = "UTF-8")
print(pj |> filter(methode == "Moyenne des 5 dernières"))
cat("\nFait.\n")
