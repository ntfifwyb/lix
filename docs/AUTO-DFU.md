# DFU at power-on, with no buttons

Research for the owner's go/no-go (2026-12-13). Nothing here has been written to the phone.

**Status: on hold, before the write** (owner's decision, 2026-12-13). The approval was for the
one-byte write only if the phone charges in DFU, and that can't be checked: DFU on this phone
lasts 50 s ([below](#dfu-lasts-50-seconds)).

**Goal:** the phone lands in DFU by itself whenever it powers on, so a computer it's plugged
into can run the exploit and start Linux with no button steps (and retry by itself when
checkm8 misses).

**Idea:** the boot ROM falls back to DFU when it can't load the first stage it boots from
storage. Make that stage unreadable, in a way that one write undoes.

## Where the first stage lives on this phone

Read over root SSH on the installed lix (read-only), 2026-12-13. The SSD (`APPLE SSD
AP0064L`) has eight namespaces; Linux sees each as a disk, with 4 KiB blocks:

| Disk | Size | First bytes | What it is |
| --- | --- | --- | --- |
| `nvme0n1` | 64 GB | GPT | iOS (APFS) and lix |
| `nvme0n2` | 16 MiB | `IMG4` / `IM4P` `illb` `iBoot-8422.142.2.700.1` | boot firmware, below |
| `nvme0n3` | 128 KiB | `gfCS` | SysCfg (serial numbers, calibration) |
| `nvme0n4` | 8 KiB | `iPCB` | not identified |
| `nvme0n5` | 8 KiB | `nvram`, `common`, `backlight-level=` | NVRAM |
| `nvme0n6` | 4 KiB | `ecaF` | effaceable storage (`Face`) |
| `nvme0n7` | 1 MiB | `PEEP` | not identified |
| `nvme0n8` | 3 MiB | random bytes | not identified (encrypted) |

`nvme0n2` holds a row of IMG4 files from offset 0, then zeros from `0x4e1000`:

| Offset | Tag | Version | Size (bytes) |
| --- | --- | --- | --- |
| `0x0` | `illb` | iBoot-8422.142.2.700.1 | 1,118,144 |
| `0x110fc0` | `logo` | EmbeddedImages-141.100.1 | 20,720 |
| `0x1160b0` | `liqd` | EmbeddedImages-141.100.1 | 980,121 |
| `0x205549` … `0x267da4` | `bat1`, `dtre`, `glyP`, `bat0`, `chg0`, `batF`, `chg1` | battery and charging images, iBoot's device tree (EmbeddedDeviceTrees-7153.140.37.700.1) | |
| `0x27f72f` | `recm` | EmbeddedImages-141.100.1 | 752,678 |
| `0x337355` | `sepi` | Secure Enclave firmware | 1,413,430 |
| `0x49048b` | `ibic` | 1 | 234,672 |

So **iBoot is the `illb` image at the start of `nvme0n2`**: from the A10 on, the boot ROM
loads iBoot directly, with no separate LLB stage
([Apple](https://support.apple.com/guide/security/boot-process-for-iphone-and-ipad-devices-secb3000f149/web):
the LLB stage exists "for devices with an A9 or earlier"; [Wikipedia, iBoot](https://en.wikipedia.org/wiki/IBoot):
"on iPhones and iPads with A10 or later processors … the boot ROM loads iBoot", stored "on
NAND flash or internal SSD"). The image keeps the old `illb` tag; its size and version are
a full iBoot's, and there is no `ibot` image and no second copy in the namespace. Its
signature block (`IM4M`, which holds the phone's ECID) is at its end, at `0x10f2a3`; the
first 4 KiB block holds only the IMG4 header and the start of the payload.

## Does the A11 boot ROM fall to DFU?

**Very likely yes; not confirmed for the A11 by Apple.** The evidence:

- Apple lists the cases: "Boot ROM can't load LLB (older devices)" → DFU; "LLB or iBoot" →
  Recovery mode ([Apple](https://support.apple.com/guide/security/boot-process-for-iphone-and-ipad-devices-secb3000f149/web)).
  On the A11 the boot ROM's image *is* iBoot, so "LLB or iBoot can't load the next stage →
  Recovery" covers a missing kernel (which is what Orchard reports with iOS removed: the
  device "stops in recovery mode", `docs/remove-ios.md`), while the boot ROM failing to
  load its own image is the first case. Apple doesn't write that case out for newer chips.
- Wikipedia: "If iBoot fails to load or fails to verify iOS … the bootloader jumps to
  device firmware update (DFU) mode" ([iBoot](https://en.wikipedia.org/wiki/IBoot)); its
  wording mixes the two cases above, so it's weak support.
- The boot ROM's DFU loop re-enters DFU whenever the image it was given can't be parsed:
  "if parsing of the image fails bootrom reenters dfu" (`apollo.txt`, quoted in
  [the checkm8 analysis](https://habr.com/en/articles/472762/), reversed from an A10).
  Same code path, image from USB instead of storage.
- Repair shops describe a phone that shows only DFU as "the CPU is alive but cannot find an
  operating system to load", where "the phone drops into DFU automatically as a fallback
  state" ([Rossmann Group](https://rossmanngroup.com/services/iphone-data-recovery/nand-failure),
  a vendor page; models not named).

Only the phone can confirm it: the test below.

## The step, and its undo

Precondition: lix booted, root SSH over the cable, the owner's OK. Lix can still be started
the usual way afterwards, since button DFU is checked by the boot ROM before it reads storage.

1. Back up the first block on the phone and on the ThinkCentre (it's Apple's firmware: never
   in the repo). The whole namespace is already saved on the ThinkCentre
   (`~/.local/share/lix/private/firmware-backup/`, 2026-12-13, not in the repo: its `IM4M`
   holds the ECID).

   ```sh
   dd if=/dev/nvme0n2 of=/root/nvme0n2-block0.bin bs=4096 count=1
   sha256sum /root/nvme0n2-block0.bin
   ```

2. Break the IMG4 magic: one byte, `I` of `IMG4` at offset 7, becomes `0x00`. The boot ROM's
   DER parser rejects the image before it checks a signature.

   ```sh
   printf '\000' | dd of=/dev/nvme0n2 bs=1 seek=7 count=1 conv=notrunc,fsync
   dd if=/dev/nvme0n2 bs=16 count=1 2>/dev/null | hexdump -C   # 30 83 11 0f bb 16 04 00 4d 47 34 …
   ```

   If the SSD refuses the write (an I/O error), stop: nothing changed.
3. Test: `poweroff`, then press the side button with the cable in. Expected: black screen and
   `05ac:1227` (DFU) on the ThinkCentre (`lsusb`). Then `scripts/boot-phone` with no button
   steps.
4. **Undo** (from lix, started by button DFU if needed):

   ```sh
   dd if=/root/nvme0n2-block0.bin of=/dev/nvme0n2 bs=4096 count=1 conv=notrunc,fsync
   dd if=/dev/nvme0n2 bs=4096 count=1 | sha256sum   # must match step 1
   ```

   Last resort: a DFU restore (Finder or `idevicerestore`) writes iBoot again, and erases
   the phone, lix included.

## Risks

- **A wrong write elsewhere.** On the installed lix every namespace is writable at the
  block layer (`blockdev --getro` prints `0` for all eight); the storage fence exists only
  in Orchard's RAM sessions. A typo against `nvme0n3` (SysCfg) or `nvme0n5` (NVRAM) is the
  one unrecoverable outcome: a DFU restore doesn't bring them back. The step writes one byte
  at a fixed offset of `nvme0n2`; type it from this page.
- **checkm8 from a boot-failure DFU.** The boot ROM will have tried storage before DFU, so
  its heap differs from a button DFU's, and checkm8 depends on heap layout. A report on a
  later boot-ROM exploit (A12/A13) says a DFU entered through a corrupted first stage
  "leaves the USB stack in a state the exploit cannot use"
  ([usbliter8 analysis](https://www.amcrypto.jp/security/usbliter8_Analysis.html)). If
  checkm8 never gets in this way, button DFU still works: launch as today and undo.
- **Charging while off.** The charging screens and the charge setup are iBoot's (`bat0`,
  `chg0`… above). With iBoot broken, an idle phone would most likely loop: 50 s in DFU, a
  reboot, the failed load, DFU again. On the ThinkCentre that's fine: a udev rule starts lix
  within the 50 s, and lix charges (0.6 A). The risk is a phone run flat away from it and then
  plugged into a plain charger. Held by the boot ROM and Pongo for an hour on the ThinkCentre's
  port, the phone lost charge ([below](#no-charge-under-pongo)), so the loop most likely
  doesn't charge either. Then only a DFU restore, which erases the phone, brings it back: keep
  it charged, or plug it into the ThinkCentre before it runs flat.
- **No iOS and no recovery mode while it's broken.** iOS can't start (it's to be deleted
  anyway, `docs/DECISIONS.md`); Finder still sees the phone in DFU.
- **Unknown write behaviour of the SSD.** The controller might refuse writes outside the
  first namespace; the dd then fails and nothing changes.
- The Secure Enclave firmware (`sepi`) shares the namespace; the step doesn't touch it.

## DFU lasts 50 seconds

Tested 2026-12-13, iOS and iBoot intact, on the ThinkCentre's cable, the phone entered with
the buttons and then left alone. Times from the ThinkCentre's kernel log:

| Run | Host | Entered DFU | Left DFU | In DFU |
| --- | --- | --- | --- | --- |
| 1 | nothing sent | 17:55:44 | 17:56:33 | 49 s |
| 2 | nothing sent | 17:59:55 | 18:00:45 | 50 s |
| 3 | `scripts/dfu-time`: `DFU_GETSTATUS` every 5 s | 18:06:27 | 18:07:17 | 50 s |

Each time the phone dropped off USB and booted iOS about 20 s later. Nothing on the
ThinkCentre touched it in runs 1 and 2 (the Orchard udev rule only sets permissions). In run 3
it answered status 0, state 2 (`dfuIDLE`) to the last request, so the status requests don't
reset the limit. So the planned check, an hour in button DFU on the charger with the battery
read before and after, can't run: no DFU lasts that long, and the battery can't be read from
DFU.

## No charge under Pongo

Tested 2026-12-15 instead: checkm8 into palera1n's stock PongoOS shell, which boots nothing
and outlasts the 50 s, on the ThinkCentre's USB-A port (`scripts/pongo-hold`). The battery
was read in lix (`/sys/class/power_supply/macsmc-battery`) just before `poweroff` and just
after the next start:

| Time | Phone | capacity | charge_now |
| --- | --- | --- | --- |
| 20:49:40 | in lix, then `poweroff` | 78 % | 2207 mAh |
| 20:54:05 | Pongo (`05ac:4141`) from the second DFU try | | |
| 21:54:07 | still in Pongo, checked every 30 s | | |
| 22:09:25 | in lix again, 9 s after its start | 74 % | 2069 mAh |

It lost 138 mAh in 80 min, about 105 mA on average, and never left Pongo. Pongo isn't the
boot ROM's own DFU, but neither sets up the charger (that's iBoot's job), so a phone looping
through DFU without iBoot most likely runs down too, only slower.

## Not yet decided

- Step 2: approved by the owner (2026-12-15, `docs/DECISIONS.md`), after a low-battery guard
  in lix and a wall-charger test. Afterwards an off phone goes only into a computer that can
  start lix, never a wall charger; with lix running, any charger.
- The ThinkCentre side is done: `scripts/auto-boot` (2026-12-14) runs `scripts/boot-phone`
  whenever the phone enters DFU, for button DFU today and for this route if the write is made.
