#!/bin/bash
# One-step installer: local Qwen 3.5 9B + web dashboard on an Apple Silicon Mac.
#
#   ./install.sh              model + dashboard + auto-start at login
#   ./install.sh --vscode     also set up the Continue extension for VS Code
#
# Safe to run again: keeps your chats, password and existing VS Code config.
set -e
cd "$(dirname "$0")"
REPO="$(pwd)"
DEST="$HOME/QwenDashboard"
LABEL="com.local.qwen-dashboard"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
OLLAMA=/Applications/Ollama.app/Contents/Resources/ollama
command -v ollama >/dev/null 2>&1 && OLLAMA="$(command -v ollama)"

say()  { printf "\n\033[1;36m==>\033[0m %s\n" "$1"; }
fail() { printf "\n\033[1;31mError:\033[0m %s\n" "$1"; exit 1; }

[ "$(uname)" = "Darwin" ] || fail "This installer is for macOS."
[ "$(uname -m)" = "arm64" ] || echo "Warning: not an Apple Silicon Mac. It will work, but slowly."

say "1/5 Checking Ollama"
[ -x "$OLLAMA" ] || fail "Ollama not found. Install it from https://ollama.com/download, open it once, then run this again."
if ! curl -s --max-time 2 localhost:11434/api/version >/dev/null; then
  open -a Ollama 2>/dev/null || open /Applications/Ollama.app
  for i in $(seq 1 20); do curl -s --max-time 1 localhost:11434/api/version >/dev/null && break; sleep 1; done
fi
curl -s --max-time 2 localhost:11434/api/version >/dev/null || fail "Ollama isn't running. Open the Ollama app, then run this again."
echo "Ollama is running."

say "2/5 Downloading Qwen 3.5 9B (about 6 GB, first time only)"
"$OLLAMA" pull hf.co/unsloth/Qwen3.5-9B-GGUF:Q4_K_M
"$OLLAMA" create qwen3.5-9b -f model/Modelfile
echo "Model ready as: qwen3.5-9b"

say "3/5 Installing the dashboard to $DEST"
mkdir -p "$DEST/data/chats"
cp dashboard/server.py dashboard/index.html dashboard/README.md "$DEST/"
echo "Copied. Your chats and password (if any) were left untouched."

say "4/5 Starting the dashboard automatically at login"
mkdir -p "$HOME/Library/LaunchAgents"
sed "s|__HOME__|$HOME|g" launchagent/$LABEL.plist.template > "$PLIST"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
for i in $(seq 1 15); do curl -s -o /dev/null --max-time 1 localhost:8765/health && break; sleep 1; done
curl -s -o /dev/null --max-time 2 localhost:8765/health || fail "The dashboard didn't start. See $DEST/server.log"
echo "Dashboard running at http://localhost:8765"

say "5/5 VS Code (Continue extension)"
if [ "$1" = "--vscode" ]; then
  mkdir -p "$HOME/.continue"
  if [ -f "$HOME/.continue/config.yaml" ]; then
    cp vscode-continue/config.yaml "$HOME/.continue/config.qwen.yaml"
    echo "You already have ~/.continue/config.yaml, so it was not changed."
    echo "The Qwen config is at ~/.continue/config.qwen.yaml: copy its models into yours."
  else
    cp vscode-continue/config.yaml "$HOME/.continue/config.yaml"
    echo "Installed. In VS Code, install the 'Continue' extension and press Cmd+L."
  fi
else
  echo "Skipped (run ./install.sh --vscode to set it up)."
fi

TS=$(ifconfig | awk '/inet 100\./{print $2; exit}')
WIFI=$(ipconfig getifaddr en0 2>/dev/null || true)
printf "\n\033[1;32mAll done.\033[0m\n\n"
echo "  This Mac:     http://localhost:8765  (no password needed here)"
[ -n "$WIFI" ] && echo "  Same Wi-Fi:   http://$WIFI:8765"
[ -n "$TS" ]   && echo "  Anywhere:     http://$TS:8765  (Tailscale)"
echo "  Other devices log in with any username and the password in:"
echo "    $DEST/.password"
echo
open "http://localhost:8765" 2>/dev/null || true
