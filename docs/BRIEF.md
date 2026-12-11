<!-- Copied from the project backlog on 2026-12-11; maintained here from now on. -->

# lix

## Summary

Linux on the user's own iPhone X, so the phone becomes their communication device with their
devbox (a ThinkCentre running Arch Linux): pick it up, connect remotely over SSH, work.
Screen, touch and Wi-Fi come first; mobile data is the next priority. "Probably the biggest
one yet."

## Problem

The user wants a pocket device whose main job is connecting remotely to the ThinkCentre, and
wants it to run Linux rather than iOS.

## Users and context

- One user, one phone: iPhone X Global (`iPhone10,3`, board D22, A11/T8015, Qualcomm modem),
  on iOS 16.7.10 (20H350). Read over USB on 2026-12-11.
- Host: the ThinkCentre (Intel, Arch Linux, 7.6 GiB of memory).

## Success criteria

- [ ] From a woken phone, using only the touchscreen, the user reaches a ThinkCentre shell
      over SSH within 15 seconds.
- [ ] The user can type and run a 40-character command on the touch keyboard, including Ctrl,
      Esc, Tab and arrows.
- [ ] After 8 hours asleep off the charger, the phone wakes, rejoins Wi-Fi and reconnects with
      no cable.
- [ ] The same SSH connection works from a Wi-Fi network other than the home one.

## Scope

### Must (MVP)

- The screen works.
- Touch works, enough for basic phone interaction.
- Wi-Fi works.
- SSH from the phone to the ThinkCentre.

### Later

- Mobile data (second high priority, right after the MVP).
- Audio and cameras ("don't matter", but can be worked on afterwards).

### Not doing

- The full Omarchy A desktop.
- Our own kernel port from scratch.

## Constraints

- Development costs $0.
- **Anthropic's rules: allowed** (Usage Policy effective 2026-12-08, checked 2026-12-11). It
  bars exploiting systems without the owner's authorization and exempts research and tool
  development on systems you own; this is the user's own phone. Keep it to that phone.
- Apple's firmware (Wi-Fi, touch, modem) is copyrighted: extract it locally from Apple's
  IPSW, never commit it. Apple's iOS licence is a separate risk, for the user to decide.
- The repo must never hold the phone's identifiers (ECID, UDID, serial, IMEI).

## Decided

- Priority order: screen, touch and Wi-Fi, then mobile data, then everything else.
- Build on [Orchard](https://github.com/OrchardLinux/orchard) (kernel, drivers, boot, installer).
- A minimal system with our own interface: Alpine base, full-screen terminal, touch keyboard.
- Tethered boot is accepted: design for long uptime and good sleep.
- The phone is a spare and may be erased.
- Linux gets the whole disk in the end. It runs beside iOS until the MVP works and booting
  without iOS is confirmed on this chip; then iOS is deleted.
- Tailscale connects the phone to the ThinkCentre from outside the home network.
- Lost phone: an SSH key used only by this phone, revocable from the ThinkCentre. No PIN.
- Name and home: `lix`, a public repo at `ntfifwyb/lix`.
- Waking the phone shows the devbox: a full-screen terminal in a persistent tmux session.
- Touch is the first milestone; no interface work until it works.

## Open questions

- [x] Can this phone be erased? → Yes, it's a spare. (iOS 16 on an A11 needs a phone that has
      had no passcode since its last restore, so it probably has to be erased first.)
- [x] Build on Orchard, or make our own port? → Orchard.
- [x] Is a tethered boot acceptable? → Yes: every cold start needs a computer, a cable and DFU.
- [x] Which system? → Minimal, with our own UI, not the Omarchy A desktop.
- [x] Keep iOS beside Linux, or give Linux the whole disk? → Linux only.
- [x] What shows on wake? → Straight into the devbox: a full-screen terminal attached to a
      persistent tmux session on the ThinkCentre.
- [x] If touch fails on this phone? → Fix the driver first, before building any interface.
- [x] How does it reach the ThinkCentre from outside? → Tailscale.
- [x] How is a lost phone handled? → Revocable key only, no PIN: whoever holds the phone has
      the devbox until the key is revoked.
