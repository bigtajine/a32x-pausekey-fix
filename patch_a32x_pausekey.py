#!/usr/bin/env python3
# Rebinds FSLabs A32X's private "Pause Toggle" hotkey from P to PAUSE.
#
# FSL_A32XX.dll registers its own custom input event
# ("A320X.MSFS Keyboard.Pause Toggle", used for the Pause-at-Top-of-Descent
# feature) with a hardcoded default key of "P". This has nothing to do with
# MSFS's own Pause Toggle bind (which defaults to the dedicated Pause key,
# not P) - FSLabs simply grabbed P as a private, undocumented hotkey for
# this feature. Pressing P fires the A321's own handler (wired into
# FSLSounds.dll's FSLSetPaused/FSLMuteAllSounds), causing audio to mute /
# the sim to behave like it's in an active pause, regardless of whatever
# the user actually has P bound to.
#
# The default-key value is stored as a short inline C-string in an 8-byte
# slot immediately before the "A320X.MSFS Keyboard.Pause Toggle" label
# string in .rdata:
#
#     50 00 00 00 00 00 00 00   "P\0\0\0\0\0\0\0"
#     "A320X.MSFS Keyboard.Pause Toggle\0"
#
# This patch overwrites that slot with "PAUSE\0" (the VK_PAUSE key name),
# rebinding the aircraft's private hotkey off of the arbitrary P key and
# onto the actual Pause key it's semantically tied to. Nothing else in the
# DLL is touched.
#
# Usage: python patch_a32x_pausekey.py <path to FSL_A32XX.dll>
# Close MSFS first. Original is backed up to FSL_A32XX.dll.bak.
import shutil
import sys
from pathlib import Path

LABEL = b"A320X.MSFS Keyboard.Pause Toggle\x00"
SLOT_SIZE = 8
OLD_KEY = b"P\x00\x00\x00\x00\x00\x00\x00"
NEW_KEY = b"PAUSE\x00\x00\x00"  # 6 bytes + 2 padding = 8, still NUL-terminated

assert len(OLD_KEY) == SLOT_SIZE
assert len(NEW_KEY) == SLOT_SIZE


def find_targets(data: bytes):
    hits = []
    done = []
    start = 0
    while True:
        idx = data.find(LABEL, start)
        if idx == -1:
            break
        slot = data[idx - SLOT_SIZE:idx]
        if slot == OLD_KEY:
            hits.append(idx - SLOT_SIZE)
        elif slot == NEW_KEY:
            done.append(idx - SLOT_SIZE)
        start = idx + 1
    return hits, done


def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <path to FSL_A32XX.dll>")
        sys.exit(1)

    dll_path = Path(sys.argv[1])
    if not dll_path.is_file():
        print(f"[!] File not found: {dll_path}")
        sys.exit(1)

    data = bytearray(dll_path.read_bytes())
    hits, done = find_targets(bytes(data))

    if not hits and done:
        print("[=] Already patched. Nothing to do.")
        return
    if not hits:
        print("[!] Couldn't find the Pause Toggle key-binding pattern.")
        print("    This build likely stores the default key differently - it")
        print("    needs a fresh look in a disassembler before it can be patched.")
        sys.exit(2)
    if len(hits) > 1:
        print(f"[!] Found {len(hits)} matches at {[hex(h) for h in hits]}.")
        print("    Too ambiguous to patch safely; aborting.")
        sys.exit(3)

    pos = hits[0]
    print(f"[i] Pause Toggle default-key slot at file offset {pos:#x}")
    print(f"    {OLD_KEY.hex()} -> {NEW_KEY.hex()}  ('P' -> 'PAUSE')")

    backup_path = dll_path.with_suffix(dll_path.suffix + ".bak")
    if not backup_path.exists():
        shutil.copy2(dll_path, backup_path)
        print(f"[i] Backup written to {backup_path}")
    else:
        print(f"[i] Backup already exists at {backup_path} (not overwritten)")

    data[pos:pos + SLOT_SIZE] = NEW_KEY
    dll_path.write_bytes(data)
    print(f"[+] Patched {dll_path}")


if __name__ == "__main__":
    main()
