# RAM boot of Orchard's hardware-check

Boots Linux from RAM on the iPhone X to check the screen, touch and Wi-Fi. Nothing is
installed; the image never mounts the phone's storage and sets it read-only.

**Status (2026-12-11): booted on this phone. Screen and Wi-Fi work; touch works
with our driver patch, loaded by hand after the boot.** See
[Results](#results-2026-12-11).

## Pinned versions

Kept on the ThinkCentre in `~/.local/share/lix/`:

| What | Version | Where |
| --- | --- | --- |
| Orchard tools | v0.4.13 | `tools-0.4.13/orchard` |
| Recipes and board data | `dev-20261211.1210` (`5298a06f`) | `orchard-dev-20261211.1210/` |
| Kernel | the one published with that dev build | `rel-dev-20261211.1210/kernel-apple-16k/kernel` |

Checksums and GitHub attestations of the tool, kernel archive, m1n1 and Pongo were
verified. The dev build is used because v0.3.24 lacks later iPhone X touch start-up fixes.

## Build (done)

Without `--kernel-dir`, the tool finds that the published kernel doesn't match the recipes'
key and compiles one, which needs Podman. Passing the published kernel avoids that.

```sh
L=~/.local/share/lix; export PATH=$L/tools-0.4.13:$PATH
cd $L/orchard-dev-20261211.1210/examples/hardware-check
$L/orchard-dev-20261211.1210/bin/orchard build --device d22 \
    --kernel-dir $L/rel-dev-20261211.1210/kernel-apple-16k/kernel .
```

## Boot

1. Once per computer, the user runs `~/.local/share/lix/tools-0.4.13/orchard setup usb`. It
   writes `/etc/udev/rules.d/70-orchard-installer.rules`.
2. With the `PATH` and directory above, start the wait in the background:
   `$L/orchard-dev-20261211.1210/bin/orchard run . --no-build --device d22 --palera1n --wait 3600 --timeout 420`
3. DFU, with a USB-A cable straight into the computer: press volume up, then volume down;
   hold the side button until the screen is black; hold volume down as well for 5 s;
   release the side button and hold volume down for 10 s. The screen stays black.

About half the attempts are reported to fall back to iOS: retry. If the exploit never gets
in, try `--busy-cpu`.

## Checks

With the same `bin/orchard`: `orchard exec -- hardware-check`, then `hardware-check touch`
while the user drags a finger. The report is `/run/hardware-check.txt`. Touch log:
`dmesg | grep -iE 'hidspi|multitouch|spi0'`; compare with omarchy-a#388 and orchard#404.

The image has no Wi-Fi password, so it tests firmware load and scan, not association.
Orchard's README for this example says how to add one; never commit it. Logs hold the
phone's identifiers: redact them first.

## Results (2026-12-11)

Booted on the first attempt by the palera1n route, 18.5 s of device work. Kernel
`7.3.0-rc1-orchard-apple-16k`.

| Part | Result |
| --- | --- |
| Screen | Works: the owner reads the console on it; the backlight changes |
| Touch | **Fails with the published driver;** works with [our patch](#touch-cause-found-2026-12-11) |
| Wi-Fi | Firmware loads, scan finds 11 networks; joining one not tested |
| Bluetooth | Controller starts, no errors; pairing not tested |
| Battery, motion, storage reads | Pass |
| Charging | Battery reports charging at about 0.6 A from the computer's USB port |

### Touch

```
apple-hidspi-ts spi0.0: no apple,luna-shape-graffix-calibration; using the firmware's default
apple-hidspi-ts spi0.0: firmware loaded in 1534 ms (try 1)
apple-hidspi-ts spi0.0: packet CRC mismatch: 1f 01 48 79 79 79 79 79   (10 times, again every 5 s)
apple-hidspi-ts spi0.0: no boot message from the firmware
apple-hidspi-ts spi0.0: no surface descriptor; using defaults
```

- Same failure as the other D22 (omarchy-a#388) and two D221 units (orchard#404). On
  orchard#404 the maintainer suspected the start-up order, but this kernel has the reworked
  start-up and still fails.
- It is deterministic: all 530 bad packets in the log are identical, over the boot and three
  driver restarts.
- The interrupt line keeps firing (about 430 a second) with nobody touching the screen.
- Not the firmware variant: the phone asks for `C1R1FC0,2`, the one that works on the tested
  D221; that one, `C1R1FC0,1` and `C1R1FC0,2-W3` all fail the same way.
- The screen has probably been replaced, more than once (the owner's recollection), and touch
  works in iOS. One failing D221 also has a replacement screen. That is a lead, not a cause.

### Touch: cause found (2026-12-11)

The touch controller hands out its reports only when the host sends a valid empty packet while
it reads: padding `ef be ad de`, flags `0x80`, zeros, CRC. The driver sends constant `0x00`,
which the controller answers with its bootloader's words (`1f 01 48 79`).

| Host sends while reading | Answer with a finger on the screen |
| --- | --- |
| `0x00` (the driver) | bootloader words, no events |
| `0xff` (as on the iPhone XR and 11) | empty packets: 2 runs, about 800 reads |
| A valid empty packet | touch reports, about 120 a second: 3 runs, 3,868 reports |

- Measured from userspace (spidev), the owner pressing corners and dragging. The reports are
  the format the driver already reads (`0x44`). Scaled as the driver does, the corners land at
  about (83, 115), (1033, 139), (1049, 2363) and (114, 2352) on 1125 x 2436: the right way up.
- The answers to constant bytes and a write's `ac 27 68 d5` acknowledge come without a firmware
  load too, so they don't show that the firmware runs.
- The controller is probably not Apple's: it acknowledges packets with wrong checksums, every
  register read returns `0x206`, and written memory doesn't read back. No phone with an
  original screen was compared, so whether the change suits those is untested.
- It never sends the boot message or the surface descriptor, so the driver waits a second and
  uses its default sizes.

The fix is `patches/touch-idle-packet.patch`, against Orchard's kernel `6f022a996`; merged
upstream as OrchardLinux/linux#408, in Orchard's dev builds since `dev-20261213.1053`. Built as a
module with clang 19.1.7 and the published config, it loads on the phone with no interrupt
storm. Finger test with it: four corner presses and one drag gave exactly five touches, each
released, none lost, at (101, 67), (1050, 103), (994, 2334), (61, 2334) and down the middle.
Not tested: several fingers at once, sleep and wake.

The probe, its scripts, the modules and notes are in `~/.local/share/lix/touch-fix/` on the
ThinkCentre: `build.sh` builds the module, `ko2.sh` loads it and records events, `setup.sh`
hands the controller to the probe.

Restart the driver without rebooting, as root on the phone: write `spi0.0` to `unbind`, then
`bind`, in `/sys/bus/spi/drivers/apple-hidspi-ts/`. Firmware in `/lib/firmware/apple` can be
swapped between the two. Raw logs, not redacted: `~/.local/share/lix/logs/2026-12-11/` on the
ThinkCentre.
