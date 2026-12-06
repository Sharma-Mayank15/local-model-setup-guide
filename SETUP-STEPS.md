# How this local Qwen setup was built, step by step

_Built 5–6 Dec 2026 on a MacBook Air (Apple M5, 16 GB, macOS 26.5)._
For day-to-day use see **README.md**. For full details and troubleshooting see **GUIDE.md**.

---

## Part 1: Choosing the model
1. **Checked the Mac:** MacBook Air with an M5 chip, 16 GB memory and macOS 26.5. All AI work runs on the M5's graphics chip (GPU).
2. **Picked the model:** Qwen 3.5, 9 billion parameters, compressed to 4-bit (a format called Q4_K_M). It's about 6 GB, so it fits in 16 GB with room for other apps. Bigger Qwen models would make the Mac slow.
3. **Dropped Amazon Ergo:** it's far too big for any laptop (about 626 GB), and Ollama's cloud version costs money.

## Part 2: Installing and running it
4. **Ollama:** installed and signed in to Ollama (`/Applications/Ollama.app`), the free app that runs AI models on the Mac.
5. **Downloaded Qwen from Hugging Face** through Ollama:
   ```bash
   ollama pull hf.co/unsloth/Qwen3.5-9B-GGUF:Q4_K_M
   ```
6. **Created a short name, `qwen3.5-9b`,** for the same model, with 16K tokens of chat memory built in. It uses no extra disk space. Everything (dashboard, VS Code, Terminal) uses this one name, so only one copy loads into memory. The recipe is in `model/Modelfile`:
   ```bash
   ollama create qwen3.5-9b -f model/Modelfile
   ```
7. **Tested it:** about 22–26 tokens per second, all on the GPU, and it works with no internet. Qwen "thinks" before every answer by default, which is slow, so fast mode (thinking off) is the default everywhere, with thinking available when wanted.

## Part 3: VS Code
8. **Connected the Continue extension** to the local Qwen. Settings are in `~/.continue/config.yaml` (the old settings are backed up next to it). It has three modes:
   - **Fast:** chat and code edits.
   - **Thinking:** for hard problems.
   - **Autocomplete:** grey suggestions as you type.
9. **Shortcuts and extras:**
   - Cmd+L opens the chat, Cmd+I edits code, and Tab accepts a suggestion.
   - Type `/` for the shortcuts `/explain`, `/tests`, `/review`, `/docs` and `/simplify`.
   - One-click tasks are in Terminal → Run Task (settings in `.vscode/` here).

## Part 4: The dashboard
10. **Built a web dashboard** (`dashboard/`):
    - **Chat:** with Copy and Retry buttons and a "Think deeper" switch.
    - **Saved chats:** continue any chat; each shows how much chat memory is left.
    - **Analytics:** tokens, speed, wait time, devices and money saved.
    - **System:** live GPU, CPU, memory, battery and temperature, plus the Mac's specs.
    - **Help:** quick start and troubleshooting.
11. **Fixed issues found while testing:**
    - maths answers showing raw code symbols (LaTeX)
    - numbered lists restarting at 1
    - charts growing taller each time they redrew
    - the chat memory count including Qwen's thinking
    - the long Analytics page on the phone, now compact with tabs

## Part 5: Phone access from anywhere
12. **Tailscale** links the phone and Mac privately and encrypted, over any internet. Mac: `<mac-tailscale-ip>`. Phone: Android phone.
13. **Password:** other devices must enter the dashboard password (in `dashboard/.password`).
14. **Phone address:** http://<mac-tailscale-ip>:8765 from anywhere (any city), while the Mac is on, awake and online.

## Part 6: Running by itself
15. **Auto-start:** Ollama, Tailscale and the dashboard start at login. The dashboard restarts itself if it crashes (`~/Library/LaunchAgents/com.local.qwen-dashboard.plist`).
16. **Stays loaded:** the model stays in memory for 30 minutes after use, so replies start quickly, then unloads itself to free memory.

## Part 7: The project folder
17. It contains:
    - **README.md:** start here.
    - **GUIDE.md:** the full guide, including troubleshooting.
    - **SETUP-STEPS.md:** this file.
    - **Qwen.code-workspace:** opens everything in VS Code.
    - **dashboard/:** the dashboard code (see below).
    - **model/Modelfile:** the recipe for the `qwen3.5-9b` name.
    - **scripts/:** double-click helpers: Status Check, Open Dashboard, Restart Dashboard, Chat in Terminal.
    - **examples/:** Python, OpenAI SDK and curl examples, all tested.
    - **design-concepts/:** the holographic dashboard design mockup (not in use).
    - **archive/:** the first version of the dashboard and the first setup notes (kept for reference, not in use).

### Where the dashboard runs from
The installer copies `dashboard/` to `~/QwenDashboard` and runs it from there. macOS blocks background services from reading the Desktop and Documents folders, so the auto-started dashboard can't run from those. Edit `~/QwenDashboard/index.html` and reload the page to see changes. Changes to `server.py` need **scripts/Restart Dashboard.command**.

## Result
A free, private AI model on this Mac with no usage limit. Use it in four places: VS Code, the browser dashboard, the phone, and Terminal or your own code.
