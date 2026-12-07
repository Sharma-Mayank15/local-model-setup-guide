# Local AI on your Mac: Qwen 3.5 + Ollama setup guide

Run a capable AI model **entirely on your own Mac**: free, private, offline, and with no usage limits.
This repo gives you everything to set it up in about 15 minutes, plus a polished web dashboard you can also use from your phone.

Tested on a **MacBook Air M5 with 16 GB of memory**, running **Qwen 3.5 9B** at about **22–26 tokens per second** (roughly 17–20 words per second), fully on the GPU.

<p align="center">
  <img src="docs/screenshots/chat.jpg" alt="Dashboard chat screen" width="100%">
</p>

---

## What you get

| | |
|---|---|
| 🧠 **A local AI model** | Qwen 3.5 9B (Apache 2.0 licence) running through [Ollama](https://ollama.com). Nothing you type leaves your computer. |
| 💬 **A web dashboard** | A clear-glass, macOS Tahoe-style design with ChatGPT-style chat, saved chats you can continue, a "chat memory left" meter, analytics and live system health (GPU, CPU, memory, battery, temperature). |
| 📱 **Phone access** | Use your Mac as the AI server and chat from your phone anywhere, privately, through [Tailscale](https://tailscale.com). Password protected. |
| 💻 **VS Code integration** | Chat, edit code and autocomplete with the [Continue](https://continue.dev) extension, all using the same local model. |
| ⚙️ **Runs by itself** | The dashboard starts at login and restarts itself if it crashes. |
| 🧰 **Extras** | Double-click helper scripts, and Python, OpenAI SDK and curl examples. |

No cloud account, API key or subscription is needed. The dashboard uses only Python's standard library: no `pip install`, no Node.

<p align="center">
  <img src="docs/screenshots/analytics.jpg" alt="Analytics page" width="100%">
</p>
<p align="center">
  <img src="docs/screenshots/phone.jpg" alt="Dashboard on a phone, dark mode" width="30%">
  &nbsp;&nbsp;
  <img src="docs/screenshots/phone-light.jpg" alt="Dashboard on a phone, light mode" width="30%">
</p>

### Design

The dashboard follows the clear glass look of macOS Tahoe:
- Panels are see-through over a quiet graphite background (soft silver in light mode). Their edges catch light: a bright rim on top and a faint one below.
- The sidebar floats as its own pane, and on phones the tab bar floats at the bottom.
- Light and dark mode follow your device's setting.
- The glass is made from fills, gradients and edge highlights instead of live blur. Live blur redraws on every stats refresh and can tie up the GPU, which slows Qwen down. Real blur is kept for pop-ups only, so the dashboard uses almost no GPU while idle.

---

## Requirements

- A Mac with **Apple Silicon** (M1 or newer). Intel Macs work but are much slower.
- **16 GB of memory** recommended for the 9B model. See [Other Macs](#other-macs-and-other-models) for 8 GB or 32 GB+.
- About **8 GB of free disk space**.
- **macOS 13 or newer**, with the Python 3 that comes with macOS (`/usr/bin/python3`).

---

## Quick start (one command)

1. **Install Ollama** from <https://ollama.com/download> and open it once (a llama icon appears in the menu bar).
2. **Download this repo and run the installer:**
   ```bash
   git clone https://github.com/Sharma-Mayank15/local-model-setup-guide.git
   cd local-model-setup-guide
   ./install.sh            # add --vscode to also set up VS Code
   ```
3. Your browser opens **http://localhost:8765**. Type a message, and that's it.

The installer:
1. Downloads the model (about 6 GB, first time only).
2. Creates a short model name, `qwen3.5-9b`.
3. Copies the dashboard to `~/QwenDashboard`.
4. Sets it to start at login.
5. Prints the addresses to use from other devices.

It's safe to run again: it never deletes your chats or password.

> The dashboard lives in `~/QwenDashboard` rather than in your Desktop or Documents folder on purpose: macOS blocks background services from reading those folders.

---

## Manual setup (if you'd rather see each step)

```bash
# 1. Download the model from Hugging Face through Ollama
ollama pull hf.co/unsloth/Qwen3.5-9B-GGUF:Q4_K_M

# 2. Give it a short name with 16K tokens of chat memory (no extra disk space)
ollama create qwen3.5-9b -f model/Modelfile

# 3. Try it in the terminal (--think=false gives fast answers)
ollama run qwen3.5-9b --think=false

# 4. Run the dashboard
python3 dashboard/server.py        # then open http://localhost:8765
```

If the `ollama` command isn't found, use `/Applications/Ollama.app/Contents/Resources/ollama`, or add it to your PATH:
```bash
echo 'export PATH="/Applications/Ollama.app/Contents/Resources:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

To start the dashboard automatically at login, `install.sh` fills in `launchagent/com.local.qwen-dashboard.plist.template` and loads it with `launchctl`.

---

## Use it from your phone (anywhere)

Your Mac does the work; your phone only shows the page.

1. Install **Tailscale** on the Mac and on the phone, and sign in to the **same account** on both. Each device gets a private `100.x.x.x` address.
2. On the phone, open `http://<your-mac-tailscale-ip>:8765`. `install.sh` and `scripts/status.sh` print this address.
3. Log in with **any username** and the password in `~/QwenDashboard/.password`. A random one is created on first run; edit the file to change it, then restart the dashboard.

On the same Wi-Fi, `http://<your-mac-wifi-ip>:8765` also works without Tailscale.

**To keep it reachable 24/7:**
- Keep the Mac plugged in, with the lid open.
- Turn on System Settings → Battery → Options → *Prevent automatic sleeping on power adapter when the display is off*.

**Tip:** in Chrome on Android, use ⋮ → *Add to Home screen* to open it like an app.

---

## VS Code

1. Install the **Continue** extension.
2. Run `./install.sh --vscode`, or copy `vscode-continue/config.yaml` to `~/.continue/config.yaml`.
3. Pick a model in Continue's dropdown:

| Model | Use it for |
|---|---|
| **Qwen 3.5 9B · Fast** | Everyday questions and edits. Answers start in about a second. |
| **Qwen 3.5 9B · Thinking** | Hard bugs and algorithms. Reasons first (30–60 s). |
| **Qwen 3.5 9B · Autocomplete** | Grey suggestions as you type. |

**Shortcuts:** `Cmd+L` chat · `Cmd+I` edit the selected code · `Tab` accept a suggestion · type `/` for `/explain`, `/tests`, `/review`, `/docs` and `/simplify`.

---

## Use it from your own code

Ollama offers an **OpenAI-compatible API**, so most AI tutorials and apps work by changing two settings:

```python
from openai import OpenAI
client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")   # the key is ignored
r = client.chat.completions.create(
    model="qwen3.5-9b",
    messages=[{"role": "user", "content": "Explain recursion in one paragraph"}],
    reasoning_effort="none",          # fast mode; remove it to let Qwen think first
)
print(r.choices[0].message.content)
```

More in [`examples/`](examples): a streaming chat with no dependencies (`chat_stream.py`), the OpenAI SDK (`openai_sdk.py`) and curl (`curl_examples.sh`).

---

## Good to know

- **"Thinking" mode:** Qwen 3.5 reasons step by step before answering *by default*, which can take 30–60 seconds. Everything here defaults to fast mode. Turn on **Think deeper** in the dashboard, or pick the Thinking model in VS Code, for maths, logic and planning.
- **Chat memory (context):** each chat holds 16,384 tokens (about 12,000 words). The dashboard shows how much is left. Start a new chat when it's nearly full. 32K is available in Settings but uses about 1.5 GB more memory.
- **One copy in memory:** the dashboard, VS Code and terminal all use the same `qwen3.5-9b` name, so the model loads once (about 6 GB). It unloads itself after 30 minutes idle.
- **Cost:** $0. The dashboard estimates what the same usage would cost on a paid cloud API, just for comparison.

---

## Other Macs and other models

The model is set in one line of [`model/Modelfile`](model/Modelfile). Any GGUF model on Hugging Face works:

```text
FROM hf.co/<user>/<model>-GGUF:<quantization>
PARAMETER num_ctx 16384
```

| Your Mac's memory | Suggestion |
|---|---|
| 8 GB | A smaller model (about 4B parameters or fewer) at Q4_K_M, and a lower `num_ctx` such as 8192. |
| 16 GB | The 9B model at Q4_K_M, as used here. |
| 32 GB or more | A larger Qwen model (for example 27B–35B) at Q4_K_M. |

After editing, run `ollama create qwen3.5-9b -f model/Modelfile` again (or choose a new name and pick it in the dashboard's Settings).

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Red dot or "engine is off" | Open the **Ollama** app. |
| Dashboard doesn't load | Run `scripts/Restart Dashboard.command`, then check `~/QwenDashboard/server.log`. |
| Phone can't connect | Is Tailscale on for **both** devices? Is the Mac awake, with the lid open? Run `scripts/status.sh`. |
| Answers are slow | Turn off Think deeper, close heavy apps, and check System → Memory in the dashboard (high swap means slow). |
| VS Code gives no answer | Is Ollama running? Pick "Qwen 3.5 9B · Fast" in Continue, then reload the VS Code window. |
| The Mac feels slower | The model uses about 6 GB while loaded. Run `ollama stop qwen3.5-9b` (it reloads on next use). |

---

## What's in this repo

```
├── install.sh / uninstall.sh   one-step setup and removal
├── LICENSE                     MIT
├── dashboard/                  the web app: server.py (standard library only) + index.html
├── model/Modelfile             model recipe (which model, how much chat memory)
├── launchagent/                auto-start at login (template)
├── vscode-continue/            Continue extension config for VS Code
├── scripts/                    double-click helpers: status, open, restart, terminal chat
├── examples/                   Python, OpenAI SDK and curl examples
├── GUIDE.md                    the complete guide
├── SETUP-STEPS.md              how this setup was built, step by step
├── design-concepts/            an alternative "holographic" dashboard design (mockup)
└── archive/                    the first version of the dashboard, kept for reference
```

---

## Privacy and security

- Everything runs locally. Ollama listens only on your Mac (`localhost:11434`). Keep Ollama's "Expose to network" setting **off**.
- The dashboard asks other devices for a password. Requests from the Mac itself skip it.
- Your chats are stored as plain JSON in `~/QwenDashboard/data/`. Back up or delete that folder as you like.
- Tailscale traffic is end-to-end encrypted, and nothing is exposed to the public internet.

---

## Uninstall

```bash
./uninstall.sh      # removes auto-start; prints how to remove the model and data
```

## License

The code and guides in this repo are under the [MIT License](LICENSE): use, change and share them freely.
The Qwen 3.5 model isn't included here; Ollama downloads it from Hugging Face, and it has its own licence (Apache 2.0).

## Credits

Built with [Ollama](https://ollama.com), [Qwen 3.5](https://huggingface.co/Qwen) by the Qwen team (Apache 2.0), GGUF builds by [Unsloth](https://huggingface.co/unsloth), [Continue](https://continue.dev) and [Tailscale](https://tailscale.com).
