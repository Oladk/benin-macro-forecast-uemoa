# Étude 2, partie B : prévoir l'inflation annuelle avec de VRAIES données mensuelles (indice des prix du FMI, Bénin, 2008-2026).
# Question : combien les mois déjà connus de l'année réduisent-ils l'erreur sur l'inflation de l'année ?
source("scripts/00_config.R")
suppressPackageStartupMessages(library(forecast))
set.seed(2026)

cpi <- read.csv(file.path(CLEAN, "cpi_mensuel.csv")) |> filter(pays == "BEN") |> arrange(annee, mois)
stopifnot(nrow(cpi) == length(seq(as.Date("2008-01-01"), as.Date("2026-10-01"), by = "month")))   # aucune lacune
idx <- cpi$indice; an <- cpi$annee; mo <- cpi$mois
ANNEES <- sort(unique(an))
moy_an <- tapply(idx, an, mean)
infl_an <- (moy_an[-1] / moy_an[-length(moy_an)] - 1) * 100         # inflation annuelle (moyenne annuelle de l'indice), 2009 et après
names(infl_an) <- ANNEES[-1]
write.csv(data.frame(annee = as.integer(names(infl_an)), inflation_depuis_prix_mensuels = round(infl_an, 2),
                     mois_disponibles = as.vector(table(an)[-1])), file.path(TAB, "12_inflation_annuelle_depuis_prix_mensuels.csv"), row.names = FALSE, fileEncoding = "UTF-8")

# Moyenne annuelle de l'indice quand on connaît m mois et qu'on a prévu les (12 - m) suivants
infl_annee_prevue <- function(connus, futurs, moy_prec) (mean(c(connus, futurs)) / moy_prec - 1) * 100

prevoit <- function(t, m, methode) {
  k <- which(an < t | (an == t & mo <= m))         # mois connus à la date d'origine
  h <- 12 - m
  connus_t <- idx[an == t & mo <= m]
  y <- idx[k]
  if (methode == "Glissement constant") {          # les mois à venir gardent le glissement annuel du dernier mois connu
    gl <- y[length(y)] / y[length(y) - 12]
    fut <- sapply(1:h, function(i) idx[an == t - 1 & mo == m + i] * gl)
  } else {                                         # les prix restent au niveau du dernier mois connu
    fut <- rep(y[length(y)], h)
  }
  infl_annee_prevue(connus_t, fut, moy_an[as.character(t - 1)])
}

EVAL <- 2014:2025            # il faut au moins 6 ans de prix mensuels (2008-2013) avant la première prévision
res <- list()
for (t in EVAL) for (m in 0:11) for (me in c("Glissement constant", "Prix au dernier niveau connu")) {
  pr <- tryCatch(prevoit(t, m, me), error = function(e) NA_real_)
  res[[length(res) + 1]] <- data.frame(annee = t, mois_connus = m, methode = me, prevision = pr, realise = infl_an[as.character(t)])
}
# Références avec les seules données annuelles (inflation annuelle tirée des prix mensuels, comme cible) : les mêmes années
for (t in EVAL) {
  past <- infl_an[as.character(2009:(t - 1))]
  res[[length(res) + 1]] <- data.frame(annee = t, mois_connus = 0, methode = "Annuel : naïf", prevision = tail(past, 1), realise = infl_an[as.character(t)])
  res[[length(res) + 1]] <- data.frame(annee = t, mois_connus = 0, methode = "Annuel : moyenne des 5 dernières", prevision = mean(tail(past, 5)), realise = infl_an[as.character(t)])
}
r <- bind_rows(res) |> mutate(erreur = prevision - realise)
write.csv(r |> mutate(across(c(prevision, realise, erreur), ~ round(.x, 2))), file.path(TAB, "12b_previsions_inflation_mensuelles.csv"), row.names = FALSE, fileEncoding = "UTF-8")

