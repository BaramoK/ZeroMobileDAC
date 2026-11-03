#!/usr/bin/env python3
"""ina219-monitor — Surveillance batterie UPS HAT (INA219) pour ZeroMobileDAC.

Script installé par install.sh dans /usr/local/bin/zeromobiledac/.
Configuration externe : /etc/zeromobiledac/ina219.conf
(voir Ups_Hat/ina219.conf pour la référence des paramètres).
"""
import smbus
import time
import os
import csv
import math
import logging
import configparser
from datetime import datetime

# ─────────────────────────────────────────
#  CONFIGURATION
# ─────────────────────────────────────────
# Fichier de configuration externe (surchargeable via variable d'env. pour les tests).
CONFIG_FILE = os.environ.get("ZEROMOBILEDAC_INA219_CONF",
                             "/etc/zeromobiledac/ina219.conf")

# Valeurs par défaut : utilisées si le fichier de configuration est absent.
_DEFAULTS = {
    "i2c_bus":          1,
    "i2c_addr":         0x43,
    "refresh_sec":      2,
    "vmin":             3.0,
    "vmax":             4.152,
    "alert_low":        15,
    "alert_critical":   5,
    "alert_hysteresis": 5,
    "shutdown_delay":   60,
    "log_file":         "/var/log/zeromobiledac/ina219.log",
    "csv_file":         "/var/lib/zeromobiledac/battery_log.csv",
}


def _get_int(section, key, default):
    """Lit un entier en acceptant les notations décimale (67) et hexadécimale (0x43)."""
    raw = section.get(key)
    return default if raw is None else int(raw, 0)


def load_config(path):
    """Charge la configuration depuis un fichier INI, avec repli sur les défauts."""
    cfg = dict(_DEFAULTS)
    parser = configparser.ConfigParser()
    if os.path.exists(path):
        parser.read(path)
        if parser.has_section("ina219"):
            s = parser["ina219"]
            cfg["i2c_bus"]     = _get_int(s, "i2c_bus", cfg["i2c_bus"])
            cfg["i2c_addr"]    = _get_int(s, "i2c_addr", cfg["i2c_addr"])
            cfg["refresh_sec"] = _get_int(s, "refresh_sec", cfg["refresh_sec"])
        if parser.has_section("battery"):
            s = parser["battery"]
            cfg["vmin"]             = s.getfloat("vmin", cfg["vmin"])
            cfg["vmax"]             = s.getfloat("vmax", cfg["vmax"])
            cfg["alert_low"]        = _get_int(s, "alert_low", cfg["alert_low"])
            cfg["alert_critical"]   = _get_int(s, "alert_critical", cfg["alert_critical"])
            cfg["alert_hysteresis"] = _get_int(s, "alert_hysteresis", cfg["alert_hysteresis"])
            cfg["shutdown_delay"]   = _get_int(s, "shutdown_delay", cfg["shutdown_delay"])
        if parser.has_section("paths"):
            s = parser["paths"]
            cfg["log_file"] = s.get("log_file", cfg["log_file"])
            cfg["csv_file"] = s.get("csv_file", cfg["csv_file"])
    return cfg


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

# ─────────────────────────────────────────
#  REGISTRES INA219
# ─────────────────────────────────────────
_REG_CONFIG      = 0x00
_REG_SHUNTVOLT   = 0x01
_REG_BUSVOLT     = 0x02
_REG_POWER       = 0x03
_REG_CURRENT     = 0x04
_REG_CALIBRATION = 0x05

class BusVoltageRange:
    RANGE_16V = 0x00
    RANGE_32V = 0x01

class Gain:
    DIV_1_40MV  = 0x00
    DIV_2_80MV  = 0x01
    DIV_4_160MV = 0x02
    DIV_8_320MV = 0x03

