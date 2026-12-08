from machine import Pin, SPI
from utime import sleep
spi0Cs = Pin(17, mode=Pin.OUT, value=1)
rfidReset = Pin(20, mode=Pin.OUT, value=1)
spi0 = SPI(
    0,
    baudrate=1_000_000,
    polarity=0,
    phase=0,
    sck=Pin(18),
    mosi=Pin(19),
    miso=Pin(16),
)

def selfTest():
    #
    rfidReset.value(0)
    sleep(1)
    rfidReset.value(1)
    sleep(1)


def read_reg(reg):
    address = 0x80 | ((reg << 1) & 0x7E)
    spi0Cs.value(0)
    try:
        spi0.write(bytes([address]))
        return spi0.read(1, 0x00)[0]
    finally:
        spi0Cs.value(1)

def write_reg(reg, value):
    address = 0x80 | ((reg << 1) & 0x7E)
    spi0Cs.value(0)
    try:
        spi0.write(bytes([address]))
        return spi0.read(1, 0x00)[0]
    finally:
        spi0Cs.value(1)