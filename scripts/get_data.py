"""Télécharge les séries publiques dans data/raw/ : FMI (WEO annuel), Banque mondiale (WDI annuel) et prix à la consommation MENSUELS du FMI (base CPI).

Les fichiers bruts ne sont jamais modifiés après téléchargement. Un fichier MANIFEST.csv garde
la date du téléchargement, l'adresse et l'empreinte SHA-256 de chaque fichier : les sources sont
mises à jour deux fois par an, donc on ne fige pas l'empreinte, on la consigne.
"""
import csv
import hashlib
import json
import time
import subprocess
from datetime import date
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
# Les huit pays de l'UEMOA
PAYS = ["BEN", "BFA", "CIV", "GNB", "MLI", "NER", "SEN", "TGO"]
# Voisin et premier partenaire commercial du Bénin, hors UEMOA : repère pour l'inflation
VOISIN = ["NGA"]

WDI = {
    "NY.GDP.MKTP.KD.ZG": "croissance_pib_reel_pct",
    "NY.GDP.MKTP.KD": "pib_reel_usd_2015",
    "NY.GDP.PCAP.KD": "pib_par_habitant_usd_2015",
    "FP.CPI.TOTL.ZG": "inflation_ipc_pct",
    "SP.POP.TOTL": "population",
    "NE.EXP.GNFS.ZS": "exportations_pct_pib",
    "BX.TRF.PWKR.DT.GD.ZS": "transferts_migrants_pct_pib",
    "NV.AGR.TOTL.ZS": "agriculture_pct_pib",
}
WEO = {
    "NGDP_RPCH": "croissance_pib_reel_pct",
    "PCPIPCH": "inflation_ipc_pct",
    "GGXCNL_NGDP": "solde_budgetaire_global_pct_pib",
    "GGXWDG_NGDP": "dette_brute_pct_pib",
    "BCA_NGDPD": "compte_courant_pct_pib",
    "NGDPD": "pib_nominal_milliards_usd",
}


# Indice mensuel des prix à la consommation (tous produits), base de données CPI du FMI (api.imf.org)
CPI_URL = "https://api.imf.org/external/sdmx/2.1/data/IMF.STA,CPI/{pays}.CPI._T.IX.M"


def fetch(url, tries=5):
    """Télécharge avec curl (plus fiable que urllib avec ces deux serveurs)."""
    for k in range(tries):
        r = subprocess.run(["curl", "-s", "-L", "-m", "90", "-H", "Accept: application/json", "-w", "%{http_code}", url], capture_output=True)
        body, code = r.stdout[:-3], r.stdout[-3:]
        if code == b"200" and body.lstrip()[:1] in (b"{", b"["):
            return body
        print("  nouvel essai", k + 1, code)
        time.sleep(5 * (k + 1))
    print("  ÉCHEC :", url, flush=True)
    return None


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def get_or_cache(name, url):
    """Réutilise le fichier déjà téléchargé : le serveur de la Banque mondiale est parfois très lent."""
    f = RAW / name
    if f.exists() and f.stat().st_size > 0:
        return f.read_bytes()
    body = fetch(url)
    if body:
        f.write_bytes(body)
    return body


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    rows, manquants = [], []
    # FMI d'abord : serveur rapide
    for code in WEO:
        url = f"https://www.imf.org/external/datamapper/api/v1/{code}/" + "/".join(PAYS + VOISIN)
        body = get_or_cache(f"weo_{code}.json", url)
        if body is None:
            manquants.append(f"WEO {code}")
            continue
        rows.append(["FMI WEO (DataMapper)", code, url, sha256(body), date.today().isoformat()])
        print("WEO", code, "ok", flush=True)
    # Banque mondiale : une requête pour les neuf pays par indicateur
    for code in WDI:
        url = (f"https://api.worldbank.org/v2/country/{';'.join(PAYS + VOISIN)}/indicator/{code}"
               "?format=json&per_page=1000&date=1960:2026")
        body = get_or_cache(f"wdi_{code}.json", url)
        if body is None:
            manquants.append(f"WDI {code}")
            continue
        rows.append(["Banque mondiale WDI", code, url, sha256(body), date.today().isoformat()])
        print("WDI", code, "ok", flush=True)
    # Prix mensuels : un fichier par pays
    for pays in PAYS + VOISIN:
        url = CPI_URL.format(pays=pays)
        body = get_or_cache(f"cpi_mensuel_{pays}.json", url)
        if body is None:
            manquants.append(f"CPI mensuel {pays}")
            continue
        rows.append(["FMI CPI (SDMX, en-tête Accept: application/json)", f"CPI_{pays}", url, sha256(body), date.today().isoformat()])
        print("CPI mensuel", pays, "ok", flush=True)
    with open(RAW / "MANIFEST.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source", "indicateur", "adresse", "sha256", "date_telechargement"])
        w.writerows(rows)
    if manquants:
        print("Manquants (relancer le script) :", manquants)
        raise SystemExit(1)
    print("Terminé.")


if __name__ == "__main__":
    main()
