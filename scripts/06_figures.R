# Étude 2 : les figures. Style : bleu marine en base, rouge seulement pour un vrai problème, vert pour un vrai point fort,
# pas de quadrillage, titre qui dit le message. Les nombres des titres viennent des tableaux.
source("scripts/00_config.R")
suppressPackageStartupMessages(library(ggplot2))
dec <- function(x, n = 1) format(round(x, n), nsmall = n, decimal.mark = ",")
theme_etude <- theme_minimal(base_size = 11, base_family = "sans") +
  theme(panel.grid = element_blank(), axis.line = element_line(colour = GRIS, linewidth = 0.3), axis.ticks = element_line(colour = GRIS, linewidth = 0.3),
        plot.title = element_text(face = "bold", colour = BLEU, size = 12.5, hjust = 0), plot.title.position = "plot",
        plot.subtitle = element_text(colour = "#555555", size = 9.5), plot.caption = element_text(colour = "#666666", size = 8, hjust = 0),
        plot.caption.position = "plot", axis.title = element_text(colour = "#444444", size = 9.5), legend.position = "top",
        legend.title = element_blank(), plot.margin = margin(10, 14, 8, 10))
cut <- function(x, w = 105) paste(strwrap(x, w), collapse = "\n")     # retours à la ligne pour que rien ne soit coupé
sauve <- function(g, nom, h = 4.4) {
  g <- g + labs(title = cut(g$labels$title, 72), subtitle = cut(g$labels$subtitle, 120), caption = cut(g$labels$caption, 135))
  ggsave(file.path(FIG, nom), g, width = 8, height = h + 0.25, dpi = 200, bg = "white")
}
SRC <- "Source : FMI, Perspectives de l'économie mondiale (WEO) ; calculs de l'auteur."

SRC <- "Source : FMI (WEO annuel et prix mensuels), Banque mondiale ; calculs de l'auteur."
p <- read.csv(file.path(CLEAN, "panel_annuel.csv"))
ben <- p |> filter(pays == "BEN", annee >= 1990)

# 1. Erreur de chaque méthode annuelle
me <- read.csv(file.path(TAB, "10b_erreurs_de_prevision_annuelles.csv"))
ordre <- me |> group_by(methode) |> summarise(r = mean(rmse)) |> arrange(r) |> pull(methode)
mm <- me |> mutate(methode = factor(methode, levels = rev(ordre)), meilleur = ave(rmse, variable, FUN = min) == rmse)
bm <- mm |> filter(methode == "Moyenne des 5 dernières")
g1 <- ggplot(mm, aes(methode, rmse, fill = meilleur)) + geom_col(width = 0.7) + coord_flip() + facet_wrap(~variable, scales = "fixed") +
  geom_text(aes(label = dec(rmse, 1)), hjust = -0.2, size = 3, colour = "#444444") +
  scale_fill_manual(values = c("TRUE" = VERT, "FALSE" = CLAIR), guide = "none") + scale_y_continuous(expand = expansion(mult = c(0, 0.15))) +
  labs(title = paste0("La moyenne des 5 dernières années est la plus précise, de peu : erreur de ", dec(bm$rmse[bm$variable == "Croissance"]), " point sur la croissance et ", dec(bm$rmse[bm$variable == "Inflation"]), " sur l'inflation"),
       subtitle = "Erreur quadratique moyenne (RMSE, en points) de 20 prévisions à un an, 2005-2024. Plus la barre est courte, meilleure est la méthode.",
       x = NULL, y = "Points de pourcentage", caption = paste(SRC, "Test de Diebold-Mariano : aucune méthode n'est significativement meilleure que la moyenne depuis 1990 pour la croissance.")) +
  theme_etude + theme(strip.text = element_text(face = "bold", colour = BLEU))
sauve(g1, "01_erreurs_methodes_annuelles.png", 4.6)

