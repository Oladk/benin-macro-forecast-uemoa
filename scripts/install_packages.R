# Installe les paquets R utilisés. Lancer une fois : Rscript scripts/install_packages.R
# Pour installer dans un dossier à part, définir R_LIB_OSAW avant (par exemple D:/outils/R_lib).
lib <- Sys.getenv("R_LIB_OSAW", unset = "")
if (nzchar(lib)) { dir.create(lib, showWarnings = FALSE, recursive = TRUE); .libPaths(c(lib, .libPaths())) }
pkgs <- c("tempdisagg", "strucchange", "urca", "forecast", "vars", "mFilter", "tseries", "lmtest", "sandwich",
          "MASS", "readr", "jsonlite", "dplyr", "tidyr", "ggplot2", "openxlsx")
manquants <- setdiff(pkgs, rownames(installed.packages()))
if (length(manquants)) install.packages(manquants, repos = "https://cloud.r-project.org", lib = if (nzchar(lib)) lib else NULL)
for (p in pkgs) cat(sprintf("%-12s %s\n", p, as.character(requireNamespace(p, quietly = TRUE))))
