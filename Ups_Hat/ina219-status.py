#!/usr/bin/env python3
"""Affiche l'état INA219 sans journalisation, historique ni action système."""
import argparse
import os
import sys
import time

from ina219_common import INA219, battery_bar, calc_percent, get_status, load_config


def read_status(sensor, config):
    """Retourne une mesure formatée à partir d'un capteur compatible INA219."""
    voltage = sensor.getBusVoltage_V()
    shunt_mV = sensor.getShuntVoltage_mV()
    current_mA = sensor.getCurrent_mA()
    power = sensor.getPower_W()
    percent = calc_percent(voltage, config["vmin"], config["vmax"])
    status = get_status(current_mA)
    return (f"Tension     : {voltage:6.3f} V\n"
            f"Shunt       : {shunt_mV:6.3f} mV\n"
            f"Courant     : {current_mA / 1000:6.3f} A\n"
            f"Puissance   : {power:6.3f} W\n"
            f"Batterie    : {battery_bar(percent)}\n"
            f"État        : {status}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Affiche en direct l'état de la batterie INA219, sans log ni arrêt système.")
    parser.add_argument("--once", action="store_true",
                        help="effectue une seule lecture puis quitte")
    args = parser.parse_args(argv)
    config = load_config(os.environ.get(
        "ZEROMOBILEDAC_INA219_CONF", "/etc/zeromobiledac/ina219.conf"))

    try:
        sensor = INA219(config["i2c_bus"], config["i2c_addr"])
    except Exception as exc:
        print(f"Impossible de contacter l'INA219 : {exc}", file=sys.stderr)
        return 1

    try:
        first = True
        while True:
            try:
                output = read_status(sensor, config)
                if not first and not args.once:
                    print("\033[10A", end="")
                print("\033[2K" + "=" * 45)
                print("  📡 UPS HAT — État batterie")
                print("=" * 45)
                print(output)
                print("=" * 45)
                first = False
            except Exception as exc:
                print(f"Erreur de lecture INA219 : {exc}", file=sys.stderr)
                if args.once:
                    return 1
            if args.once:
                return 0
            time.sleep(config["refresh_sec"])
    except KeyboardInterrupt:
        print("\nLecture interrompue.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
