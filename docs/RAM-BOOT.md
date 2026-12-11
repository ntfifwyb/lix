# RAM boot of Orchard's hardware-check

Boots Linux from RAM on the iPhone X to check the screen, touch and Wi-Fi. Nothing is
installed; the image never mounts the phone's storage and sets it read-only.

**Status (2026-12-11): image built, not booted yet.** No result for screen, touch or Wi-Fi.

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
