# A32X Pause-Key Fix

A small patch that removes FlightSimLabs A32X's hardcoded "P" hotkey.

## Overview

`FSL_A32XX.dll` registers a private, undocumented keyboard hotkey (`A320X.MSFS Keyboard.Pause Toggle`, used for the "Pause at Top of Descent" feature) hardcoded to the **P** key. This has nothing to do with MSFS's own Pause Toggle command, which defaults to the dedicated Pause key, not P — FSLabs just grabbed a letter key for their own control.

Pressing P fires the A321's own handler, which is wired directly into `FSLSounds.dll`'s pause/mute API (`FSLSetPaused` / `FSLMuteAllSounds`). The result: pressing P mutes audio and produces active-pause-like behavior, regardless of what the user actually has P bound to — and only on this aircraft, since no other FSLabs module defines the hook.

## Patch Details

The default-key value is stored as a short inline C-string in a fixed 8-byte slot immediately before the `"A320X.MSFS Keyboard.Pause Toggle"` label string:

```
50 00 00 00 00 00 00 00   ->   00 00 00 00 00 00 00 00
"P\0\0\0\0\0\0\0"                (empty)
```

The script locates this slot by searching for the label string and reading the 8 bytes before it. It patches only when exactly one match is found.

This zeroes the default binding out entirely rather than substituting a different key. Traced into `FSLEvents.dll`'s `RegisterEvent` (what this control's registration eventually calls), an empty key string is an explicitly-handled case — it's checked and the keybind attach step is simply skipped, with the event still registering successfully. So the underlying "Pause at Top of Descent" feature keeps working; nothing just captures P by default anymore. The control still exists and can be bound to a key of your choosing in MSFS's own Controls options if you want one.

See [ANALYSIS.md](ANALYSIS.md) for the full technical writeup (root cause, call-chain trace, and disassembly evidence for why the empty key is safe).

## Usage

Close MSFS, then run:

```
python patch_a32x_pausekey.py "C:\FlightSimLabs\fsl-common\FSLabs\SimObjects\Airplanes\FSLabs A32X\FSL_A32XX.dll"
```

A `.bak` file is created on first run. Restoring it reverts the change.

After FSLabs updates, rerun the script; it will either apply the patch again or report that the pattern no longer matches.

## Notes

This repository contains only the patcher and documentation. No FSLabs files are included.
