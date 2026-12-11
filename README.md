# lix

Linux on an iPhone X, so the phone becomes a pocket terminal for a home devbox: pick it up,
connect over SSH, work. Screen, touch and Wi-Fi come first; mobile data is next. It builds on
[Orchard](https://github.com/OrchardLinux/orchard).

Status: Linux boots from RAM on the phone; the screen, Wi-Fi and touch work
(touch needs our driver patch)
([results](docs/RAM-BOOT.md#results-2026-12-11)). Our Alpine image is installed beside iOS and boots into a full-screen
terminal with a touch keyboard; it doesn't reach the devbox yet
([install](docs/INSTALL.md)). The spec is [docs/BRIEF.md](docs/BRIEF.md).
