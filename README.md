# Redox wireless: ZMK config

Firmware config for a split Redox (FalbaTech) with a nice!nano v2 in each half, running [ZMK](https://zmk.dev) v0.3.

The left half is the main one: it talks to the computer over USB or Bluetooth. The right half only talks to the left half.

## See the layout and test keys

Download the repo and open `viewer/keyboard.html` in a browser. It shows all four layers, lights up keys as you press them and counts the ones you have tested. It works offline.

After changing `config/redox.keymap`, run `python3 viewer/build.py` to update it. Edit `viewer/template.html`, not the generated page.

## Layers

| Layer | Hold |
| --- | --- |
| Lower | Right half, bottom row, 4th key from the right |
| Raise | The key next to the thumb cluster, on either half |
| Adjust | Left half, bottom row, 4th key from the left |

## Reset button

| Press | What happens |
| --- | --- |
| Once | Restarts that half. Nothing is erased. |
| Twice, quickly | Opens the bootloader: a USB drive called `NICENANO` appears. Press once to leave it. |

On the left half you can also hold Adjust and press `(` for the bootloader or `[` to restart.

## Bluetooth

Hold **Adjust** (left hand) and press a key on the right half:

| Key | Does |
| --- | --- |
| `Y` | Select profile 1 |
| `U` | Select profile 2 |
| `I` | Select profile 3 |
| `O` | Select profile 4 |
| `P` | Select profile 5 |
| `)` | Clear the pairing of the selected profile |
| `-` | Switch between USB and Bluetooth output |

`Y` is only for profile 1. For any other profile, press its own key instead. The keyboard stays on the profile you selected, so you only press one of these keys to change profile. `)` and pairing always act on the selected profile.

Each profile remembers one device, so five devices can be paired. Only the selected profile receives your typing, even if other devices also show the keyboard as connected.

**Pair a device**
1. Select a free profile with its key: Adjust + `Y` for profile 1, Adjust + `U` for profile 2, and so on.
2. On the device, open the Bluetooth settings and choose `Redox`.
3. If the USB cable is connected to a computer, typing goes to USB by default. Unplug it or press Adjust + `-`.

**Unpair a device**
1. Select its profile with its own key (`Y` only if it is on profile 1), then press Adjust + `)`.
2. On the device, remove or forget `Redox`.

Always do both. If only one side forgets the pairing, the keys no longer match and connecting fails.

**Pair again, or fix a device that will not connect:** unpair on both sides as above, then pair.

**Use a profile for a different device:** unpair the old device first. A paired profile does not accept a new one.

**Two systems on one computer (dual boot):** they normally share one Bluetooth adapter, so the keyboard sees them as the same device. While one system is paired, the keyboard refuses to pair with the other, even on a free profile. Options:
- Pair one system over Bluetooth and use the USB cable for the other.
- Use a separate USB Bluetooth adapter in one system. It counts as a different device, so give it its own profile.
- Share one pairing: copy the pairing key from one system to the other. Both then use the same profile. See below.

## Share one pairing between Windows and Linux (dual boot)

You need admin rights in both systems, and `Redox` must already have been paired in Linux once. The scripts are new: the Windows one has not been tested on a real machine yet.

**In Windows**
1. Remove any old `Redox` entry in the Bluetooth settings. Keep the one in Linux.
2. On the keyboard, select the profile Linux uses (Adjust + `Y` if it is profile 1), then press Adjust + `)` to clear it.
3. Pair `Redox` in Windows. Unplug the USB cable and check that typing works.
4. Open PowerShell with "Run as administrator" and run these lines:
   ```powershell
   cd "$env:USERPROFILE\Downloads"
   curl.exe -fLO https://raw.githubusercontent.com/benutzerball/zmk-config/master/tools/export-redox-key.ps1
   powershell -ExecutionPolicy Bypass -File .\export-redox-key.ps1
   ```
   This saves the key as `C:\redox-key.txt`.
5. Choose **Restart**, not Shut down, so Windows releases its drive properly.

**In Linux**
1. Open the Windows drive in the file manager. If BitLocker blocks it, move the key file with a USB stick instead.
2. In a terminal, run these lines with the real path to the key file:
   ```sh
   curl -fLO https://raw.githubusercontent.com/benutzerball/zmk-config/master/tools/import-redox-key.py
   sudo python3 import-redox-key.py "/run/media/$USER/DRIVE/redox-key.txt"
   ```
   It backs up the old entry in `/root` and restarts Bluetooth, so other Bluetooth devices drop for a moment.
3. When the keyboard connects, delete `redox-key.txt`.

The key file is secret: someone nearby who has it could read your typing. Do not upload, email or commit it.

If either system pairs again, repeat all steps. If the import finds no matching entry, the two systems use different Bluetooth addresses, and nothing is changed.

## Change the keymap

1. Edit `config/redox.keymap` and push.
2. GitHub Actions builds the firmware and publishes it under Releases as `firmware-<commit>`.
3. Flash `redox_left`. The keymap lives in the left half, so the right half can stay as it is.

After changing `config/redox.conf` or the ZMK version, flash both halves.

## Flash a half

1. Connect that half over USB and double-tap its reset button.
2. Copy the matching `.uf2` file to the `NICENANO` drive.
3. The drive disappears and the half restarts. An error about the drive being removed is normal at this point.

Normal flashing keeps your Bluetooth pairings.

## Clean flash

Do this if the halves stop finding each other, or to wipe everything. It erases all pairings.

1. Flash `settings_reset` to **both** halves.
2. Flash `redox_left` to the left half and `redox_right` to the right half.
3. Press reset once on both halves at about the same time so they find each other.
4. Forget `Redox` on every device and pair again.

## ZMK version

ZMK is pinned to `v0.3` in `config/west.yml` and `.github/workflows/build.yml`. ZMK `main` has renamed the `nice_nano_v2` board, so moving to it also needs changes in `build.yaml`.
