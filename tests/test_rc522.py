import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


class FakePin:
    OUT = 1

    def __init__(self, pin, mode=None, value=None):
        self.pin = pin
        self.mode = mode
        self.initial_value = value
        self.values = []

    def value(self, value):
        self.values.append(value)


class FakeSPI:
    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs
        self.writes = []
        self.reads = []

    def write(self, data):
        self.writes.append(data)

    def read(self, size, write=0):
        self.reads.append((size, write))
        return b"\x5a" * size


class RC522Tests(unittest.TestCase):
    def setUp(self):
        self.pins = []
        self.spi_instances = []
        self.sleep_calls = []

        class RecordingPin(FakePin):
            def __init__(pin_self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.pins.append(pin_self)

        class RecordingSPI(FakeSPI):
            def __init__(spi_self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.spi_instances.append(spi_self)

        machine = types.ModuleType("machine")
        machine.Pin = RecordingPin
        machine.SPI = RecordingSPI
        utime = types.ModuleType("utime")
        utime.sleep = self.sleep_calls.append

        spec = importlib.util.spec_from_file_location("rc522_under_test", ROOT / "rc522.py")
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"machine": machine, "utime": utime}):
            spec.loader.exec_module(module)
        self.rc522 = module

    def test_hardware_is_initialized(self):
        self.assertEqual(self.rc522.spi0Cs.pin, 17)
        self.assertEqual(self.rc522.spi0Cs.mode, FakePin.OUT)
        self.assertEqual(self.rc522.spi0Cs.initial_value, 1)
        self.assertEqual(self.rc522.rfidReset.pin, 20)
        self.assertEqual(self.spi_instances[0].args, (0,))
        self.assertEqual(
            self.spi_instances[0].kwargs,
            {
                "baudrate": 1_000_000,
                "polarity": 0,
                "phase": 0,
                "sck": self.pins[2],
                "mosi": self.pins[3],
                "miso": self.pins[4],
            },
        )

    def test_self_test_resets_the_reader(self):
        self.rc522.selfTest()

        self.assertEqual(self.rc522.rfidReset.values, [0, 1])
        self.assertEqual(self.sleep_calls, [1, 1])

    def test_read_reg_sends_read_address_and_releases_chip_select(self):
        result = self.rc522.read_reg(0x37)

        self.assertEqual(result, 0x5A)
        self.assertEqual(self.rc522.spi0.writes, [bytes([0xEE])])
        self.assertEqual(self.rc522.spi0.reads, [(1, 0)])
        self.assertEqual(self.rc522.spi0Cs.values, [0, 1])

    def test_write_reg_sends_address_and_reads_response(self):
        result = self.rc522.write_reg(0x02, 0xAB)

        self.assertEqual(result, 0x5A)
        self.assertEqual(self.rc522.spi0.writes, [bytes([0x84])])
        self.assertEqual(self.rc522.spi0.reads, [(1, 0)])
        self.assertEqual(self.rc522.spi0Cs.values, [0, 1])

    def test_read_reg_releases_chip_select_when_spi_read_fails(self):
        def fail_read(size, write=0):
            raise OSError("SPI read failed")

        self.rc522.spi0.read = fail_read

        with self.assertRaises(OSError):
            self.rc522.read_reg(0x37)

        self.assertEqual(self.rc522.spi0Cs.values, [0, 1])


if __name__ == "__main__":
    unittest.main()
