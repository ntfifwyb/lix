# Decisions

Seeded from the backlog brief (`docs/BRIEF.md`). Each entry: question, choice, reason. Add
new ones at the bottom.

## 2026-12-11 (backlog brief)

- **Priority order?** Screen, touch and Wi-Fi, then mobile data, then everything else. The
  phone's job is SSH to the devbox; cameras and audio don't matter.
- **Build on Orchard or our own port?** [Orchard](https://github.com/OrchardLinux/orchard):
  it already boots Linux on this model, with the screen and Wi-Fi reported working.
- **Which system?** Minimal, with our own interface: Alpine base, full-screen terminal, touch
  keyboard. Not the Omarchy A desktop.
- **Is a tethered boot acceptable?** Yes. There is no known way around it on this chip, so
  design for long uptime and good sleep.
- **Can the phone be erased?** Yes, it's a spare.
- **Keep iOS?** No: Linux gets the whole disk in the end. Linux runs beside iOS until the MVP
  works and booting without iOS is confirmed on this chip; then iOS is deleted.
- **What shows on wake?** The devbox: a full-screen terminal attached to a persistent tmux
  session on the ThinkCentre.
- **What if touch fails?** Fix the driver first. Touch is the first milestone, and no
  interface work starts until it works.
- **How does it reach the ThinkCentre from outside?** Tailscale; nothing is exposed to the
  internet.
- **What if the phone is lost?** An SSH key used only by this phone, revocable from the
  ThinkCentre. No PIN: whoever holds the phone has the devbox until the key is revoked.
- **Name and visibility?** `lix`, public, under `ntfifwyb`.

## 2026-12-11 (installing beside iOS)

- **Erase iOS first?** Yes: erase it and set no passcode, so palera1n can shrink it. The other
  way in, Dopamine, needs an Apple ID.
- **How much space?** 32 GB for Linux, the rest of the 64 GB for iOS.
- **Which image?** Our own, made from Orchard's Minimal Linux: the published one has no Wi-Fi
  client, no touch on this phone and no way to become root.
- **How is the touch driver included?** (decided by Claude, pending review) As a module that
  loads only on the exact kernel it was built for, not as a kernel of our own: building a whole kernel
  needs Podman and a long compile here.
- **Root access?** (decided by Claude, pending review) A key used only for root, kept on the
  ThinkCentre, over the cable and Wi-Fi. No password login over SSH.
- **The phone's user name?** Not `tablet`. (Default decided by Claude, pending review) The builder's own user name:
  `image/build` takes it from the computer, so it isn't in the repo.

## 2026-12-11 (screen and keyboard)

- **What draws the screen?** (decided by Claude, pending review) sway with software rendering,
  `foot` and `wvkbd-mobintl`, all from Alpine. There is no GPU driver in user space; cage, the
  smaller kiosk compositor, can't place an on-screen keyboard (no layer-shell).
- **Which tmux session?** (decided by Claude, pending review) `main`, created if missing, so the
  phone and the ThinkCentre's own terminal can share it.
- **Open the ThinkCentre's firewall to SSH from Wi-Fi?** No: the phone reaches the devbox through
  Tailscale (next task); until then it can't connect.

## 2026-12-11 (Tailscale)

- **Which devbox address does the phone use?** (decided by Claude, pending review) The
  ThinkCentre's Tailscale IP, not its MagicDNS name: it works whether or not the phone's DNS
  goes through Tailscale.
- **How does the phone sign in to Tailscale?** (decided by Claude, pending review) Once by hand
  with the login URL, not an auth key baked into the image: the image would then hold a key
  that can add devices to the tailnet.

## 2026-12-11 (Claude Code on the phone)

- **Run Claude Code on the phone itself?** Yes (the user's choice), so it works without the
  ThinkCentre.
- **How to reach a phone shell from the screen?** (decided by Claude, pending review) Detach from
  tmux, then `p` at the reconnect prompt; no second window or nested tmux.
- **Put Claude Code in the image?** (decided by Claude, pending review) No: the user installs it
  with Anthropic's script, which can't run here (ARM), and signs in on the phone; the image
  only has its dependencies.

## 2026-12-11 (progress page)

- **A progress page?** Yes (the user's request, like nfsh's), on GitHub Pages from a `gh-pages`
  branch that holds the page alone.
- **Where do test results live?** (decided by Claude, pending review) One `[[test]]` per test
  in `docs/progress.toml`, checked by `.local-ci`; the runbooks keep the details and the page
  links to them. Hand-written, because a test on the phone needs the owner's eyes and no log
  says what they saw.
- **Who is the progress page for?** The owner and technical readers such as an employer, so
  it stays technical: a Stack section (versions, from the boot exploit up) and a Findings
  section (root causes and fixes) beside the goals, parts and tests. A page for everyone comes
  only when the project is done.

## 2026-12-11 (sleep)

- **Sleep or only darken the screen?** (decided by Claude, pending review) Sleep (s2idle): the
  kernel's checks and a real sleep passed on this phone, and a dark screen alone keeps the CPUs
  and Wi-Fi running all night.
- **When does it sleep?** (decided by Claude, pending review) On the side button, and after
  5 minutes without touch or a button (`LIX_IDLE` in `/etc/conf.d/lix-sleep`; 0 sleeps only
  on the button). The side button also wakes it; touch can't (the touch driver's wake mode
  fails).
- **What does a wake show?** (decided by Claude, pending review; changed 2026-12-12) Only the
  side button lights the screen: its press reaches lix-sleep just after the wake. Any other
  wake stays dark and sleeps again after 3 s. Lighting every wake for 30 s (the first version)
  made the phone light up by itself while charging: the SMC wakes it as the charge changes.
- **Orchard's button demo?** Taken out of the boot: it crashes on this phone, and lix-sleep
  owns the side button and the backlight.

## 2026-12-12 (look of the screen)

- **Colour scheme?** Pure black (chosen by the user over Tokyo Night): black pixels are off
  on the OLED screen, so the notch and corners vanish and dark areas draw no power.
- **Status line?** Yes, beside the notch, and only the battery level as a number (`67%`), by
  the user. (decided by Claude, pending review) In the right ear, updated every 30 s.

## 2026-12-12 (keyboard)

- **Which keyboard look?** iOS-like but quieter and dimmer, by the user: rounded near-black
  keys and dim grey labels.
- **Which tabs?** Two, by the user, after wvkbd's three felt cluttered: digits, letters and
  common punctuation with Ctrl; then Esc, Tab, arrows and every other symbol. Both tabs are a
  square grid of ten columns, by the user. This needs our own wvkbd build (a layout patch),
  since its tabs are compiled in.

## 2026-12-12 (account)

- **Is the phone's user root?** Yes, by the user: `sudo` never asks for a password (`wheel`,
  `/etc/sudoers.d/lix`). The phone has no lock screen, so whoever holds it already has the
  user's shell; SSH stays keys only.