class ADCResolution:
    ADCRES_9BIT_1S    = 0x00
    ADCRES_10BIT_1S   = 0x01
    ADCRES_11BIT_1S   = 0x02
    ADCRES_12BIT_1S   = 0x03
    ADCRES_12BIT_2S   = 0x09
    ADCRES_12BIT_4S   = 0x0A
    ADCRES_12BIT_8S   = 0x0B
    ADCRES_12BIT_16S  = 0x0C
    ADCRES_12BIT_32S  = 0x0D
    ADCRES_12BIT_64S  = 0x0E
    ADCRES_12BIT_128S = 0x0F

class Mode:
    POWERDOWN            = 0x00
    SVOLT_TRIGGERED      = 0x01
    BVOLT_TRIGGERED      = 0x02
    SANDBVOLT_TRIGGERED  = 0x03
    ADCOFF               = 0x04
    SVOLT_CONTINUOUS     = 0x05
    BVOLT_CONTINUOUS     = 0x06
    SANDBVOLT_CONTINUOUS = 0x07

# ─────────────────────────────────────────
#  CLASSE INA219
# ─────────────────────────────────────────
class INA219:
    def __init__(self, i2c_bus=I2C_BUS, addr=I2C_ADDR):
        try:
            self.bus  = smbus.SMBus(i2c_bus)
            self.addr = addr
            self._cal_value   = 0
            self._current_lsb = 0
            self._power_lsb   = 0
            self.set_calibration_16V_5A()
            log.info(f"INA219 initialisé sur bus {i2c_bus}, adresse 0x{addr:02X}")
        except Exception as e:
            log.error(f"Erreur initialisation INA219 : {e}")
            raise

    def read(self, address):
        data = self.bus.read_i2c_block_data(self.addr, address, 2)
        return (data[0] * 256) + data[1]

    def write(self, address, data):
        temp = [(data & 0xFF00) >> 8, data & 0xFF]
        self.bus.write_i2c_block_data(self.addr, address, temp)

    def set_calibration_16V_5A(self):
        self._current_lsb = 0.1524
        self._cal_value   = 26868
        self._power_lsb   = 0.003048
        self.write(_REG_CALIBRATION, self._cal_value)

        self.bus_voltage_range    = BusVoltageRange.RANGE_16V
        self.gain                 = Gain.DIV_2_80MV
        self.bus_adc_resolution   = ADCResolution.ADCRES_12BIT_32S
        self.shunt_adc_resolution = ADCResolution.ADCRES_12BIT_32S
        self.mode                 = Mode.SANDBVOLT_CONTINUOUS

        config = (self.bus_voltage_range    << 13 |
                  self.gain                 << 11 |
                  self.bus_adc_resolution   <<  7 |
                  self.shunt_adc_resolution <<  3 |
                  self.mode)
        self.write(_REG_CONFIG, config)

    def getShuntVoltage_mV(self):
        value = self.read(_REG_SHUNTVOLT)
        if value > 32767:
            value -= 65536          # complément à deux 16 bits
        return value * 0.01

    def getBusVoltage_V(self):
        # Le décalage >> 3 élimine les bits OVF (0) et CNVR (1)
        return (self.read(_REG_BUSVOLT) >> 3) * 0.004

    def getCurrent_mA(self):
        value = self.read(_REG_CURRENT)
        if value > 32767:
            value -= 65536          # complément à deux 16 bits
        return value * self._current_lsb

    def getPower_W(self):
        value = self.read(_REG_POWER)
        if value > 32767:
            value -= 65536          # complément à deux 16 bits
        return value * self._power_lsb

# ─────────────────────────────────────────
#  FONCTIONS UTILITAIRES
# ─────────────────────────────────────────
def calc_percent(voltage):
    p = (voltage - VMIN) / (VMAX - VMIN) * 100
    return max(0.0, min(100.0, p))

def get_status(current_mA):
    if current_mA > 50:
        return "EN CHARGE    🔌"
    elif current_mA < -50:
        return "SUR BATTERIE 🔋"
    else:
        return "VEILLE       💤"

def battery_bar(percent, width=20):
    filled = int(width * percent / 100)
    bar    = "█" * filled + "░" * (width - filled)
    return f"[{bar}] {percent:5.1f}%"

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
                percent    = calc_percent(voltage)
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

