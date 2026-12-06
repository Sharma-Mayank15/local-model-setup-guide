# Local Qwen on your MacBook Air — Setup Guide

## Your machine
| | |
|---|---|
| Model | MacBook Air (Mac17,3) |
| Chip | Apple M5, 10 cores (4 performance + 6 efficiency) |
| Memory | 16 GB unified (RAM is shared with the GPU) |
| Disk | 460 GB, ~340 GB free |
| macOS | 26.5.1 |

## What was installed
| Item | Detail |
|---|---|
| **Ollama 0.40.21** | `/Applications/Ollama.app`, downloaded from ollama.com and notarized by Apple (developer: Infra Technologies, Inc). Runs llama.cpp + Apple Metal GPU under the hood. |
| **Model** | `hf.co/unsloth/Qwen3.5-9B-GGUF:Q4_K_M` (~5.7 GB), downloaded straight from Hugging Face |
| **Model storage** | `~/.ollama/models` |
| **Local API** | `http://localhost:11434`, only reachable from your own Mac |

### Test results (5 Dec 2026)
| Test | Result |
|---|---|
| Download from Hugging Face | Done, checksum verified |
| Python prime-number function | Correct code |
| Generation speed | **23–26 tokens/sec**, 100% on the GPU (Metal) |
| First-load time | ~4 seconds |
| Memory used at 16K context | ~6.1 GB, with ~24% of system memory still free |
| Ollama chat API (used by Continue) | Working |
| OpenAI-compatible API (`/v1`) | Working |

### Why this model
- **Qwen3.5-9B** is the strongest recent Qwen size that runs comfortably on 16 GB.
- **Q4_K_M** is a 4-bit quantization. It uses about 6–7 GB of RAM while running, which leaves room for macOS, your browser and your editor. It keeps most of the full model's quality.
- **Too big for this Mac:** Qwen3.6/3.8-27B and the 35B models. macOS lets the GPU use only about 11–12 GB of 16 GB, so those would need very low 2–3-bit quantizations and would be slow, or would swap memory.
- **Other options from the same repo:**
  - `Q5_K_M` (6.6 GB): slightly better quality.
  - `Q3_K_M` (4.7 GB): lighter and faster.
  - `Qwen3.5-4B` (`hf.co/unsloth/Qwen3.5-4B-MTP-GGUF`): if you want more speed.

## One-time step for you
Ollama's `ollama` command isn't on your terminal PATH yet. Run this once:
```bash
echo 'export PATH="/Applications/Ollama.app/Contents/Resources:$PATH"' >> ~/.zshrc && source ~/.zshrc
```
Instead, you can open the Ollama menu-bar icon → Settings and let it install the CLI. It will ask for your Mac password.

## Daily use

**Chat in the terminal**
```bash
ollama run hf.co/unsloth/Qwen3.5-9B-GGUF:Q4_K_M
```
Type `/bye` to exit, or `/?` for help.

**Give it a short name** (optional)
```bash
ollama cp hf.co/unsloth/Qwen3.5-9B-GGUF:Q4_K_M qwen
ollama run qwen
```

**Chat in a window:** open the Ollama app (it has its own chat UI) and pick the Qwen model.

**Useful commands**
```bash
ollama list          # models you have
ollama ps            # what's loaded in memory right now
ollama stop qwen     # unload from RAM
ollama rm <model>    # delete a model
```

## Is it free? How much can I use?
- **Completely free.** Qwen3.5 is open-weight under the Apache 2.0 license, so commercial use is fine too, and Ollama is free.
- **No token limits, no quotas, no bill, no account needed.** You can use it as much as you like. The only "cost" is your Mac's electricity and battery.
- **The real limit is the context window:** how much text the model can see in one conversation. It's set to **16,384 tokens** (roughly 12,000 words). When a chat gets that long, older messages drop out, so start a new chat.
- **Speed limit:** about 22–26 tokens/sec on this Mac.
- A token is about ¾ of an English word.

## Dashboard: chat + live GPU / token stats
The folder `qwen-dashboard/` has a small local web app with a chat on the left and live stats on the right:
- GPU usage % with a 60-second graph, and GPU memory
- Ollama's CPU use and system memory
- Which model is loaded, and whether it's on the GPU
- For each reply: speed (tokens/sec), time to first word, input and output tokens, context window used
- Session totals for input and output tokens, plus cost (always $0.00)
- Thinking-mode toggle, Stop button, New chat button

Start it (Ollama must be running), then open **http://localhost:8765** in any browser:
```bash
python3 ~/QwenDashboard/server.py
```
Press `Ctrl+C` in the terminal to stop it. It uses only built-in Python, so there's nothing to install, and it works offline.

## Use it from your phone (your Mac is the server)
The dashboard accepts connections from other devices, protected by a password:
- **Password:** saved in `qwen-dashboard/.password` and printed when the server starts. Any username works.
- **This Mac** never asks for the password.
- **Phone layout:** the chat fills the screen, a live "GPU %" sits in the top bar, and the **Stats** button opens the full stats panel.

**On the same Wi-Fi:** open `http://<mac-wifi-ip>:8765` on your phone and log in with the password. That IP is your Mac's Wi-Fi address; the server prints the current one when it starts. If macOS asks whether Python may accept incoming connections, click **Allow**.

**From anywhere (mobile data, office, another city): use Tailscale.** It's free, private and encrypted, so nothing is exposed to the public internet.
1. Install **Tailscale** on the Mac (Mac App Store or tailscale.com) and on your phone (App Store / Play Store).
2. Sign in on both with the same account (Google, Apple, Microsoft or GitHub).
3. Restart the dashboard. It prints the `Tailscale (anywhere)` address. It looks like `http://100.x.x.x:8765`. Open it on your phone from anywhere.
   - Connected devices: each device gets a 100.x.x.x address.
   - The Tailscale app on the phone must be switched **on**.

