#!/usr/bin/env python3
"""Patch UF2 binary to fix family_id for RP2350 boards.

After building for rp2350, the UF2 family_id is wrong (RP2040 ID instead of RP2350).
This patches the 4-byte family_id field at offset 0x24 in the 512-byte header.

Usage: python3 fix_uf2_family_id.py <path/to/firmware.uf2>
"""
import sys
import struct
from pathlib import Path

def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <path/to/firmware.uf2>")
        sys.exit(1)
    
    uf2_path = Path(sys.argv[1])
    data = bytearray(uf2_path.read_bytes())
    
    if len(data) < 36:
        print(f"Error: File too small ({len(data)} bytes)")
        sys.exit(1)
    
    # FamilyID starts at offset 36 (0x24), 4 bytes little-endian
    old_id = int.from_bytes(data[0x24:0x28], "little")
    # Official RP2350 Device Family ID
    NEW_ID = 0x00322F00
    
    data[0x24:0x28] = NEW_ID.to_bytes(4, "little")
    uf2_path.write_bytes(bytes(data))
    print(f"[uf2patch] {uf2_path.name}: family_id {old_id:#010x} -> 0x{NEW_ID:08x} (RP2350)")

if __name__ == "__main__":
    main()
