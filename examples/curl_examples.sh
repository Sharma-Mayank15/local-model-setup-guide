#!/bin/bash
# Call local Qwen from the command line. Run:  bash curl_examples.sh

echo "1) Native Ollama API (fast, no thinking)"
curl -s http://localhost:11434/api/chat -d '{
  "model": "qwen3.5-9b",
  "messages": [{"role": "user", "content": "Say hello in 5 languages, one line each."}],
  "stream": false, "think": false
}' | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['message']['content']); print('tokens:', d['eval_count'])"

echo; echo "2) OpenAI-compatible API (works with any OpenAI client)"
curl -s http://localhost:11434/v1/chat/completions -H "Content-Type: application/json" -d '{
  "model": "qwen3.5-9b",
  "messages": [{"role": "user", "content": "What is the capital of Japan? One word."}],
  "reasoning_effort": "none"
}' | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['choices'][0]['message']['content'])"

echo; echo "3) Through the dashboard (logged in analytics; from a phone add -u any:PASSWORD and the Tailscale IP)"
curl -s http://localhost:8765/chat -d '{
  "model": "qwen3.5-9b", "stream": false, "think": false,
  "messages": [{"role": "user", "content": "One fun fact about octopuses."}]
}' | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['message']['content'])"
