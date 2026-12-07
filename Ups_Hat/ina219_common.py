#!/usr/bin/env python3
"""Configuration et fonctions partagées par les outils INA219 ZeroMobileDAC."""
import configparser
import logging
import os

import smbus

CONFIG_FILE = os.environ.get("ZEROMOBILEDAC_INA219_CONF",
                            "/etc/zeromobiledac/ina219.conf")
_DEFAULTS = {
    "i2c_bus": 1, "i2c_addr": 0x43, "refresh_sec": 2,
    "vmin": 3.0, "vmax": 4.152, "alert_low": 15,
    "alert_critical": 5, "alert_hysteresis": 5, "shutdown_delay": 60,
    "log_file": "/var/log/zeromobiledac/ina219.log",
    "csv_file": "/var/lib/zeromobiledac/battery_log.csv",
}
log = logging.getLogger(__name__)


def _get_int(section, key, default):
    """Lit un entier en notations décimale ou hexadécimale."""
    raw = section.get(key)
    return default if raw is None else int(raw, 0)


def load_config(path=CONFIG_FILE):
    """Charge un INI en conservant les valeurs par défaut absentes."""
    cfg = dict(_DEFAULTS)
    parser = configparser.ConfigParser()
    if os.path.exists(path):
        parser.read(path)
        if parser.has_section("ina219"):
            section = parser["ina219"]
            for key in ("i2c_bus", "i2c_addr", "refresh_sec"):
                cfg[key] = _get_int(section, key, cfg[key])
        if parser.has_section("battery"):
            section = parser["battery"]
            for key in ("vmin", "vmax"):
                cfg[key] = section.getfloat(key, cfg[key])
            for key in ("alert_low", "alert_critical", "alert_hysteresis",
                        "shutdown_delay"):
                cfg[key] = _get_int(section, key, cfg[key])
        if parser.has_section("paths"):
            section = parser["paths"]
            for key in ("log_file", "csv_file"):
                cfg[key] = section.get(key, cfg[key])
    return cfg


_REG_CONFIG = 0x00
_REG_SHUNTVOLT = 0x01
_REG_BUSVOLT = 0x02
_REG_POWER = 0x03
_REG_CURRENT = 0x04
_REG_CALIBRATION = 0x05


class BusVoltageRange:
    RANGE_16V = 0x00
    RANGE_32V = 0x01


class Gain:
    DIV_1_40MV = 0x00
    DIV_2_80MV = 0x01
    DIV_4_160MV = 0x02
    DIV_8_320MV = 0x03


class ADCResolution:
    ADCRES_9BIT_1S = 0x00
    ADCRES_10BIT_1S = 0x01
    ADCRES_11BIT_1S = 0x02
    ADCRES_12BIT_1S = 0x03
    ADCRES_12BIT_2S = 0x09
    ADCRES_12BIT_4S = 0x0A
    ADCRES_12BIT_8S = 0x0B
    ADCRES_12BIT_16S = 0x0C
    ADCRES_12BIT_32S = 0x0D
    ADCRES_12BIT_64S = 0x0E
    ADCRES_12BIT_128S = 0x0F


class Mode:
    POWERDOWN = 0x00
    SVOLT_TRIGGERED = 0x01
    BVOLT_TRIGGERED = 0x02
    SANDBVOLT_TRIGGERED = 0x03
    ADCOFF = 0x04
    SVOLT_CONTINUOUS = 0x05
    BVOLT_CONTINUOUS = 0x06
    SANDBVOLT_CONTINUOUS = 0x07


class INA219:
    """Driver minimal INA219, configuré pour la mesure 16 V / 5 A."""
    def __init__(self, i2c_bus, addr):
        try:
            self.bus = smbus.SMBus(i2c_bus)
            self.addr = addr
            self._cal_value = 26868
            self._current_lsb = 0.1524
            self._power_lsb = 0.003048
            self.set_calibration_16V_5A()
            log.info("INA219 initialisé sur bus %s, adresse 0x%02X", i2c_bus, addr)
        except Exception as exc:
            log.error("Erreur initialisation INA219 : %s", exc)
            raise

    def read(self, address):
        data = self.bus.read_i2c_block_data(self.addr, address, 2)
        return data[0] * 256 + data[1]

    def write(self, address, data):
        self.bus.write_i2c_block_data(self.addr, address,
                                      [(data & 0xFF00) >> 8, data & 0xFF])

    def set_calibration_16V_5A(self):
        self.write(_REG_CALIBRATION, self._cal_value)
        self.bus_voltage_range = BusVoltageRange.RANGE_16V
        self.gain = Gain.DIV_2_80MV
        self.bus_adc_resolution = ADCResolution.ADCRES_12BIT_32S
        self.shunt_adc_resolution = ADCResolution.ADCRES_12BIT_32S
        self.mode = Mode.SANDBVOLT_CONTINUOUS
        config = (self.bus_voltage_range << 13 | self.gain << 11 |
                  self.bus_adc_resolution << 7 | self.shunt_adc_resolution << 3 |
                  self.mode)
        self.write(_REG_CONFIG, config)

    def getShuntVoltage_mV(self):
        value = self.read(_REG_SHUNTVOLT)
        if value > 32767:
            value -= 65536
        return value * 0.01

    def getBusVoltage_V(self):
        return (self.read(_REG_BUSVOLT) >> 3) * 0.004

    def getCurrent_mA(self):
        value = self.read(_REG_CURRENT)
        if value > 32767:
            value -= 65536
        return value * self._current_lsb

    def getPower_W(self):
        value = self.read(_REG_POWER)
        if value > 32767:
            value -= 65536
        return value * self._power_lsb


def calc_percent(voltage, vmin, vmax):
    """Convertit une tension en pourcentage borné entre 0 et 100."""
    percent = (voltage - vmin) / (vmax - vmin) * 100
    return max(0.0, min(100.0, percent))


def get_status(current_mA):
    if current_mA > 50:
        return "EN CHARGE    🔌"
    if current_mA < -50:
        return "SUR BATTERIE 🔋"
    return "VEILLE       💤"


def battery_bar(percent, width=20):
    filled = int(width * percent / 100)
    return f"[{('█' * filled) + ('░' * (width - filled))}] {percent:5.1f}%"
