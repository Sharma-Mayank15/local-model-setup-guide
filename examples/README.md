# Examples: use local Qwen from your own code

All of these talk to Ollama on this Mac (`http://localhost:11434`). No internet and no API key needed.

| File | What it shows | Run |
|---|---|---|
| `chat_stream.py` | Interactive chat with history, streaming, speed and memory stats. No packages needed | `python3 chat_stream.py` (add `--think` for thinking mode) |
| `openai_sdk.py` | Using the official **OpenAI SDK** with local Qwen (normal + streaming) | `pip3 install openai` then `python3 openai_sdk.py` |
| `curl_examples.sh` | Raw HTTP calls: native API, OpenAI-style API, and via the dashboard | `bash curl_examples.sh` |

In VS Code: **Terminal → Run Task… → "Qwen: Run Python chat example"**.

## The two APIs
- **Native Ollama:** `POST http://localhost:11434/api/chat`, with `"think": false` for fast mode and `"options": {"num_ctx": 16384}`.
- **OpenAI-compatible:** `http://localhost:11434/v1` (model `qwen3.5-9b`, any api_key, `reasoning_effort: "none"` for fast mode).

## JavaScript (browser or Node 18+)
```js
const r = await fetch("http://localhost:11434/api/chat", {
  method: "POST",
  body: JSON.stringify({ model: "qwen3.5-9b", stream: false, think: false,
    messages: [{ role: "user", content: "Hello!" }] })
});
console.log((await r.json()).message.content);
```

## Tips
- Use the model name **`qwen3.5-9b`** everywhere. It's the same single copy the dashboard and VS Code use, so your Mac never loads two.
- Thinking mode (`think: true`) is much slower, but better for maths, logic and tricky bugs.
