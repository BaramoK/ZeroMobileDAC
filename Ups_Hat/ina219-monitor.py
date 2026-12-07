#!/usr/bin/env python3
"""ina219-monitor — Surveillance batterie UPS HAT (INA219) pour ZeroMobileDAC.

Script installé par install.sh dans /usr/local/bin/zeromobiledac/.
Configuration externe : /etc/zeromobiledac/ina219.conf
(voir Ups_Hat/ina219.conf pour la référence des paramètres).
"""
import time
import os
import csv
import math
import logging
from datetime import datetime

from ina219_common import (
    INA219, battery_bar, calc_percent, get_status, load_config,
)

# ─────────────────────────────────────────
#  CONFIGURATION
# ─────────────────────────────────────────
# Valeurs communes aux deux outils ; seules les fonctions propres au service
# (journalisation, CSV et alertes) restent dans ce fichier.
CONFIG_FILE = os.environ.get("ZEROMOBILEDAC_INA219_CONF",
                             "/etc/zeromobiledac/ina219.conf")
_cfg = load_config(CONFIG_FILE)

I2C_BUS          = _cfg["i2c_bus"]
I2C_ADDR         = _cfg["i2c_addr"]
REFRESH_SEC      = _cfg["refresh_sec"]
LOG_FILE         = _cfg["log_file"]
CSV_FILE         = _cfg["csv_file"]
ALERT_LOW        = _cfg["alert_low"]
ALERT_CRITICAL   = _cfg["alert_critical"]
ALERT_HYSTERESIS = _cfg["alert_hysteresis"]  # marge (%) pour annuler un arrêt déjà programmé
SHUTDOWN_DELAY   = _cfg["shutdown_delay"]
VMIN             = _cfg["vmin"]
VMAX             = _cfg["vmax"]

# ─────────────────────────────────────────
#  LOGGING (fichier uniquement, pas console)
# ─────────────────────────────────────────
# S'assurer que le répertoire de log existe (si lancé sans passer par install.sh).
try:
    os.makedirs(os.path.dirname(LOG_FILE) or ".", exist_ok=True)
except OSError:
    pass  # répertoire déjà présent ou non créable : FileHandler signalera l'erreur réelle

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        # ← StreamHandler retiré pour ne pas polluer l'affichage
    ]
)
log = logging.getLogger(__name__)

def init_csv():
    # S'assurer que le répertoire de données existe (si lancé sans install.sh).
    os.makedirs(os.path.dirname(CSV_FILE) or ".", exist_ok=True)
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", newline="") as f:
            csv.writer(f).writerow([
                "datetime", "voltage_V", "shunt_mV",
                "current_A", "power_W", "percent", "status"
            ])

def log_csv(voltage, shunt, current_A, power, percent, status):
    with open(CSV_FILE, "a", newline="") as f:
        csv.writer(f).writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            round(voltage,   4),
            round(shunt,     4),
            round(current_A, 4),
            round(power,     4),
            round(percent,   1),
            status.strip()
        ])

# ─────────────────────────────────────────
#  MESSAGES FLOTTANTS (alertes en console)
# ─────────────────────────────────────────
# Stocke les messages à afficher sous le tableau
_messages = []
NB_MSG_LINES = 3   # nombre de lignes réservées aux messages

def push_message(msg):
    """Ajoute un message dans la zone de messages (max NB_MSG_LINES)."""
    timestamp = datetime.now().strftime("%H:%M:%S")
    _messages.append(f"  [{timestamp}] {msg}")
    if len(_messages) > NB_MSG_LINES:
        _messages.pop(0)

