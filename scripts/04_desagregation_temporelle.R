# Étude 2, partie C : la désagrégation temporelle (passer de données annuelles à des trimestres) aide-t-elle à prévoir ?
# Trois essais :
#  A. Peut-on retrouver les vrais trimestres cachés ? Test possible pour les prix du Bénin, car on connaît les vrais trimestres.
#  B. Prévoir l'inflation annuelle avec (1) l'annuel seul, (2) des trimestres estimés, (3) les vrais trimestres.
#  C. Même idée pour la croissance, sans indicateur trimestriel. Des chiffres trimestriels du Bénin existent (BCEAO, INStaD) ; ils ne sont pas utilisés ici.
source("scripts/00_config.R")
suppressPackageStartupMessages({ library(tempdisagg); library(forecast) })
set.seed(2026)

cpi <- read.csv(file.path(CLEAN, "cpi_mensuel.csv"))
trim <- cpi |> group_by(pays, annee, trimestre) |> summarise(n = n(), indice = mean(indice), .groups = "drop") |> filter(n == 3)
tser <- function(iso, debut = 2008, fin = c(2026, 3)) {
  d <- trim |> filter(pays == iso, annee >= debut) |> arrange(annee, trimestre)
  window(ts(d$indice, start = c(d$annee[1], d$trimestre[1]), frequency = 4), start = c(debut, 1), end = fin)
}
ben_q <- tser("BEN")                                                   # vrais trimestres du Bénin, 2008T1 - 2026T3
rebase <- function(s) s / mean(window(s, start = c(2008, 1), end = c(2008, 4))) * 100
ind_part <- rebase(tser("CIV")) / 3 + rebase(tser("SEN")) / 3 + rebase(tser("TGO")) / 3   # partenaires disponibles depuis 2008
ind_nga  <- rebase(tser("NGA", fin = c(2026, 2)))                                          # Nigeria : jusqu'en 2026T2
ben_a <- aggregate(window(ben_q, end = c(2025, 4)), nfrequency = 1, FUN = mean)          # moyenne annuelle de l'indice, 2008-2025

# ---------- Essai A : retrouver les trimestres cachés ----------
ajuste <- function(methode, ind) {
  if (is.null(ind)) td(ben_a ~ 1, to = "quarterly", conversion = "average", method = "denton-cholette")
  else td(ben_a ~ 0 + ind, conversion = "average", to = "quarterly", method = methode)
}
cas <- list("Interpolation sans indicateur (Denton-Cholette)" = list("denton-cholette", NULL),
            "Chow-Lin, indicateur partenaires" = list("chow-lin-maxlog", ind_part),
            "Fernández, indicateur partenaires" = list("fernandez", ind_part),
            "Litterman, indicateur partenaires" = list("litterman-maxlog", ind_part),
            "Chow-Lin, indicateur Nigeria" = list("chow-lin-maxlog", window(ind_nga, end = c(2026, 2))))
mesure <- function(est, vrai) {
  e <- est - vrai; g <- function(s) diff(log(s)) * 100
  c(rmse_niveau = sqrt(mean(e^2)), correlation_croissance = cor(g(est), g(vrai)), rmse_croissance = sqrt(mean((g(est) - g(vrai))^2)))
}
out <- list(); estimes <- list()
for (nom in names(cas)) {
  m <- tryCatch(ajuste(cas[[nom]][[1]], cas[[nom]][[2]]), error = function(e) NULL)
  if (is.null(m)) next
  est <- predict(m); estimes[[nom]] <- est
  dedans <- window(est, start = c(2008, 1), end = c(2025, 4)); vdedans <- window(ben_q, start = c(2008, 1), end = c(2025, 4))
  r <- mesure(dedans, vdedans)
  fin_ext <- min(end(est)[1] * 4 + end(est)[2], end(ben_q)[1] * 4 + end(ben_q)[2])      # dernier trimestre commun avec les vrais
  nb_ext <- fin_ext - (2026 * 4 + 1) + 1
  if (nb_ext >= 2) { ext_est <- window(est, start = c(2026, 1), end = c(2026, nb_ext)); rx <- mesure(ext_est, window(ben_q, start = c(2026, 1), end = c(2026, nb_ext))); nb_ext <- length(ext_est)
  } else { rx <- rep(NA, 3); nb_ext <- 0 }
  out[[nom]] <- data.frame(methode = nom, rmse_niveau_dans_l_echantillon = unname(r[1]), correlation_croissance = unname(r[2]), rmse_croissance_points = unname(r[3]),
                           rmse_niveau_extrapolation_2026 = unname(rx[1]), trimestres_extrapoles = nb_ext,
                           rho = if (!is.null(m$rho)) m$rho else NA)
}
A <- bind_rows(out) |> mutate(across(where(is.numeric), ~ round(.x, 3)))
write.csv(A, file.path(TAB, "14_retrouver_les_trimestres_caches.csv"), row.names = FALSE, fileEncoding = "UTF-8")
print(A)
# Pour la figure : vrais trimestres contre estimations, glissement trimestriel
fig <- data.frame(t = as.numeric(time(ben_q)), vrai = as.numeric(ben_q))
for (nom in names(estimes)) { e <- window(estimes[[nom]], start = c(2008, 1), end = end(ben_q)); fig[[nom]] <- c(as.numeric(e), rep(NA, length(ben_q) - length(e))) }
write.csv(fig, file.path(TAB, "14b_trimestres_vrais_et_estimes.csv"), row.names = FALSE, fileEncoding = "UTF-8")

