# Qwen on your Mac: complete guide

_Set up 5 Dec 2026 · MacBook Air M5 · 16 GB · macOS 26.5.1_

---

## 1. The big picture

```
 ┌───────────── Your phone (anywhere) ─────────────┐
 │  Chrome → http://<mac-tailscale-ip>:8765            │
 └──────────────────┬──────────────────────────────┘
                    │  Tailscale (private, encrypted)
 ┌──────────────────▼──────────── Your Mac ─────────────────────────────┐
 │                                                                      │
 │  Dashboard  (~/QwenDashboard, port 8765, password-protected)         │
 │     chat · saved chats · analytics · system health                   │
 │            │                                                         │
 │  VS Code ──┼── Continue extension (Cmd+L / Cmd+I / autocomplete)     │
 │            │                                                         │
 │  Terminal / Python / any OpenAI-style app                            │
 │            │                                                         │
 │            ▼                                                         │
 │  Ollama  (the engine, port 11434, this Mac only)                     │
 │            ▼                                                         │
 │  Qwen 3.5 9B  (Q4_K_M, 6.1 GB, runs 100% on the Apple M5 GPU)        │
 └──────────────────────────────────────────────────────────────────────┘
```

Everything runs on the Mac. The phone only shows the page; the Mac does the thinking.

---

## 2. What's installed and where

| Part | What it is | Location |
|---|---|---|
| **Ollama 0.40.21** | Free engine that runs AI models (uses llama.cpp + Apple Metal) | `/Applications/Ollama.app` |
| **Qwen 3.5 9B (Q4_K_M)** | The AI model, downloaded from Hugging Face (`unsloth/Qwen3.5-9B-GGUF`) | `~/.ollama/models` (6.1 GB) |
| **`qwen3.5-9b`** | Short name for the same model with 16K memory built in. **Use this name everywhere** | (alias, no extra disk) |
| **Dashboard** | Web app: chat, saved chats, analytics, system | `~/QwenDashboard/` (also `dashboard/` here) |
| Dashboard auto-start | Starts the dashboard at login and restarts it if it crashes | `~/Library/LaunchAgents/com.local.qwen-dashboard.plist` |
| Dashboard data | Saved chats + usage log | `~/QwenDashboard/data/` |
| Dashboard password | Your phone/remote login | `~/QwenDashboard/.password` |
| **Continue** (VS Code) | AI chat, edit and autocomplete inside VS Code | config: `~/.continue/config.yaml` |
| **Tailscale** | Private network so your phone can reach the Mac from anywhere | `/Applications/Tailscale.app` |

**Why this model:** 9B at 4-bit is the strongest recent Qwen that fits comfortably in 16 GB alongside your apps. 27B/35B models would need 2–3-bit compression and would swap or crawl on 16 GB.

**Licence and cost:** Qwen 3.5 is Apache 2.0 (free, commercial use OK). Ollama, Continue and Tailscale (personal) are free.

---

## 3. The dashboard

Open: **http://localhost:8765** on the Mac · **http://<mac-tailscale-ip>:8765** on the phone (Tailscale on) · **http://<mac-wifi-ip>:8765** on the same Wi-Fi.
Login from other devices: any username + the password in `dashboard/.password`.

| Page | What you get |
|---|---|
| **Chat** | ChatGPT-style chat with formatted answers, code blocks with a Copy button, Retry, and a **Think deeper** switch. The **ring at the top** shows how much of this chat's memory is left. A warning appears at 75%. |
| **All chats** | Every conversation, **shared between Mac and phone**. Search, pin, rename, delete, and **Continue** any chat. Each card shows memory used / left. |
| **Analytics** | Replies, tokens written/read, average speed, typical wait, busy time, money saved vs a paid API, tokens per day (14 days), activity by hour, speed trend, devices, connection type, GPU per reply, and a table of every reply. Switch Today / 7 days / All time. |
| **System** | Plain-language health banner. Live GPU, CPU and memory graphs, battery, temperature, storage, engine status (loaded model, % on GPU, unload timer), model details, full Mac specs, and copyable addresses for the phone. |
| **Help** | Quick start, phone setup, what "memory" means, privacy, troubleshooting, glossary. |

**Settings** (gear / sliders icon): model, chat memory size (8K / 16K / 32K), Think deeper by default, and **Show technical details** (adds tokens read, swap, CPU, quantization and more).

**On the phone:** use the bottom tabs. In Chrome, ⋮ → **Add to Home screen** opens it like an app.

### "Memory" (context) explained
Each chat can hold **16,384 tokens** (≈ 12,000 words). Qwen re-reads the whole chat each time, so the chat fills as it grows. When it's nearly full, Qwen forgets the oldest messages, so start a **New chat**. 32K is possible in Settings but uses ~1.5 GB more RAM.

### Think deeper (thinking mode)
Qwen writes out its reasoning first (you can tap to watch), then answers. It's much better for maths, logic and planning, but often takes 30–60 s. Off = fast answers.

---

## 4. VS Code (Continue)

Open this folder in VS Code: double-click **`Qwen.code-workspace`**. Or open any project; Continue works everywhere.