# Les années 2014-2016 n'ont que 3 à 5 années annuelles pour la moyenne des 5 dernières : on compare sur les mêmes années (2014-2025)
mes <- r |> group_by(methode, mois_connus) |>
  summarise(rmse = round(sqrt(mean(erreur^2, na.rm = TRUE)), 2), mae = round(mean(abs(erreur), na.rm = TRUE), 2), biais = round(mean(erreur, na.rm = TRUE), 2), n = sum(!is.na(erreur)), .groups = "drop") |>
  arrange(mois_connus, rmse)
# Test de Diebold-Mariano (correction HLN) contre la prévision annuelle naïve, sur les mêmes 12 années
e_naif <- r$erreur[r$methode == "Annuel : naïf"]
dm_p <- function(e) { d <- e^2 - e_naif^2; n <- length(d); s <- mean(d) / sqrt(var(d) / n) * sqrt((n - 1) / n); round(2 * pt(-abs(s), n - 1), 3) }
pv <- r |> filter(methode != "Annuel : naïf") |> arrange(annee) |> group_by(methode, mois_connus) |> summarise(p_contre_naif = dm_p(erreur), .groups = "drop")
mes <- left_join(mes, pv, by = c("methode", "mois_connus"))
write.csv(mes, file.path(TAB, "12c_erreurs_inflation_selon_les_mois_connus.csv"), row.names = FALSE, fileEncoding = "UTF-8")
print(mes, n = 30)

# ---------- Contexte : inflation de l'année 2026 (10 mois connus) et de 2027 ----------
ts_all <- ts(log(idx), frequency = 12, start = c(2008, 1))
fit <- auto.arima(ts_all, ic = "bic", max.order = 4, stepwise = TRUE, approximation = FALSE)
cat("\nModèle choisi sur toute la période :\n"); print(fit)
H <- 14                                                       # novembre 2026 à décembre 2027
sim <- sapply(1:3000, function(i) exp(as.numeric(simulate(fit, nsim = H, future = TRUE, bootstrap = TRUE))))   # chaque colonne : un chemin
connus26 <- idx[an == 2026]
a26 <- apply(sim, 2, function(s) (mean(c(connus26, s[1:2])) / moy_an["2025"] - 1) * 100)
m26 <- mean(c(connus26, exp(as.numeric(forecast(fit, h = 2)$mean))))
a27 <- apply(sim, 2, function(s) (mean(s[3:14]) / mean(c(connus26, s[1:2])) - 1) * 100)
q <- function(x) quantile(x, c(0.1, 0.25, 0.5, 0.75, 0.9), names = FALSE)
cur <- rbind(data.frame(annee = 2026, t(q(a26))), data.frame(annee = 2027, t(q(a27))))
names(cur) <- c("annee", "p10", "p25", "mediane", "p75", "p90")
cur$methode <- "SARIMA mensuel (simulation)"; cur[, 2:6] <- round(cur[, 2:6], 2)
glis <- idx[length(idx)] / idx[length(idx) - 12]               # glissement annuel d'octobre 2026
write.csv(cur, file.path(TAB, "13_inflation_2026_2027_depuis_prix_mensuels.csv"), row.names = FALSE, fileEncoding = "UTF-8")
write.csv(data.frame(indicateur = c("Inflation 2025 (moyenne annuelle, prix mensuels)", "Glissement annuel d'octobre 2026 (%)", "Inflation 2026 si novembre et décembre suivent le modèle (%)"),
                     valeur = round(c(infl_an["2025"], (glis - 1) * 100, (m26 / moy_an["2025"] - 1) * 100 + 0), 2)),
          file.path(TAB, "13b_situation_octobre_2026.csv"), row.names = FALSE, fileEncoding = "UTF-8")
print(cur); cat("Glissement annuel octobre 2026 :", round((glis - 1) * 100, 2), "\n")
# Courbe mensuelle pour la figure : glissement annuel observé
yoy <- data.frame(periode = cpi$periode, annee = an, mois = mo, glissement_annuel = c(rep(NA, 12), (idx[-(1:12)] / idx[1:(length(idx) - 12)] - 1) * 100))
write.csv(yoy |> mutate(glissement_annuel = round(glissement_annuel, 2)), file.path(TAB, "12d_glissement_annuel_mensuel.csv"), row.names = FALSE, fileEncoding = "UTF-8")
cat("\nFait.\n")