# ─────────────────────────────────────────
#  AFFICHAGE
# ─────────────────────────────────────────
def display(voltage, shunt, current_A, power, percent, status, first_run):
    """Affichage console qui s'actualise en place."""

    # Zone messages (remplie de lignes vides si pas assez de messages)
    msg_lines = _messages + [""] * (NB_MSG_LINES - len(_messages))

    lines = [
        "=" * 45,
        f"  📡 UPS Monitor — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 45,
        f"  Tension     : {voltage:6.3f} V",
        f"  Shunt       : {shunt*1000:6.3f} mV",
        f"  Courant     : {current_A:6.3f} A",
        f"  Puissance   : {power:6.3f} W",
        f"  Batterie    : {battery_bar(percent)}",
        f"  État        : {status}",
        "─" * 45,
        *msg_lines,        # ← zone réservée aux alertes
        "=" * 45,
        ""
    ]

    if not first_run:
        # Remonter le curseur exactement du bon nombre de lignes
        print(f"\033[{len(lines)}A", end="")

    for line in lines:
        print(f"\033[2K{line}")

# ─────────────────────────────────────────
#  ALERTES
# ─────────────────────────────────────────
def schedule_shutdown():
    """Programme l'arrêt système ; retourne le délai réel annoncé (minutes)."""
    minutes = max(1, math.ceil(SHUTDOWN_DELAY / 60))
    os.system(f"sudo shutdown -h +{minutes} 'Batterie critique !'")
    return minutes

def cancel_shutdown():
    """Annule un arrêt système préalablement programmé."""
    os.system("sudo shutdown -c 'Batterie de nouveau suffisante'")

def check_alerts(percent, shutdown_sent):
    # Batterie critique : programmer l'arrêt (une seule fois)
    if percent <= ALERT_CRITICAL and not shutdown_sent:
        msg = f"⛔ CRITIQUE ({percent:.1f}%) — arrêt dans {SHUTDOWN_DELAY}s !"
        log.warning(msg)
        push_message(msg)
        schedule_shutdown()
        return True
    # Batterie rechargée au-dessus du seuil faible (+ hystérésis) : annuler l'arrêt
    if shutdown_sent and percent >= ALERT_LOW + ALERT_HYSTERESIS:
        msg = f"✅ Batterie rechargée ({percent:.1f}%) — arrêt annulé"
        log.info(msg)
        push_message(msg)
        cancel_shutdown()
        return False
    # Batterie faible : alerter (sans répéter si un arrêt est déjà programmé)
    if percent <= ALERT_LOW and not shutdown_sent:
        msg = f"⚠️  Batterie faible : {percent:.1f}%"
        log.warning(msg)
        push_message(msg)
    return shutdown_sent

# ─────────────────────────────────────────
#  PROGRAMME PRINCIPAL
# ─────────────────────────────────────────
if __name__ == "__main__":

    log.info("Démarrage surveillance INA219")
    init_csv()

    try:
        ina = INA219(i2c_bus=I2C_BUS, addr=I2C_ADDR)
    except Exception:
        print("❌ Impossible de contacter l'INA219. Vérifiez le câblage I2C.")
        log.critical("Impossible de contacter l'INA219.")
        exit(1)

    shutdown_sent = False
    cycle         = 0
    first_run     = True

    # Cacher le curseur pour un affichage plus propre
    print("\033[?25l", end="")

    try:
        while True:
            try:
                voltage    = ina.getBusVoltage_V()
                shunt      = ina.getShuntVoltage_mV() / 1000
                current_mA = ina.getCurrent_mA()
                power      = ina.getPower_W()
                percent    = calc_percent(voltage, VMIN, VMAX)
                status     = get_status(current_mA)
                current_A  = current_mA / 1000

                display(voltage, shunt, current_A, power, percent, status, first_run)
                first_run = False

                if cycle % 5 == 0:
                    log_csv(voltage, shunt, current_A, power, percent, status)

                shutdown_sent = check_alerts(percent, shutdown_sent)
                cycle += 1

            except Exception as e:
                push_message(f"❌ Erreur : {e}")
                log.error(f"Erreur lecture capteur : {e}")

            time.sleep(REFRESH_SEC)

    except KeyboardInterrupt:
        # Réafficher le curseur avant de quitter
        print("\033[?25h", end="")
        print("\n\n  👋 Arrêt demandé. Au revoir !\n")
        log.info("Arrêt demandé par l'utilisateur (Ctrl+C)")