- **Prompt?** `user@iphonex:~$`, by the user: Alpine's default shows only the host.
- **Scrollbar?** None, by the user: foot's scrollback marker is hidden.
- **Key popup?** None, by the user: no copy of the pressed key above the keyboard.
- **Held keys?** Repeat, like a hardware keyboard, by the user.

## 2026-12-12 (scope)

- **Mobile data?** Dropped, by the user: they don't need it. Away from home Wi-Fi the phone
  joins another Wi-Fi network or a hotspot (goal 4). This replaces "then mobile data" in the
  priority order above.

## 2026-12-12 (sleep on the button only)

- **Sleep when idle?** No, by the user: the phone sleeps only when the side button is pressed.
  `LIX_IDLE` now defaults to 0; this replaces the 5 minutes in "When does it sleep?" above.

## 2026-12-13 (panel asleep when dark)

- **Put the OLED panel to sleep when the screen is dark?** Yes, by the user (option B, the
  display): DCS display-off and sleep-in, sent through the DSI host's command FIFO, take
  ~67 mA off; the panel wakes with sleep-out and display-on (checked by the user).
- **From user space or the kernel driver?** (decided by Claude, pending review) `lix-sleep`
  sends the commands through `/dev/mem`, the way `apple-dsi-bl` sends brightness: that driver
  is built into Orchard's kernel, so a patched copy would mean unbinding it and loading our own
  module. The driver change belongs upstream (blank = sleep-in), and then this goes.

## 2026-12-13 (starting with no buttons)

- **How could the phone start Linux with no DFU buttons?** By breaking the first boot stage
  (iBoot in `nvme0n2`), so the boot ROM falls to DFU at every power-on, chosen by the user
  over a Lightning-cable route. Read-only on the phone until the owner OKs the one write
  (`docs/AUTO-DFU.md`); never touch SysCfg or NVRAM, which a DFU restore doesn't bring back.

## 2026-12-13 (no write without a charge check)

- **Make the one-byte write to `nvme0n2` without knowing whether the phone charges in DFU?**
  No, by the owner (option A): button DFU ends after 50 s, so the planned hour-long charge
  check can't run, and the approval depended on it. The write stays undone; the 50 s limit
  and the flat-battery risk are in `docs/AUTO-DFU.md`.

## 2026-12-14 (moving to the kernel with our fixes)

- **How to move the installed phone to `dev-20261213.1053`?** In place over SSH, by the user
  (option 1, over a full reinstall): `orchard kernel add` refuses a kernel with the same
  release name, and a reinstall means erasing iOS, two DFU rounds and signing in to Tailscale
  again. The old kernel, modules and boot files are kept on the phone to undo it.
- **Drop lix's touch driver and `lix-sleep`'s panel step?** Yes (decided by Claude, pending
  review): the kernel now does both, and the image no longer needs a driver built for one
  exact kernel. The patches stay in `patches/` as the record of what was sent upstream.

## 2026-12-14 (starting when the phone enters DFU)

- **Add the ThinkCentre's udev rule now, before any write to the phone?** Yes, by the owner,
  over the charge test with the one-byte iBoot write: no risk to the phone, and it already
  saves running the script by hand. A udev rule starts a systemd user unit (a udev `RUN` is
  killed after a few minutes and has no session); a lock keeps a manual run and the unit from
  both driving the phone.

## 2026-12-15 (the iBoot write, after the charge test)

- **Make the one-byte iBoot write, now that the phone is known not to charge without iBoot?**
  Yes, by the owner, but only after two steps, each its own task: a low-battery guard in lix
  (power off at about 15 % and refuse to start below it, so an off phone keeps a reserve), and
  a test that lix charges from a wall charger. After the write, an off phone must only be
  plugged into a computer that can start lix; once lix runs, any charger is fine.
- **A starter for anywhere?** A Raspberry Pi Zero that runs checkm8 and starts lix, so any
  USB power works: wanted, later, after the write.
