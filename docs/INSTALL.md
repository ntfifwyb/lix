# Installing lix on the phone

Puts our Alpine system beside iOS on the iPhone X. **Status (2026-12-12): installed; boot, touch,
Wi-Fi, Tailscale and the devbox terminal work. Sleep works but saves no power: keep the phone on
the charger overnight.**

## What is in the image

`image/build` takes Orchard's published Minimal Linux v0.3.4 root (Alpine 3.24) and adds what it
lacks:

- **Wi-Fi:** `wpa_supplicant`, kept running, and `udhcpc`, which keeps asking for an address;
  `lix-wifi-joined` makes it ask again each time Wi-Fi joins a network.
- **Drivers:** loaded at boot and as devices appear (`lix-drivers`).
- **Touch:** the kernel's own `apple-hidspi-ts`, which has our fix since Orchard's dev build
  `dev-20261213.1053` (OrchardLinux/linux#408). Before that, the image carried a patched copy.
- **SSH:** OpenSSH's `sshd` instead of Orchard's Dropbear, keys only, root included.
- **Root:** the user is in `wheel`, and `sudo` never asks for a password (`sudoers.d/lix`). `mosh-server` is installed, so `mosh USER@iphonex`
  works over Tailscale.
- **Name:** `iphonex`, set at boot and sent with each DHCP request.
- **Screen:** `lix-ui` runs sway (software rendering, no Xwayland) as the phone's user, through
  `seatd` and `eudev`. It shows one full-screen `foot` terminal and the `wvkbd` touch keyboard
  (Esc, Ctrl, Tab, arrows on its top row), on pure black, with the battery level beside the
  notch. The terminal opens a bash shell on the phone; `devbox`
  (`usr/libexec/lix/devbox`) opens SSH to the devbox, attached to its tmux session `main`,
  reconnecting every 3 s when the link drops (`q` gives up).
- **Battery:** `battery` prints the level, charge and status (`37% 1050 mAh charging`).
- **Tailscale:** `tailscaled` starts at boot, so the phone reaches the devbox by its Tailscale
  address from any network. Nothing on the devbox is opened to the LAN or the internet.
- **Phone shell and Claude Code:** the terminal starts on the phone; detaching from tmux
  (Ctrl-b d) in `devbox` comes back to it. The image has what Claude Code needs (`bash`,
  `curl`, `libgcc`, `libstdc++`, Alpine's `ripgrep`) and puts `~/.local/bin` on the path, but
  not Claude Code itself: it is Anthropic's binary, installed per user (step 6).

The image has no kernel package repository, so `apk upgrade` can't change the kernel.

## Local inputs, never committed

In `~/.local/share/lix/` on the ThinkCentre:

| What | Made by |
| --- | --- |
| `private/etc/wpa_supplicant/networks.conf` | `image/set-wifi`, run in a terminal; asks for the network and password |
| `private/root/.ssh/authorized_keys` | the public half of `keys/phone-root` |
| `keys/phone-devbox`, `devbox/config`, `devbox/known_hosts` | `image/set-devbox USER@HOST`: the phone's own key, the devbox's address and its pinned host key |

Give `image/set-devbox` the devbox's Tailscale address (`tailscale ip -4` on it), e.g.
`image/set-devbox USER@100.x.y.z`. It prints the phone's public key: add it to `~/.ssh/authorized_keys` on the
devbox. Delete that line to lock a lost phone out. The image holds the private half.

The built image holds the Wi-Fi key and the phone's SSH key: never publish it.

## Install

1. `image/build ~/.local/share/lix/image` (no root or container needed). The phone's user gets
   your user name on this computer; set `LIX_USER` for another.
2. The installer takes the kernel from Orchard's newest dev build. Touch and the panel's sleep
   need `dev-20261213.1053` or later; to change the kernel of an installed phone, see
   [A new kernel in place](#a-new-kernel-in-place-2026-12-14).
3. `sudo pacman -S usbmuxd`: the installer needs it to reach iOS. On the phone: Settings >
   General > Transfer or Reset iPhone > Erase All Content and Settings. Set it up with **no
   passcode and no Face ID**: on iOS 16 this chip can't be entered otherwise, even if a passcode
   was set once and then removed.
4. In a terminal, with the phone in iOS, unlocked and trusted:
   `~/.local/share/lix/tools-0.4.13/orchard install ~/.local/share/lix/image/index.toml --split 32 --ssh`
   It guides two DFU rounds: one to shrink iOS, one to install. It asks for a password for the
   phone's user.

5. Sign the phone in to Tailscale once, over root SSH: `tailscale up --hostname=iphonex`, then
   open the URL it prints. In the Tailscale admin page, disable key expiry for `iphonex`, or it
   must sign in again after 180 days. A reinstall erases this sign-in. To reach the phone from
   another device (Termius), add that device's public key to the phone user's
   `~/.ssh/authorized_keys`; then `ssh USER@iphonex` and `mosh USER@iphonex` work over
   Tailscale from anywhere.
6. Optional, Claude Code on the phone: in the phone shell (Ctrl-b d, then `p`),
   `curl -fsSL https://claude.ai/install.sh | bash`, then `claude` and sign in. Typing the
   sign-in code by touch is error-prone: instead, over root SSH, run
   `su USER -c "tmux new -s login 'bash -lc \"claude auth login\"'"` on the phone and paste the
   code there from the ThinkCentre.

The phone's screen opens straight into the devbox terminal. For a shell on the phone itself,
`ssh iphone` (the installer adds it to `~/.ssh`) with the password you gave the installer.

**Starting it (every cold start):** `scripts/boot-phone`, in a terminal you can see. The iPhone X
can't start Linux on its own: the exploit only runs from DFU mode, so each power-on needs the
cable and the DFU buttons. The script waits for DFU and Orchard counts the button steps; a
miss lands in recovery (with `orchard recovery auto-boot off`, set 2026-12-12) or iOS, so run
it again. It starts our m1n1 when `scripts/build-m1n1` has built it (once per computer;
needs clang and lld): Orchard's m1n1 hides the top 90 rows of the panel, ours hands Linux the
whole screen so the battery level sits beside the notch. `--m1n1 FILE` starts another one.

**Starting it with the buttons only:** `scripts/auto-boot` (once per computer, asks for sudo)
installs a udev rule and a user unit, `lix-boot`, so the phone entering DFU (`05ac:1227`,
`CPID:8015`) runs `scripts/boot-phone` by itself: press the DFU buttons with the cable in and
lix starts, with no terminal. A miss: put it in DFU again. It shares a lock with a manual
`scripts/boot-phone`, so only one runs. Output: `journalctl --user -u lix-boot` and the boot
log. `scripts/auto-boot --remove` takes both away.

Root shell over the cable:
`ssh -i ~/.local/share/lix/keys/phone-root root@172.16.42.1`

## Tried so far (2026-12-11)

The built root, unpacked in the phone's RAM and entered with `chroot`:

- `modprobe` loads our touch driver, and the stock one when the kernel hash differs. No finger
  test this time.
- Root login with the key works.
- `wpa_supplicant` starts and scans; `udhcpc` asks for an address. With the saved network it
  joined (WPA2, 5 GHz), got an address and reached the internet.
- Orchard 0.4.13 reads the release, and it passes Orchard's schema check.

Not tested: the boot itself, OpenRC starting our services, the resize and the install.

## Installed (2026-12-11)

Orchard 0.4.13, `--split 32`, palera1n access; the install itself took 15 s.

- **Boot:** works, kernel `7.3.0-rc1-orchard-apple-16k`. Our services start.
- **Wi-Fi:** joined the saved network by itself and got an address.
- **Touch:** our driver loads and a finger gives position and touch events on
  `/dev/input/event1`. At load it logs `packet CRC mismatch` and `no boot message from the
  firmware`; touch works anyway.
- **SSH shells:** failed at first (`PTY allocation request failed`): the stock image never
  mounts `/dev/pts`. `image/build` now adds `devfs` to the sysinit runlevel; on the installed
  phone it was fixed with `rc-update add devfs sysinit`.
- **Known faults:** `orchard-buttons` crashes, and `orchard-ready` never reports, so the
  installer waits 180 s and says the system wasn't ready. Neither blocks use.
  (`image/build` now leaves both out of the runlevels: see
  [sshd owns port 22](#sshd-owns-port-22-2026-12-13).)
- To read touch events, read whole events: `dd if=/dev/input/event1 bs=24 | hexdump -C`
  (BusyBox `hexdump` alone reads too little and gets `Invalid argument`).

## Screen and keyboard (2026-12-11)

Tried on the installed phone by hand, then built into the image (`image/build` passes).

- **Works:** sway starts as the user at boot; the terminal fills the screen above the keyboard
  (1125x2346 at scale 3, so 375x782 points); the keyboard draws its Esc, Ctrl, Tab and arrow row.
  Screenshots with `grim` over root SSH.
- **Not reached yet:** the devbox. The ThinkCentre's firewall (ufw) drops SSH from Wi-Fi, so the
  terminal shows `Operation timed out` and keeps retrying. Decided: wait for Tailscale rather than
  open the firewall; tmux on the devbox gets tested end to end then.
- **Checked later (Tailscale step):** typing by touch works, Ctrl, Esc, Tab and arrows included;
  `gaps top 30` clears the notch.
- **Changed on the installed phone by hand:** installed the packages, added `lix-ui`, `seatd`,
  `udev` and `udev-trigger` to their runlevels, put the user in `seat`.

## Tailscale and the devbox (2026-12-11)

Tried on the installed phone by hand, then built into the image (`image/build` passes).

- **Works:** `tailscaled` on the phone (Alpine's `tailscale`, `tailscale-openrc`), signed in as
  `lix`; the phone's key reaches the ThinkCentre at its Tailscale address and the screen shows
  tmux `main`. ufw already lets SSH in over Tailscale.
- **Fixed:** Tailscale's service needs `net`, which nothing provided; `lix-dhcp` now does.
- **Changed on the installed phone by hand:** installed the two packages, added `tailscale` to
  the default runlevel, replaced `lix-dhcp`, pointed `~/.ssh/config` at the Tailscale address.
- **Confirmed by the user:** touch typing works, Ctrl, Esc, Tab and arrows included, and the
  top of the terminal clears the notch.
- **Not checked yet:** reaching the devbox from a network other than home Wi-Fi.

## SSH and mosh from other devices (2026-12-12)

Tried on the installed phone by hand, then built into the image (`image/build` passes).

- **Works:** the phone answers as `iphonex` on the tailnet; `ssh` and `mosh` 1.4.0 from the
  ThinkCentre reach it by that name over Tailscale; `ssh iphone` and root SSH over the cable
  still work.
- **Found:** `hostname` printed `(none)`: the `hostname` service wasn't in any runlevel. And
  Dropbear (v2026.94) sends no output from a session with a terminal once the client closes
  stdin (`ssh -n -tt`), which is how the mosh client starts `mosh-server`: mosh failed with
  `Did not find mosh server startup message`. OpenSSH doesn't.
- **Changed on the installed phone by hand:** `/etc/hostname`, `hostname` in the boot runlevel,
  `lix-dhcp`, `tailscale set --hostname=iphonex`; `apk add mosh openssh-server` (an `apk add`
  cut off by sleep needed `apk fix`); `sshd` replaced `orchard-ssh` in the default runlevel,
  with `sshd_config.d/lix.conf`, root's shadow entry `*` instead of `!` (sshd refuses locked
  accounts even with a key), and Dropbear's Ed25519 host key converted to OpenSSH's format, so
  the host key the installer pinned still matches. Termius's public key added to the user's
  `authorized_keys`.

## Claude Code on the phone (2026-12-11)

- **Works:** Claude Code 2.1.346 (linux-arm64-musl) installs with the official script and runs
  (`claude --version`) on the 16K-page kernel, using Alpine's `ripgrep`. Signed in with
  `claude auth login`, the code pasted over root SSH; the user confirmed the phone shell (`p`).
- **Changed on the installed phone by hand:** installed `bash curl libgcc libstdc++ ripgrep`,
  added `/etc/profile.d/lix-claude.sh`, replaced `usr/libexec/lix/devbox`, ran the installer as
  the user.

## Sleep (2026-12-11)

Tried on the installed phone, then built into the image (`image/build` passes).

- **Works:** the kernel's sleep checks (`pm_test` freezer, devices, platform) and a real
  s2idle sleep of 104 s: same boot, the CPUs in their sleep state, woken by the side button;
  Wi-Fi and Tailscale were back without help. With `lix-sleep` running, the user saw the
  screen go dark after the idle time, come back on the side button, go dark at once on a
  second press, and come back again with typing working.
- **Found:** a sleep asked for within ~2 s of a wake is refused (`Some devices failed to
  suspend`) while the touch driver reloads its firmware; `lix-sleep` tries again 3 s later.
  The touch driver can't arm wake-on-touch (`wake-on-touch mode report failed (-71)`), so
  only the side button (and plugging or unplugging a charger) wakes the phone.
- **Log:** each sleep and wake goes to `/var/log/lix-sleep.log` with the battery level.
- **Changed on the installed phone by hand:** added `lix-sleep` (service, program, conf.d) to
  the default runlevel and took `orchard-buttons` out of it.
- **Failed (2026-12-12): a night off the charger.** It went to sleep at 22:35 at 100%
  (2883 mAh full) and logged no wake after that. By 12:00 the battery was flat, so it drew at
  least ~210 mA on average, about what it draws awake. Starting it again needed DFU and
  `orchard launch`. The log now records the charge in mAh at each sleep and wake, so a short
  sleep off the charger can measure the drain.
- **Measured (2026-12-12):** 263 mA asleep (56 min off the charger, 924 → 677 mAh), against
  320–420 mA awake with the screen dark, so a full battery (2883 mAh) lasts about 11 h asleep.
  The CPUs only reach `WFI-S2IDLE`, and Orchard's kernel keeps the A11's PCIe ports (Wi-Fi,
  storage) and display domains powered over sleep. Wakes from the SMC (`macsmc-input`) come
  every few minutes on the charger; they now stay dark and sleep again.
- **Wi-Fi off while asleep, Bluetooth never on:** `lix-sleep` blocks Wi-Fi (rfkill) before each
  sleep and unblocks it after; it reassociates in ~3 s. Bluetooth isn't used, so its drivers
  are blacklisted (`/etc/modprobe.d/lix-no-bluetooth.conf`).
- **Measured again (2026-12-12):** with Wi-Fi off for the sleep, 311 mA over 27 min. Awake with
  the screen dark it draws 270–310 mA, and neither Wi-Fi off nor the sensor drivers unloaded
  move that beyond the noise. Asleep costs as much as idling awake: the display pipe stays on
  (`simple-framebuffer`) and the CPUs reach only `WFI-S2IDLE`. The phone needs the charger
  overnight until the kernel powers these down.

## Black theme and battery level (2026-12-12)

Tried on the installed phone by hand (files copied over root SSH, `rc-service lix-ui restart`),
checked with `grim` screenshots.

- **Works:** the terminal and the keyboard's background are pure black (`foot` `[colors-dark]`,
  `wvkbd-mobintl --bg 000000`), keys dark grey. A 30-point `swaybar` replaces `gaps top 30`:
  it keeps the terminal below the notch and shows the battery level (`67%`) in the right ear,
  updated every 30 s.
- **Fixed:** `status_edge_padding` only applies to an i3bar-protocol status, so
  `/usr/libexec/lix/status` speaks it; plain text sat under the round corner. A restart of
  `lix-ui` left the old terminal loop running, and the screen split into two terminals; the
  loop now stops with its sway.
- **Not checked yet:** how it looks to the eye on the phone (screenshots only).

## The screen beside the notch (2026-12-12)

Orchard's m1n1 gives Linux a framebuffer without the notch's 90 rows (`get_notchless_fb` in
`src/kboot.c`: 1125x2346). `patches/m1n1-show-notch.patch` adds `-DSHOW_NOTCH=1` (and a
`notch=show` payload variable), so the kernel gets the whole 1125x2436 panel.

- **Works:** started with `scripts/boot-phone` and the patched m1n1 on the second DFU try
  (the first dropped off USB at checkm8 and went back to iOS). `fb0` is `1125,2436`.
- **The bar:** the battery level in Adwaita Mono 8, regular, `#888888`, centred on the right
  ear: a 64-point block 10 points from the edge, centred at 333 of 375 points (the notch takes
  the middle 209). Measured on a `grim` screenshot: the text spans x 952–1046 px. The user
  checked it by eye, and that a tap just under the bar lands under the finger.
- **Boot:** `orchard recovery auto-boot off` so a failed start stops in recovery, not iOS.


## The keyboard (2026-12-12)

Tried on the installed phone (looks swapped with `swaymsg exec`, then `/etc/lix/sway.conf` and
the binary copied over root SSH and `rc-service lix-ui restart`), checked with `grim`
screenshots and by the user on the phone.

- **Works:** our own `wvkbd` build, `/usr/bin/wvkbd-lix`, with two tabs that are both a grid
  of ten columns and five rows. The first has digits, letters, `-` and `/`, and on the bottom
  row `#+=`, Ctrl, `,`, space (Shift+space types Tab), `.` and Enter. `#+=` opens the second:
  Esc, Tab, arrows, Home, End, PgUp and PgDn (`⇱ ⇲ ⇞ ⇟`), every other symbol, and Alt.
  Rounded keys (`-R 10`) in near-black `#161618`, labels `#b8b8bd` (special keys darker,
  `#6e6e73`), DejaVu Sans 10, 250 points high.
- **How it's built:** wvkbd's tabs are compiled in, so `scripts/build-wvkbd` applies
  `patches/wvkbd-lix-layout.patch` to wvkbd 0.19.4 and cross-compiles it with clang against
  Alpine 3.24's aarch64 packages (no root, containers or phone), into
  `~/.local/share/lix/wvkbd/wvkbd-lix`; `image/build` installs it. Alpine's `wvkbd` package
  stays in the image for its libraries.
- **Fixed:** wvkbd looks layer names up only below its last layout (`Index`), so new layouts
  go before it; after it, `-l` says `No such layer`.
- **Fixed:** sway splits a command at commas, so an unquoted `-l a,b` reaches wvkbd as `-l a`.
- **Fixed:** at wvkbd's default font size, `Esc`, `Ctrl`, `Tab` and `Enter` overflowed their keys.


## No scrollbar, sudo and the prompt (2026-12-12)

Tried on the installed phone by hand (files copied over root SSH, `apk add sudo`,
`addgroup USER wheel`, `rc-service lix-ui restart`), checked with `grim` screenshots and by the
user on the phone.

- **Works:** no blue marker when swiping up: foot keeps a little scrollback even with
  `lines=0`, and `indicator-position=none` hides its position marker. `sudo -n id -un` as the
  user prints `root`. The prompt reads `USER@iphonex:~$`.

## Away from home Wi-Fi (2026-12-12)

Tried on the installed phone on a phone hotspot, saved with `image/set-wifi` and copied into
`/etc/wpa_supplicant/networks.conf` over root SSH (`wpa_cli reconfigure`). The devbox's end of
the USB link was taken down so nothing went over the cable.

- **Found:** `udhcpc` kept the old network's lease after a switch, both ways: no route out.
- **Fixed:** `lix-wifi-joined` (`wpa_cli -a`) releases and renews the lease on each CONNECTED
  event. Installed by hand (`rc-update add lix-wifi-joined default`); `image/build` adds it.
- **Works:** from the hotspot, SSH both ways over Tailscale (direct, then the Frankfurt relay);
  Termius over SSH and mosh; the mosh session survived the move back to home Wi-Fi.
- **Note:** stopping `lix-sleep` also stops the side button and the backlight, so the phone
  can't be woken; start it again with `rc-service lix-sleep start`.

## Power drain (2026-12-12)

Measured on the installed phone over root SSH with a small helper: `force-discharge`, screen
dark, `lix-sleep` stopped, 40 s of `current_now` per step (USB cable in).

- **Found:** CPUs 1-5 offline cut the awake draw from 254-293 mA to 221-223 mA; the two big
  cores (4-5) give most of it. Wi-Fi's PCIe runtime PM and unloading its driver stayed within
  the noise. CPU frequency isn't the cause: idle cores already sit at 300 MHz.
- **Changed:** `lix-sleep` takes CPUs 1-5 offline before each sleep and back after.
- **Measured:** 188 mA asleep off the charger (1760 s, 2855 -> 2763 mAh), against 263-311 mA
  before: a full battery lasts about 15 h asleep.
- **Left:** ~210 mA with one core awake. 47 of 100 power domains stay on, among them the display
  pipe (`disp0_*`, `mipi_dsi`), PCIe and the fabric; powering them down needs kernel work.
- **Note:** the phone has no RTC wake alarm, so a sleep test needs the side button to end it.

### Wi-Fi link L1 substates (2026-12-13)

- **Found:** Orchard's kernel (dev-20261211.1210) already holds the brcmfmac 200 ms power-save
  timeout (OrchardLinux/linux#197) and the CPU offline fix for the A11 (linux#384); its NVMe
  ASPM change (linux#183) doesn't apply, since the A11's storage isn't on PCIe. The newer dev
  build (dev-20261212.1544) adds nothing for the A11's power. The Wi-Fi link (BCM4357 behind
  root port `106b:100a`) ran ASPM L1 but not L1.1/L1.2: the `default` ASPM policy leaves the
  substates off.
- **Measured:** CPUs 1-5 offline, `pcie_aspm` policy `powersupersave` against `default`, four
  pairs in alternating order: 202-204 mA against 217-220 mA, about 16 mA (7 %) less awake.
  300 MB up and 200 MB down over Wi-Fi ran at 14-21 MB/s with no PCIe or brcmfmac errors, and
  an idle ping kept its 2.9 ms average.
- **Changed:** `lix-drivers` sets the policy to `powersupersave` at boot.
- **Not yet measured:** the draw asleep with the substates on.

### OLED panel asleep when dark (2026-12-13)

- **Found:** Orchard has no native A11 display driver (OrchardLinux/orchard
  `docs/bring-up/d221-display.md`): simpledrm keeps the display pipe and the DSI link running,
  and the panel only gets brightness 0 (DCS `0x51`, `apple-dsi-bl`). The DSI host
  (Synopsys DesignWare 1.31a at `0x218400000`) takes other DCS commands through the same
  generic command FIFO (`GEN_HDR` `0x6c`, status `0x74`).
- **Measured:** CPUs 1-5 offline, screen dark, DCS `0x28` (display off) + `0x10` (sleep in)
  against brightness 0 only, five pairs in alternating order: 135-141 mA against 203-206 mA,
  about 67 mA (a third) less awake. `0x11` (sleep out) + `0x29` (display on), 120 ms apart,
  bring the picture back (checked by the user) and the draw back to 205 mA.
- **Changed:** `lix-sleep` puts the panel to sleep after darkening the screen and wakes it
  before lighting it, through `/dev/mem` on the DSI host named by the `apple-dsi-bl`
  backlight's device tree node.
- **Upstream (2026-12-13):** the same commands in `apple-dsi-bl`'s blank path
  (`patches/apple-dsi-bl-panel-sleep.patch`), sent as OrchardLinux/linux#420. Bound in place of
  the built-in driver, blanked: 138-140 mA against 206-209 mA, and the picture comes back on
  unblank. `lix-sleep` drops its own panel step once a kernel lix uses has it.
- **Merged (2026-12-13):** in `dev-20261213.1053`; `lix-sleep` no longer sends the commands
  itself (see [A new kernel in place](#a-new-kernel-in-place-2026-12-14)).

### A night asleep off the charger (2026-12-13)

- **Measured:** with CPUs 1-5 offline, the Wi-Fi link's L1 substates on and the panel asleep,
  one unbroken sleep of 37,214 s (10.3 h) off the charger, woken by the side button:
  2910 -> 1126 mAh (100 % -> 40 %), 173 mA on average against 188 mA over 29 min before the
  two changes. A full battery (2911 mAh) lasts about 17 h asleep. No wake came in between.
- **Found:** on the charger, `lix-sleep` falls into a sleep and wake loop every 1-10 s (before
  the unplug and again after it was plugged back in), and `wpa_supplicant` sits in `SCANNING`,
  so the phone is off Wi-Fi and Tailscale while it charges; only the USB link reaches it.
  Whether Wi-Fi came back after the morning wake wasn't seen: the phone was plugged in 11 s
  after it.

### Awake on the charger (2026-12-13)

- **Found:** the loop is `lix-sleep`'s own rule: any wake but the side button stays dark and
  sleeps again 3 s later, and Wi-Fi is switched off for each sleep. On the charger the SMC's
  charger and battery wake sources fire often enough (from 2 s to an hour apart; most often near
  full) that `wpa_supplicant` never finishes a scan. `lix-sleep` now logs the sources that fired
  with each wake (`/sys/class/wakeup`): a plug-in is `macsmc-ac` and `macsmc-battery`, the
  side button `macsmc-input`.
- **Changed:** on the charger (a non-battery power supply `online`, here `macsmc-ac`)
  `lix-sleep` never sleeps: the side button only darkens the screen and the panel, and it
  checks every 30 s, so it sleeps once unplugged. It logs each plug and unplug. The awake draw
  is the charger's to cover.
- **Works:** on the charger, darkened by the side button: no sleep in 8 min, `wpa_supplicant`
  `COMPLETED`, the ThinkCentre pings the phone over the home LAN and over Tailscale. Unplugged
  dark: asleep 24 s later. Side-button wake off the charger: Wi-Fi had its IPv4 address 6 s
  after it, and Tailscale rebound to `wlan0`. Asleep and plugged in: woke by `macsmc-ac` and
  `macsmc-battery`, stayed awake, Wi-Fi back 6 s later.
- **Seen:** taking CPU 5 offline before a sleep logs a kernel warning
  (`_dev_pm_opp_cpumask_remove_table`, from `apple_soc_cpufreq_exit`); sleep and wake work
  anyway. Not looked into.

## sshd owns port 22 (2026-12-13)

- **Found:** after a boot, OpenRC showed `sshd` crashed and Dropbear on port 22, so mosh failed
  again. `orchard-ssh` was in no runlevel, but `orchard-ready` (in the default runlevel)
  declares `need orchard-ssh orchard-buttons`, so OpenRC started Dropbear first and `sshd`
  couldn't bind.
- **Changed:** `image/build` drops `orchard-ready` from the default runlevel (it never reports
  here anyway) and fails if any service it starts needs `orchard-ssh` or `orchard-buttons`. On
  the installed phone, by hand: `rc-update del orchard-ready default`, then
  `rc-service orchard-ssh stop` and `rc-service sshd start`.
- **Works:** `sshd` listens on port 22; `ssh -n -tt` prints output; mosh 1.4.0 from the
  ThinkCentre runs a command on `iphonex` over Tailscale; root SSH over the cable still works
  with the pinned host key.
- **Checked after a cold start (2026-12-14):** `sshd` owns port 22 and Dropbear doesn't start;
  `ssh` and `mosh` reach `thiago@iphonex` over Tailscale. From the ThinkCentre this first
  needed two things on its side, not the phone's: a `known_hosts` line for
  `iphonex,100.109.198.26` with the phone's Ed25519 host key, taken from
  `/etc/ssh/ssh_host_ed25519_key.pub` over the cable (so it matches the pinned key), and the
  ThinkCentre's public key in the phone user's `~/.ssh/authorized_keys`.

## A new kernel in place (2026-12-14)

Orchard's dev build `dev-20261213.1053` (linux `8d2e2165`) has both of lix's kernel fixes:
OrchardLinux/linux#408 (touch) and #420 (panel asleep when blanked). The phone moved to it
without a reinstall.

- **Why not `orchard kernel add`:** it adds a kernel beside the system's own, but only with
  another release name, and both builds are `7.3.0-rc1-orchard-apple-16k`.
- **Done instead, over root SSH:** the old modules, `/usr/lib/orchard` and the boot partition
  (`nvme0n1p2`: `lix-*/`, `loader/`) saved to `/root/kernel-backup-root.tar.gz` and
  `kernel-backup-boot.tar.gz`; `/usr/lib/modules/7.3.0-rc1-orchard-apple-16k` removed; the
  build's `platform-apple-16k.tar.gz` (SHA-256 checked against its `SHA256SUMS`) unpacked over
  `/`; then its `/usr/lib/orchard/boot-entries --boot <boot partition> sync` copied the new
  `vmlinuz` to the entry's `linux` (the way Orchard's kernel packages do it). Against the old
  build only `vmlinuz`, the modules and `boot-entries` changed; the initrd and
  `t8015-d22.dtb` are identical. lix's own touch driver, `load-touch` and
  `modprobe.d/lix-touch.conf` went to `/root/lix-old/`, and the new `lix-sleep` was copied in.
  Then a cold start with `scripts/boot-phone`.
- **Undo:** unpack both backups back (root over `/`, boot over the boot partition), from the
  system or from a RAM boot (`docs/RAM-BOOT.md`).
- **Works:** the running kernel has `dsi_bl_set_sleep` (#420), and the stock
  `apple_hidspi_ts.ko` of the new build loads. It logs `packet CRC mismatch` and `no boot
  message from the firmware` at load, as our driver did, but no interrupt storm: 3 interrupts
  in 3 s with no finger. Touch: 16 touches over the whole panel (x 14-1090, y 147-2417, 4,119
  events), taps land under the finger (checked by the user).
- **Panel:** CPUs 1-5 offline, `lix-sleep` stopped, `force-discharge`, 40 s each, three pairs
  in alternating order: blanked (`bl_power` 4) 138-141 mA against 209-212 mA dark at
  brightness 0, the same ~70 mA as our user-space step. No DSI errors.
- **Sleep and wake:** with the new `lix-sleep` (no panel step), unplugged, slept 1 s later
  with the screen dark and woke after 39 s by the side button; the picture came back and
  touch works after resume (checked by the user). Going down the touch driver logs
  `wake-on-touch mode report failed (-71)`, and on resume it reloads its firmware.
