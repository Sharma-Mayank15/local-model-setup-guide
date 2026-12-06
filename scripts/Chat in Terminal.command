#!/bin/bash
# Double-click: chat with Qwen right in the Terminal. Type /bye to quit, /set think for thinking mode.
echo "Chatting with Qwen 3.5 (local). Type /bye to quit · /set think = thinking on · /set nothink = off"
/Applications/Ollama.app/Contents/Resources/ollama run qwen3.5-9b --think=false
