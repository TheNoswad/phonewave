#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Wrap a raw AR6004 firmware image for mainline ath6kl.

  mkfw-ath6kl.py FW_RAM_BIN FW_4_BIN VERSION CAPS

Amazon ships the AR6004's firmware as a raw RAM image (fw.ram.bin). Mainline
ath6kl loads it as "API 1", which carries no capabilities, and then it maps
voice and video data, EAPOL frames among them, to a USB pipe this firmware
does not serve. The fw-N.bin container ("QCA-ATH6KL" followed by
type-length-value elements) states the version and the capabilities, so
the same image works unchanged.

VERSION is the firmware's version string, CAPS a comma-separated list of
capability bits from ath6kl's enum ath6kl_fw_capability. thor's firmware
(3.5.0.574) needs:

  16  map-lp-endpoint   all data on the low-priority pipe, as the stock
                        driver sends it; without it the 4-way handshake
                        never completes
  17  ratetable-mcs15   the firmware reports HT rates above MCS 7; without
                        it ath6kl warns on every statistics event

  mkfw-ath6kl.py fw.ram.bin fw-4.bin 3.5.0.574 16,17
"""
import struct
import sys

MAGIC = b"QCA-ATH6KL\0"
IE_FW_VERSION = 0
IE_FW_IMAGE = 3
IE_CAPABILITIES = 6


def ie(kind, data):
    return struct.pack("<II", kind, len(data)) + data


def main(argv):
    if len(argv) != 5:
        sys.exit("usage: mkfw-ath6kl.py FW_RAM_BIN FW_4_BIN VERSION CAPS")
    src, dst, version, caps_arg = argv[1:]
    caps = sorted({int(c) for c in caps_arg.split(",") if c})
    if not caps or min(caps) < 0 or max(caps) > 255:
        sys.exit("mkfw-ath6kl.py: capability bits must be 0..255")
    with open(src, "rb") as f:
        image = f.read()
    if image.startswith(MAGIC):
        sys.exit(f"mkfw-ath6kl.py: {src} is already a fw-N.bin container")
    bits = bytearray(max(caps) // 8 + 1)
    for c in caps:
        bits[c // 8] |= 1 << (c % 8)
    out = (MAGIC + ie(IE_FW_VERSION, version.encode()) +
           ie(IE_CAPABILITIES, bytes(bits)) + ie(IE_FW_IMAGE, image))
    with open(dst, "wb") as f:
        f.write(out)
    print(f"{dst}: {len(out)} bytes, capabilities {','.join(map(str, caps))}")


if __name__ == "__main__":
    main(sys.argv)
