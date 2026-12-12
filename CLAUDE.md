# lix

Linux on the user's own iPhone X (Global, `iPhone10,3`, board D22), so the phone becomes a
pocket terminal for their devbox, a ThinkCentre running Arch Linux. Screen, touch and Wi-Fi
come first; mobile data is out of scope.

The spec is `docs/BRIEF.md`; decisions are in `docs/DECISIONS.md`. The workspace rules
(`~/organizations/CLAUDE.md`) apply.

## Progress page

Every test run on the phone, pass or fail, gets a `[[test]]` in `docs/progress.toml` in the PR
that ran it, with the `[[part]]` and `[[goal]]` it changes; the details stay in the runbooks.
Keep `[[stack]]` current when a version or component changes, and add a `[[finding]]` for each
root cause or fix worth knowing. The page is for the owner and technical readers (an employer):
precise names, versions and numbers.
After each merge, `scripts/publish-progress.sh` from the updated main republishes
<https://ntfifwyb.github.io/lix/>.

## Not doing

- The full Omarchy A desktop.
- Our own kernel port from scratch.
- Mobile data.

## Constraints

- Development costs $0.
- **Anthropic's rules: allowed** (Usage Policy effective 2026-12-08, checked 2026-12-11). It
  bars exploiting systems without the owner's authorization and exempts research and tool
  development on systems you own; this is the user's own phone. Keep it to that phone.
- Apple's firmware (Wi-Fi, touch) is copyrighted: extract it locally from Apple's
  IPSW, never commit it. Apple's iOS licence is a separate risk, for the user to decide.
- The repo must never hold the phone's identifiers (ECID, UDID, serial, IMEI). It is public,
  and boot and USB logs contain them: redact logs before committing or posting them.
