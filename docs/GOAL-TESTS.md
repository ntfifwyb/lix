# Testing the MVP goals

How to run the two success criteria in `docs/BRIEF.md` that weren't tested yet. Results go
in `docs/progress.toml` as `[[test]]` entries, and the `[[goal]]` changes to match.

The phone's `devbox` attaches the devbox's tmux session `main`, the one the devbox's own
terminal shows. Its window 0 may be running something (Claude Code, an editor): typing on the
phone goes there too, so the typing test runs in a new window.

## Wake to a devbox shell within 15 seconds

The time from the side-button wake to tmux attaching on the devbox. The wake time comes from
the phone's `/var/log/lix-sleep.log` (whole seconds); the attach time comes from a tmux hook
on the devbox. Both clocks are compared to the second, so the result is good to about 1 s.

1. On the devbox: `scripts/wake-to-devbox start`.
2. On the phone: unplug it (on the charger it never sleeps), and go to the phone's prompt
   (if `devbox` is attached, detach with Ctrl, `b`, `d`). Press the side button to sleep, then
   wait at least a minute so Wi-Fi goes off.
3. Press the side button, type `devbox` on the touch keyboard, then Enter. Stop when tmux
   shows up.
4. On the devbox: `scripts/wake-to-devbox report` prints `wake to devbox: N s` and removes
   the hook.

Passes at 15 s or less. Wi-Fi takes about 6 s to come back after a wake (2026-12-13). If
`devbox` starts before Wi-Fi is back, it fails and retries 3 s later, and that wait counts in
the time.

## A 40-character command by touch, with Ctrl, Esc, Tab and arrows

In the devbox's tmux, from the phone, using only the touch keyboard (`#+=` has Esc, Tab, the
arrows and the symbols):

1. Ctrl, `b`, `c` for a new tmux window (this tests Ctrl).
2. Type this command, 44 characters, then Enter:
   `echo 'typed by touch on lix' >/tmp/lix-typed`
3. `cat `, then Esc, then `.`, then Enter. Bash puts in the last word of the last command,
   `/tmp/lix-typed`, and prints the file (this tests Esc). An Enter before Esc runs `cat`
   alone, which then waits for input and shows `^[.`: Ctrl, `c` and try again.
4. `cat /tmp/lix-ty`, then Tab, which completes it to `lix-typed`, then Enter (this tests Tab).
5. Up three times to get the `echo` line back, Left five times, then Ctrl, `a` to go to the
   start of the line, then Ctrl, `c` to drop it (this tests the arrows and Ctrl).
6. Leave the window open and say so.

On the devbox, `tmux capture-pane -p -t main` shows the window as typed, and
`cat /tmp/lix-typed` should print `typed by touch on lix`. Passes if every step did what it
says. Then close the window with `tmux kill-window -t main:1` (or whichever window step 1 opened).
