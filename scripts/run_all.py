"""Relance toute l'étude depuis un clone vierge : python scripts/run_all.py

Étapes : téléchargement des données, six scripts R, nettoyage du classeur Excel, puis note, rapport, support, README et vérifications.
Rscript est cherché dans le PATH, puis dans C:\\Program Files\\R. Le dossier des paquets R se règle avec R_LIB_OSAW.
"""
import glob
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "scripts"


def rscript():
    exe = shutil.which("Rscript")
    if exe:
        return exe
    trouves = sorted(glob.glob(r"C:\Program Files\R\R-*\bin\Rscript.exe"))
    if not trouves:
        raise SystemExit("Rscript introuvable : installer R 4.4 ou plus.")
    return trouves[-1]


def run(cmd, titre):
    print(f"\n=== {titre} ===", flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True)


run([sys.executable, "-X", "utf8", str(S / "get_data.py")], "get_data.py")
R = rscript()
for f in ["01_prepare", "02_previsions_annuelles", "03_inflation_mensuelle", "04_desagregation_temporelle", "05_synthese_et_scenarios", "06_figures", "07_excel"]:
    run([R, f"scripts/{f}.R"], f"{f}.R")
run([sys.executable, "-X", "utf8", str(S / "fix_xlsx.py")], "fix_xlsx.py")
run([sys.executable, "-X", "utf8", str(S / "build_deliverables.py")], "build_deliverables.py")
run([sys.executable, "-X", "utf8", str(S / "build_readme.py")], "build_readme.py")
run([sys.executable, "-X", "utf8", str(S / "check_results.py")], "check_results.py (journal des vérifications)")
print("\nTerminé.")
