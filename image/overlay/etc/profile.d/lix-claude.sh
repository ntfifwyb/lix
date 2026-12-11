# Claude Code: the user's own install (~/.local/bin), and Alpine's ripgrep (the bundled one is glibc).
PATH="$HOME/.local/bin:$PATH"
export USE_BUILTIN_RIPGREP=0