### Shortcuts
| Keys | Does |
|---|---|
| **`Cmd+L`** | Open the Continue chat (with selected code attached) |
| **`Cmd+I`** | Edit the selected code in place. Describe the change |
| **`Tab`** | Accept a grey autocomplete suggestion |
| **`Shift+Cmd+Enter`** / **`Shift+Cmd+Backspace`** | Accept / reject a suggested change |
| **`Cmd+K Cmd+A`** | Turn autocomplete on/off |

### The three models (pick in the dropdown under the chat box)
| Model | Use it for |
|---|---|
| **Qwen 3.5 9B · Fast** (default) | Everyday coding questions, edits, explanations. Answers start in about a second |
| **Qwen 3.5 9B · Thinking (slower)** | Hard bugs, algorithms, design questions. Thinks first (30–60 s) |
| **Qwen 3.5 9B · Autocomplete** | Grey-text suggestions as you type (automatic) |

All three use the same `qwen3.5-9b` copy in memory, so switching costs nothing.

### Built-in prompts (type `/` in the chat)
`/explain` · `/tests` · `/review` · `/docs` · `/simplify`

### Add context (type `@` in the chat)
`@Files` · `@Current File` · `@Open files` · `@Code` · `@Git Diff` · `@Terminal` · `@Problems` · `@Folder` · `@Codebase` · `@Docs`

### One-click tasks (Terminal → Run Task…)
Status check · Open dashboard · Restart dashboard · Chat in terminal (fast / thinking) · Run Python example · Run curl examples · Show loaded models · Unload model (free memory) · View dashboard log · Edit VS Code AI config.

### First time
If Continue shows a sign-in screen, skip it or choose local models. No account is needed. The config is already in `~/.continue/config.yaml` (your old one is backed up next to it).

---

## 5. Phone access (your Mac as the server)

1. **Tailscale** must be **on** on both devices. Sign in to the same Tailscale account on both; each device gets a 100.x.x.x address.
2. On the phone open **http://<mac-tailscale-ip>:8765** and log in.
3. This works on mobile data or any Wi-Fi, encrypted end to end. Nothing is exposed to the public internet.

### Keep it reachable 24/7
- Mac **plugged in**, **lid open** (a closed lid makes a MacBook sleep unless an external display is connected).
- System Settings → Battery → Options → **Prevent automatic sleeping on power adapter when the display is off**.
- Ollama, Tailscale and the dashboard **start automatically after you log in**. For power cuts, consider System Settings → Users & Groups → automatic login.

---

## 6. Terminal and your own code

```bash
# chat in Terminal (or double-click scripts/Chat in Terminal.command)
/Applications/Ollama.app/Contents/Resources/ollama run qwen3.5-9b --think=false
```
To get the short `ollama` command, run once:
```bash
echo 'export PATH="/Applications/Ollama.app/Contents/Resources:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

APIs (see `examples/`):
- Native: `POST http://localhost:11434/api/chat` with `{"model":"qwen3.5-9b","think":false,...}`
- OpenAI-compatible: base URL `http://localhost:11434/v1`, model `qwen3.5-9b`, any API key, `reasoning_effort: "none"` for fast answers.

---

## 7. Managing things

| Task | How |
|---|---|
| Check everything | `scripts/Status Check.command` |
| Restart the dashboard | `scripts/Restart Dashboard.command`, or `launchctl kickstart -k gui/$(id -u)/com.local.qwen-dashboard` |
| Change the password | Edit `~/QwenDashboard/.password`, then restart the dashboard |
| Free memory now | VS Code task "Unload model", or `ollama stop qwen3.5-9b` (reloads on next use) |
| Turn dashboard auto-start off | `launchctl bootout gui/$(id -u)/com.local.qwen-dashboard && rm ~/Library/LaunchAgents/com.local.qwen-dashboard.plist` |
| Dashboard log | `~/QwenDashboard/server.log` |
| Reset analytics | Dashboard → Analytics → (technical details on) Reset. The old data is backed up |
| Back up chats | Copy `~/QwenDashboard/data/` |

---

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| Red dot / "engine is off" | Open the **Ollama** app (llama icon in the menu bar) |
| Phone can't connect | Tailscale on for **both** devices? Mac awake and not lid-closed? Run Status Check |
| Dashboard doesn't load | Restart Dashboard. Check `~/QwenDashboard/server.log` |
| Slow answers | Turn off Think deeper; close heavy apps; check System → Memory (swap high = slow) |
| VS Code: no answer | Ollama running? Pick "Qwen 3.5 9B · Fast" in Continue's dropdown; reload the VS Code window |
| Mac got slower | Unload the model (it uses ~6 GB while loaded; it unloads itself after 30 min idle) |

---

## 9. What about Amazon Ergo?
Ergo (1.1 trillion parameters, ~626 GB minimum) can't run on a 16 GB Mac, and Ollama's `ergo:cloud` requires a paid plan. Skipped on purpose.

## 10. Uninstall (if ever)
Remove the auto-start (see section 7), then delete `~/QwenDashboard`, `~/Desktop/Qwen`, `~/.ollama` (models) and `/Applications/Ollama.app`. Uninstall Continue from VS Code's Extensions panel.
