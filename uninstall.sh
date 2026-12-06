#!/bin/bash
# Removes the dashboard auto-start. Keeps your chats and the model unless you choose otherwise.
LABEL="com.local.qwen-dashboard"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null
rm -f "$HOME/Library/LaunchAgents/$LABEL.plist"
echo "Dashboard auto-start removed."
echo
echo "Still on your Mac (delete by hand if you want):"
echo "  ~/QwenDashboard              dashboard + your saved chats"
echo "  ollama rm qwen3.5-9b         the short model name"
echo "  ollama rm hf.co/unsloth/Qwen3.5-9B-GGUF:Q4_K_M   the 6 GB model itself"
echo "  /Applications/Ollama.app     the engine"