- [x] When is iOS deleted? → After the MVP works.
- [x] Public or private, and what name? → Public, `lix`, under `ntfifwyb`.

## Risks and unknowns

- **Touch is the main risk.** It works on one iPhone X GSM (D221), but the one D22 owner who
  reported on it gets no touch: the firmware loads, then CRC errors and no boot message
  (omarchy-a#388, 2026-12-09). Two other D221 units fail similarly (orchard#404), one with a
  replacement screen. Cause unknown. Find out early: try touch on this phone first.
- **Getting in is flaky.** checkm8 itself can't be patched, but on the iPhone X about half
  the attempts fall back to iOS (orchard#40, #236). Retrying usually works. Intel hosts with
  a USB-A to Lightning cable have the best reports; Apple's USB-C cable fails.
- **Removing iOS may break the boot route.** On an iPad Air 2 with iOS removed, the palera1n
  route failed 10 times out of 10 and only Orchard's iBSS route worked (orchard#714); the
  iPhone X has only the palera1n route. Orchard's docs say launching still works. Confirm on
  an A11 before deleting iOS.
- **Tethered.** If the battery dies away from a computer, Linux is gone until it is launched
  again by cable.
- **Charging under Linux is unproven:** no driver, though the D22 owner says it charges.
- **Mobile data is a real porting job.** Nothing works on the iPhone X yet. The iPhone 6s's
  Qualcomm modem does LTE data under the same kernel (OrchardLinux/linux#250, #251); the
  iPhone X has a newer Qualcomm modem, so that is a starting point, not a solution.
- **Orchard is young** (created 2026-10-25, mostly one author, several builds a day), and
  its installer is a `curl | sh` with deep access to the phone: pin a version and read it.
- The installed Linux storage is not encrypted, and it holds an SSH key to the devbox
  with no PIN in front (decided). Losing the phone means revoking the key at once.

## First session

- Answer the main risk on this phone: get it into DFU, boot an Orchard system from RAM (no
  install, iOS untouched), and record whether the screen, touch and Wi-Fi work, with the
  kernel's touch log. Needs the user at the phone for the DFU buttons, and a USB-A cable.
- If touch fails, compare the log with omarchy-a#388 and orchard#404: that becomes the first
  milestone.

## References

- [Orchard: iPhone X Global (D22) status](https://github.com/OrchardLinux/orchard/blob/main/docs/devices/d22.md): feature by feature; the sister D221 page has the best-tested unit.
- [omarchy-a#388](https://github.com/OrchardLinux/omarchy-a/issues/388), [orchard#404](https://github.com/OrchardLinux/orchard/issues/404): the touch failures.
- [D221 touch notes](https://github.com/OrchardLinux/orchard/blob/main/docs/bring-up/d221-touch.md): how the controller works.
- [orchard#40](https://github.com/OrchardLinux/orchard/issues/40), [orchard#236](https://github.com/OrchardLinux/orchard/issues/236): boot chain and exploit reliability.
- [tools#129](https://github.com/OrchardLinux/tools/issues/129): the A11 passcode limit.
- [Cable setups](https://github.com/OrchardLinux/orchard/blob/main/docs/cable-setups.md), [removing iOS](https://github.com/OrchardLinux/orchard/blob/main/docs/remove-ios.md).
- [linux#250](https://github.com/OrchardLinux/linux/pull/250), [linux#251](https://github.com/OrchardLinux/linux/pull/251): the iPhone 6s modem and mobile data.
- [Hoolock Linux A11 page](https://github.com/HoolockLinux/docs/blob/master/features/A11.md): the kernel work underneath.

## Log

- 2026-12-11: created; feasibility researched and the phone identified over USB.
- 2026-12-11: round 1 answered (Orchard, spare phone, tethered, minimal system).
- 2026-12-11: round 2 answered (success criteria, Linux only, devbox on wake, touch first).
- 2026-12-11: round 3 answered (Tailscale, key only, iOS deleted after the MVP, public); renamed from iphone-x-linux to lix.
- 2026-12-11: idea → ready: no open questions left
