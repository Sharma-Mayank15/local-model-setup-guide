#!/usr/bin/env python3
"""Use local Qwen with the official OpenAI Python SDK, so most AI apps and tutorials work as-is.

    pip3 install openai
    python3 openai_sdk.py

Only two things change compared with the real OpenAI API: base_url and model.
"""
from openai import OpenAI

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")  # key is ignored locally

resp = client.chat.completions.create(
    model="qwen3.5-9b",
    messages=[
        {"role": "system", "content": "You are a concise assistant."},
        {"role": "user", "content": "Give me 3 tips for writing clean Python."},
    ],
    temperature=0.4,
    reasoning_effort="none",   # "none" = fast; remove this line to let Qwen think first
)
print(resp.choices[0].message.content)
print("\nTokens:", resp.usage.prompt_tokens, "in /", resp.usage.completion_tokens, "out")

# Streaming version
print("\n--- streaming ---")
stream = client.chat.completions.create(
    model="qwen3.5-9b",
    messages=[{"role": "user", "content": "Write a haiku about local AI."}],
    reasoning_effort="none",
    stream=True,
)
for chunk in stream:
    print(chunk.choices[0].delta.content or "", end="", flush=True)
print()
