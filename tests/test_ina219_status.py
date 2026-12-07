"""Tests de non-régression pour le code partagé INA219 et son affichage."""
import importlib.util
import os
import pathlib
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch


ROOT = pathlib.Path(__file__).resolve().parents[1]
COMMON_PATH = ROOT / "Ups_Hat" / "ina219_common.py"


class Ina219CommonTests(unittest.TestCase):
    def test_calc_percent_uses_explicit_voltage_bounds(self):
        fake_smbus = types.ModuleType("smbus")
        fake_smbus.SMBus = object
        previous = sys.modules.get("smbus")
        sys.modules["smbus"] = fake_smbus
        try:
            spec = importlib.util.spec_from_file_location("ina219_common", COMMON_PATH)
            common = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(common)
            self.assertEqual(common.calc_percent(3.576, 3.0, 4.152), 50.0)
            self.assertEqual(common.get_status(51), "EN CHARGE    🔌")
            self.assertEqual(common.get_status(-51), "SUR BATTERIE 🔋")
            self.assertEqual(common.get_status(0), "VEILLE       💤")
            self.assertEqual(common.battery_bar(50, width=4), "[██░░]  50.0%")
        finally:
            if previous is None:
                sys.modules.pop("smbus", None)
            else:
                sys.modules["smbus"] = previous


class Ina219StatusCliTests(unittest.TestCase):
    def test_once_prints_live_reading_without_side_effects(self):
        fake_smbus = types.ModuleType("smbus")
        previous = sys.modules.get("smbus")
        with tempfile.TemporaryDirectory() as temp_dir:
            self._run_once_with_fake_bus(fake_smbus, temp_dir, previous)

    def _run_once_with_fake_bus(self, fake_smbus, temp_dir, previous):
        reads = []
        writes = []

        class FakeBus:
            registers = {1: [0, 200], 2: [27, 240], 3: [0, 6], 4: [0, 0]}

            def read_i2c_block_data(self, addr, register, length):
                reads.append(register)
                return self.registers[register]

            def write_i2c_block_data(self, addr, register, data):
                writes.append((register, data))

        fake_smbus.SMBus = lambda bus: FakeBus()
        sys.modules["smbus"] = fake_smbus
        added_path = str(ROOT / "Ups_Hat")
        sys.path.insert(0, added_path)
        try:
            path = ROOT / "Ups_Hat" / "ina219-status.py"
            spec = importlib.util.spec_from_file_location("ina219_status", path)
            status = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(status)

            output = StringIO()
            with (patch.object(status, "load_config", return_value={
                    "vmin": 3.0, "vmax": 4.152, "i2c_bus": 1,
                    "i2c_addr": 0x43, "refresh_sec": 2,
                    "csv_file": os.path.join(temp_dir, "battery.csv"),
                    "log_file": os.path.join(temp_dir, "ina219.log")}),
                  redirect_stdout(output)):
                self.assertEqual(status.main(["--once"]), 0)

            self.assertIn("  3.576 V", output.getvalue())
            self.assertIn("50.0%", output.getvalue())
            self.assertIn("VEILLE", output.getvalue())
            self.assertEqual(writes, [(5, [104, 244]), (0, [14, 239])])
            self.assertEqual(reads, [2, 1, 4, 3])
            self.assertFalse(pathlib.Path(os.path.join(temp_dir, "battery.csv")).exists())
            self.assertFalse(pathlib.Path(os.path.join(temp_dir, "ina219.log")).exists())
        finally:
            sys.path.remove(added_path)
            if previous is None:
                sys.modules.pop("smbus", None)
            else:
                sys.modules["smbus"] = previous


if __name__ == "__main__":
    unittest.main()