**Keeping it up 24 hours:**
- Keep the Mac **plugged in** with the **lid open**. A MacBook sleeps when the lid closes unless an external display is connected.
- Go to System Settings → Battery → Options and turn on **"Prevent automatic sleeping on power adapter when the display is off"**.
- Ollama starts automatically at login. The dashboard server must also be running: `python3 ~/QwenDashboard/server.py`, or set it to auto-start.

## Auto-start (set up 5 Dec 2026)
The dashboard starts on its own every time you log in to the Mac, and restarts itself if it crashes.

| What | Where |
|---|---|
| Dashboard files | `~/QwenDashboard/` (`server.py`, `index.html`, `.password`) |
| Log | `~/QwenDashboard/server.log` |
| Auto-start entry | `~/Library/LaunchAgents/com.local.qwen-dashboard.plist` |
| Phone (anywhere, via Tailscale) | `http://<mac-tailscale-ip>:8765` |
| Phone (home Wi-Fi) | `http://<mac-wifi-ip>:8765` |

Ollama and Tailscale also start at login. So after you turn the Mac on and log in, everything comes up with nothing to run.

Useful commands:
```bash
# restart the dashboard (e.g. after changing the password or code)
launchctl kickstart -k gui/$(id -u)/com.local.qwen-dashboard

# turn auto-start OFF
launchctl bootout gui/$(id -u)/com.local.qwen-dashboard && rm ~/Library/LaunchAgents/com.local.qwen-dashboard.plist

# check it's running
launchctl print gui/$(id -u)/com.local.qwen-dashboard | grep state
```
To change the password, edit `~/QwenDashboard/.password`, then run the restart command.

## Use it in VS Code (set up for you)
- **Extension:** **Continue** (free, open source) is installed in VS Code.
- **Config:** `~/.continue/config.yaml` points it at the local Qwen model through Ollama.

How to use it:
1. Open VS Code, then click the **Continue** icon in the left sidebar. If you don't see it, press `Cmd+L`.
2. The model dropdown at the bottom of the chat box should show **Qwen3.5 9B (local)**. Ask anything there.
3. To ask about code, select it and press `Cmd+L`. To edit code in place, select it and press `Cmd+I`, then describe the change.
4. Autocomplete: grey suggestions appear as you type. Press `Tab` to accept.
5. If Continue shows a sign-in screen, choose to **skip** or use local models. You don't need an account.

Ollama must be running (llama icon in the menu bar) for this to work. It starts automatically after login once you've opened it.

## Use it from your code (OpenAI-compatible API)
Ollama serves an OpenAI-style API, so most tools and SDKs work by changing only the base URL.

```bash
curl http://localhost:11434/v1/chat/completions -H "Content-Type: application/json" -d '{
  "model": "hf.co/unsloth/Qwen3.5-9B-GGUF:Q4_K_M",
  "messages": [{"role":"user","content":"Hello!"}]
}'
```
Python (`pip install openai`):
```python
from openai import OpenAI
client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")  # key is ignored
r = client.chat.completions.create(
    model="hf.co/unsloth/Qwen3.5-9B-GGUF:Q4_K_M",
    messages=[{"role": "user", "content": "Explain recursion in one line"}],
)
print(r.choices[0].message.content)
```
In VS Code extensions (Continue, Cline and others), Open WebUI or LangChain, choose **Ollama** as the provider, or use OpenAI-compatible with base URL `http://localhost:11434/v1`.

## Offline vs online
- **Offline:** everything above works with no internet. The model runs entirely on your Mac and nothing is sent anywhere.
- **Online** is only needed to download new models (`ollama pull ...`) and to update Ollama.
- **Optional:** Ollama also offers "cloud" models (names ending in `-cloud`). Those run on Ollama's servers and need an account. They are separate and you don't need them.

## What about Amazon Ergo?
Ergo (Amazon, released 1 Dec 2026) is open-weight and free to download, but it **can't run on this Mac**:
- It has 1.1 trillion parameters. The smallest build is about 626 GB, which needs data-center GPUs.
- `Amazon-FMR/Ergo-dspark` (3B) is a speculative-decoding *draft* helper. It only speeds up the full model and can't run by itself.
- `ollama run ergo:cloud` runs Ergo on Ollama's servers, but on 5 Dec 2026 it returned **"402 Payment Required"**, so it needs an Ollama paid plan or credits.
- Amazon Bedrock offers it at $1 per million input tokens and $3 per million output tokens.

If you pay for Ollama cloud later, add Ergo to VS Code by putting this under `models:` in `~/.continue/config.yaml`:
```yaml
  - name: Amazon Ergo (cloud)
    provider: ollama
    model: ergo:cloud
    roles: [chat, edit]
```

## Tips for a 16 GB Air
- Close heavy apps (lots of Chrome tabs, Docker) when you run the model.
- The MacBook Air has no fan, so long sessions can make it warm and a bit slower. That's normal.
- Ollama unloads the model from memory after about 5 minutes idle. You can quit it from the menu bar to free everything.
- Qwen3.5 can "think" before answering. For faster, shorter replies type `/set nothink` in a chat, or send `"think": false` in API calls.

## Using llama.cpp directly instead (optional)
Ollama already bundles llama.cpp. If you later want raw llama.cpp, install it with Homebrew (`brew install llama.cpp`; Homebrew itself isn't installed yet), then:
```bash
llama-server -hf unsloth/Qwen3.5-9B-GGUF:Q4_K_M --port 8080
```
That gives you a web UI at http://localhost:8080 and the same OpenAI-style API.