# 2. Prévu contre réalisé avec la moyenne des 5 dernières années
pr <- read.csv(file.path(TAB, "10_previsions_pseudo_hors_echantillon.csv")) |> filter(methode == "Moyenne des 5 dernières")
rmse_g <- me$rmse[me$variable == "Croissance" & me$methode == "Moyenne des 5 dernières"]
g2 <- ggplot(pr, aes(annee)) + geom_col(aes(y = realise), fill = CLAIR, width = 0.7) + geom_line(aes(y = prevision), colour = BLEU, linewidth = 1) + geom_point(aes(y = prevision), colour = BLEU, size = 1.6) +
  facet_wrap(~variable, scales = "free_y") +
  labs(title = "Avec la moyenne des 5 dernières années, la prévision reste près du niveau moyen et ne voit pas les à-coups",
       subtitle = "Barres : valeur réalisée. Ligne : prévision faite un an plus tôt, avec les seules données connues à l'époque.", x = NULL, y = "% par an",
       caption = paste(SRC, "Inflation : 2005-2024.")) + theme_etude + theme(strip.text = element_text(face = "bold", colour = BLEU))
sauve(g2, "02_prevu_contre_realise.png", 4.2)

# 3. Mois connus et erreur sur l'inflation de l'année
mi <- read.csv(file.path(TAB, "12c_erreurs_inflation_selon_les_mois_connus.csv"))
ann_n <- mi$rmse[mi$methode == "Annuel : naïf"]
sa <- mi |> filter(grepl("SARIMA|Glissement", methode)) |> mutate(methode = ifelse(methode == "SARIMA mensuel", "Modèle mensuel (SARIMA)", "Glissement annuel conservé"))
g3 <- ggplot(sa, aes(mois_connus, rmse, colour = methode)) + geom_hline(yintercept = ann_n, colour = ROUGE, linetype = "dashed", linewidth = 0.6) +
  geom_line(linewidth = 1) + geom_point(size = 2.2) +
  annotate("text", x = 4.5, y = ann_n + 0.12, label = paste0("Prévision annuelle naïve faite en décembre : ", dec(ann_n, 2), " point"), colour = ROUGE, size = 3.3) +
  scale_colour_manual(values = c("Modèle mensuel (SARIMA)" = BLEU, "Glissement annuel conservé" = GRIS)) + scale_x_continuous(breaks = c(0, 3, 6, 9)) +
  labs(title = paste0("Les prix mensuels n'aident vraiment qu'à partir du 6e mois : l'erreur tombe de ", dec(sa$rmse[sa$mois_connus == 0 & sa$methode == "Modèle mensuel (SARIMA)"]), " à ", dec(sa$rmse[sa$mois_connus == 9 & sa$methode == "Modèle mensuel (SARIMA)"]), " point"),
       subtitle = "Erreur (RMSE, en points) sur l'inflation annuelle, selon le nombre de mois de l'année déjà connus, 12 années de 2014 à 2025.",
       x = "Mois de l'année déjà connus au moment de la prévision", y = "Erreur (points de pourcentage)", caption = SRC) + theme_etude
sauve(g3, "03_mois_connus_et_erreur.png", 4.2)

# 4. Trimestres estimés contre vrais trimestres
tq <- read.csv(file.path(TAB, "14b_trimestres_vrais_et_estimes.csv"), check.names = FALSE)
A <- read.csv(file.path(TAB, "14_retrouver_les_trimestres_caches.csv"))
gq <- function(x) c(NA, diff(log(x)) * 100)
dq <- data.frame(t = tq$t, `Vrais trimestres` = gq(tq$vrai), `Chow-Lin avec les prix des partenaires` = gq(tq[["Chow-Lin, indicateur partenaires"]]), check.names = FALSE) |>
  pivot_longer(-t) |> filter(t >= 2016, !is.na(value))
cl <- A[A$methode == "Chow-Lin, indicateur partenaires", ]
g4 <- ggplot(dq, aes(t, value, colour = name, linewidth = name)) + geom_hline(yintercept = 0, colour = GRIS, linewidth = 0.3) + geom_line() +
  scale_colour_manual(values = c("Vrais trimestres" = BLEU, "Chow-Lin avec les prix des partenaires" = ROUGE)) + scale_linewidth_manual(values = c(1.1, 0.7), guide = "none") + scale_x_continuous(breaks = seq(2016, 2026, 2)) +
  labs(title = paste0("Les trimestres estimés suivent mal les vrais : corrélation de ", dec(cl$correlation_croissance, 2), " seulement"),
       subtitle = "Variation des prix d'un trimestre à l'autre, en %, Bénin, 2016-2026. Les trimestres estimés sont calculés à partir des moyennes annuelles et des prix des partenaires.",
       x = NULL, y = "% d'un trimestre à l'autre", caption = paste(SRC, "Les trimestres estimés n'ajoutent pas d'information : ils viennent des mêmes données annuelles.")) + theme_etude
