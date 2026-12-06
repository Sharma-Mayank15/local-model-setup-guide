#!/usr/bin/env python3
"""Chat with your local Qwen from Python. No packages needed.

    python3 chat_stream.py            # fast mode
    python3 chat_stream.py --think    # Qwen thinks step by step first (slower)

Type your message and press Enter. Commands: /new (clear history), /bye (quit).
Talks to Ollama on this Mac at http://localhost:11434, so it works offline.
"""
import json
import sys
import time
import urllib.request

URL = "http://localhost:11434/api/chat"
MODEL = "qwen3.5-9b"          # the shared 16K-context alias (same copy VS Code uses)
THINK = "--think" in sys.argv


def chat(messages):
    body = json.dumps({"model": MODEL, "messages": messages, "stream": True, "think": THINK,
                       "options": {"num_ctx": 16384}}).encode()
    req = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    answer, t0, first = "", time.time(), None
    with urllib.request.urlopen(req) as resp:
        for line in resp:
            j = json.loads(line)
            msg = j.get("message", {})
            if msg.get("thinking"):
                print("\033[2m" + msg["thinking"] + "\033[0m", end="", flush=True)
            if msg.get("content"):
                if first is None:
                    first = time.time() - t0
                answer += msg["content"]
                print(msg["content"], end="", flush=True)
            if j.get("done"):
                tps = j["eval_count"] / (j["eval_duration"] / 1e9)
                used = j.get("prompt_eval_count", 0) + j["eval_count"]
                print(f"\n\033[2m[{j['eval_count']} tokens · {tps:.1f} tok/s · "
                      f"memory {used:,}/16,384 used]\033[0m\n")
    return answer


def main():
    print(f"Qwen 3.5 local chat ({'thinking' if THINK else 'fast'} mode). /new = clear, /bye = quit\n")
    history = []
    while True:
        try:
            text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not text:
            continue
        if text == "/bye":
            break
        if text == "/new":
            history = []
            print("(new conversation)\n")
            continue
        history.append({"role": "user", "content": text})
        print("Qwen: ", end="", flush=True)
        try:
            history.append({"role": "assistant", "content": chat(history)})
        except OSError as e:
            print(f"\nCan't reach Ollama ({e}). Is the Ollama app running?\n")
            history.pop()


if __name__ == "__main__":
    main()