# ---------- Essai B : prévoir l'inflation annuelle ----------
infl_an <- function(a) (a[-1] / a[-length(a)] - 1) * 100
rb <- list()
for (t in 2014:2025) {
  fin_prec <- c(t - 1, 4)
  a_passe <- window(ben_a, end = t - 1)
  vrai_t <- mean(window(ben_q, start = c(t, 1), end = c(t, 4)))
  cible <- (vrai_t / as.numeric(window(ben_a, start = t - 1, end = t - 1)) - 1) * 100
  ip <- window(ind_part, end = fin_prec)
  # (2) trimestres estimés par Chow-Lin à partir de l'annuel et de l'indicateur
  m <- td(a_passe ~ 0 + ip, conversion = "average", to = "quarterly", method = "chow-lin-maxlog")
  q_est <- window(predict(m), end = fin_prec)
  prevoir_t <- function(q) {
    f <- forecast(auto.arima(log(q), ic = "bic", max.order = 4, stepwise = TRUE, approximation = FALSE), h = 4)
    (mean(exp(as.numeric(f$mean))) / as.numeric(window(ben_a, start = t - 1, end = t - 1)) - 1) * 100
  }
  q_vrai <- window(ben_q, end = fin_prec)
  past_infl <- infl_an(window(ben_a, end = t - 1))
  rb[[length(rb) + 1]] <- data.frame(annee = t, realise = cible,
    `Annuel : naïf` = tail(past_infl, 1), `Annuel : moyenne des 5 dernières` = mean(tail(past_infl, 5)),
    `Trimestres estimés (Chow-Lin)` = prevoir_t(q_est), `Vrais trimestres` = prevoir_t(q_vrai), check.names = FALSE)
}
B <- bind_rows(rb)
write.csv(B |> mutate(across(where(is.numeric) & !annee, ~ round(.x, 2))), file.path(TAB, "15_prevoir_avec_trimestres_estimes_ou_vrais.csv"), row.names = FALSE, fileEncoding = "UTF-8")
resB <- B |> pivot_longer(-c(annee, realise), names_to = "methode", values_to = "prevision") |> mutate(erreur = prevision - realise) |>
  group_by(methode) |> summarise(rmse = round(sqrt(mean(erreur^2)), 2), mae = round(mean(abs(erreur)), 2), biais = round(mean(erreur), 2), n = n(), .groups = "drop") |> arrange(rmse)
write.csv(resB, file.path(TAB, "15b_erreurs_trimestres_estimes_ou_vrais.csv"), row.names = FALSE, fileEncoding = "UTF-8")
print(resB)
# Diebold-Mariano : trimestres estimés contre annuel seul (n = 12, à lire avec prudence)
dmp <- function(a, b) { d <- (B[[a]] - B$realise)^2 - (B[[b]] - B$realise)^2; n <- length(d); s <- mean(d) / sqrt(var(d) / n) * sqrt((n - 1) / n); round(2 * pt(-abs(s), n - 1), 3) }
dm_tab <- data.frame(comparaison = c("Trimestres estimés contre annuel : naïf", "Trimestres estimés contre annuel : moyenne des 5 dernières", "Vrais trimestres contre annuel : naïf", "Vrais trimestres contre trimestres estimés"),
  p_diebold_mariano = c(dmp("Trimestres estimés (Chow-Lin)", "Annuel : naïf"), dmp("Trimestres estimés (Chow-Lin)", "Annuel : moyenne des 5 dernières"),
                        dmp("Vrais trimestres", "Annuel : naïf"), dmp("Vrais trimestres", "Trimestres estimés (Chow-Lin)")))
write.csv(dm_tab, file.path(TAB, "15c_tests_de_precision_trimestres.csv"), row.names = FALSE, fileEncoding = "UTF-8"); print(dm_tab)

# ---------- Essai C : croissance, sans indicateur trimestriel ----------
p <- read.csv(file.path(CLEAN, "panel_annuel.csv"))
g <- p |> filter(pays == "BEN", annee >= 1990, annee <= 2024) |> arrange(annee)
niveau <- ts(100 * cumprod(c(1, 1 + g$croissance_weo[-1] / 100)), start = 1990)    # PIB réel, indice annuel (flux)
rc <- list()
for (t in 2005:2024) {
  a_passe <- window(niveau, end = t - 1)
  q <- predict(td(a_passe ~ 1, to = "quarterly", conversion = "sum", method = "denton-cholette"))
  f <- forecast(auto.arima(log(q), ic = "bic", max.order = 4, stepwise = TRUE, approximation = FALSE), h = 4)
  an_prevu <- sum(exp(as.numeric(f$mean))) * as.numeric(window(niveau, start = t - 1, end = t - 1)) / sum(window(q, start = c(t - 1, 1), end = c(t - 1, 4)))
  nv <- as.numeric(window(niveau, end = t - 1)); gr <- (nv[-1] / nv[-length(nv)] - 1) * 100     # as.numeric : évite l'alignement des séries temporelles
  rc[[length(rc) + 1]] <- data.frame(annee = t, realise = g$croissance_weo[g$annee == t],
    `Trimestres estimés (Denton)` = (an_prevu / as.numeric(window(niveau, start = t - 1, end = t - 1)) - 1) * 100,
    `Annuel : naïf` = tail(gr, 1), `Annuel : moyenne des 5 dernières` = mean(tail(gr, 5)), check.names = FALSE)
}
C <- bind_rows(rc)
resC <- C |> pivot_longer(-c(annee, realise), names_to = "methode", values_to = "prevision") |> mutate(erreur = prevision - realise) |>
  group_by(methode) |> summarise(rmse = round(sqrt(mean(erreur^2)), 2), mae = round(mean(abs(erreur)), 2), n = n(), .groups = "drop") |> arrange(rmse)
write.csv(resC, file.path(TAB, "16_croissance_trimestres_estimes_sans_indicateur.csv"), row.names = FALSE, fileEncoding = "UTF-8")
print(resC)
cat("\nFait.\n")