sauve(g4, "04_trimestres_estimes_et_vrais.png", 4.3)

# 5. Fourchettes : croissance et inflation
fs <- read.csv(file.path(TAB, "17_synthese_previsions_et_projections_fmi.csv"))
hist_g <- ben |> filter(annee >= 2012, annee <= 2024) |> transmute(variable = "Croissance", annee, valeur = croissance_weo)
mensann <- read.csv(file.path(TAB, "12_inflation_annuelle_depuis_prix_mensuels.csv"))
hist_i <- ben |> filter(annee >= 2012, annee <= 2024) |> transmute(variable = "Inflation", annee, valeur = inflation_weo)
hh <- bind_rows(hist_g, hist_i)
fy <- fs |> filter(source != "Observé (prix mensuels)", annee >= 2025) |> mutate(groupe = ifelse(grepl("annuelles", source), "Moyenne des 5 dernières années", "Prix mensuels (SARIMA)"))
fmi_l <- fs |> distinct(variable, annee, fmi) |> filter(annee >= 2025)
g5 <- ggplot() + geom_line(data = hh, aes(annee, valeur), colour = BLEU, linewidth = 0.9) + geom_point(data = hh, aes(annee, valeur), colour = BLEU, size = 1.5) +
  geom_ribbon(data = fy, aes(annee, ymin = bas80, ymax = haut80, fill = groupe), alpha = 0.18) +
  geom_ribbon(data = fy, aes(annee, ymin = bas50, ymax = haut50, fill = groupe), alpha = 0.3) +
  geom_line(data = fy, aes(annee, prevision, colour = groupe), linewidth = 1, linetype = "dashed") +
  geom_point(data = fmi_l, aes(annee, fmi), colour = ROUGE, shape = 18, size = 3.2) +
  facet_wrap(~variable, scales = "free_y") +
  scale_colour_manual(values = c("Moyenne des 5 dernières années" = GRIS, "Prix mensuels (SARIMA)" = BLEU), aesthetics = c("colour", "fill")) +
  labs(title = "Les projections du FMI (losanges rouges) restent dans nos fourchettes à 80 %, mais celles-ci sont larges",
       subtitle = "Historique (ligne pleine), prévisions 2025-2027 (tirets) avec fourchettes à 50 % et 80 % tirées des erreurs passées, et valeurs du FMI.",
       x = NULL, y = "% par an", caption = paste(SRC, "Inflation 2026 : dix mois de prix connus, d'où une fourchette étroite.")) + theme_etude + theme(strip.text = element_text(face = "bold", colour = BLEU))
sauve(g5, "05_previsions_et_fmi.png", 4.4)

# 6. Scénarios de croissance : indice du PIB réel, fin 2025 = 100
sc <- read.csv(file.path(TAB, "18_scenarios_croissance.csv"), check.names = FALSE)
scl <- do.call(rbind, lapply(seq_len(nrow(sc)), function(i) data.frame(scenario = sc$scenario[i], annee = 2025:2027,
        indice = c(100, 100 * (1 + sc$`2026`[i] / 100), 100 * (1 + sc$`2026`[i] / 100) * (1 + sc$`2027`[i] / 100)))))
ecart <- sc$`cumul 2026-2027`[1] - sc$`cumul 2026-2027`[2]
g6 <- ggplot(scl, aes(annee, indice, colour = scenario)) + geom_line(linewidth = 1.1) + geom_point(size = 2.5) +
  scale_colour_manual(values = c("Le rythme depuis 2017 se poursuit" = BLEU, "Retour au rythme de 1990-2016" = ROUGE, "Projection du FMI (repère)" = GRIS)) +
  scale_x_continuous(breaks = 2025:2027) +
  labs(title = paste0("Fin 2027, le PIB serait ", dec(ecart), " points plus haut si le rythme depuis 2017 se poursuit que s'il revient à la moyenne de 1990-2016"),
       subtitle = paste0("PIB réel, fin 2025 = 100. Rythme depuis 2017 : ", dec(sc$`2026`[1]), " % par an. Retour à la moyenne longue : ", dec(sc$`2026`[2]), " % par an."),
       x = NULL, y = "Indice du PIB réel", caption = paste(SRC, "Scénarios, pas prévisions : ils ne disent pas lequel est le plus probable.")) + theme_etude
sauve(g6, "06_scenarios_croissance.png", 4.0)
cat("Figures écrites.\n")
