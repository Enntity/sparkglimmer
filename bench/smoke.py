# SPDX-License-Identifier: AGPL-3.0-only
"""One-shot streaming smoke benchmark for a running SparkGlimmer server."""

import argparse
import json
import time
import urllib.request


def post(url, body, timeout=600):
    request = urllib.request.Request(
        url, json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    return urllib.request.urlopen(request, timeout=timeout)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8895)
    parser.add_argument("--prompt", default="Write a short Python function that adds two numbers.")
    parser.add_argument("--max-tokens", type=int, default=128)
    parser.add_argument("--effort", default="low")
    args = parser.parse_args()
    base = f"http://127.0.0.1:{args.port}"
    with post(
        base + "/tokenize",
        {
            "model": "sparkglimmer",
            "messages": [{"role": "user", "content": args.prompt}],
            "reasoning_effort": args.effort,
        },
    ) as response:
        ids = json.load(response)["tokens"]
    body = {
        "model": "sparkglimmer",
        "prompt": ids,
        "max_tokens": args.max_tokens,
        "add_special_tokens": False,
        "stream": True,
    }
    start = time.monotonic()
    first = None
    chunks = []
    with post(base + "/v1/completions", body) as response:
        for raw in response:
            line = raw.decode().strip()
            if not line.startswith("data: "):
                continue
            payload = line[6:]
            if payload == "[DONE]":
                break
            event = json.loads(payload)
            choice = event.get("choices", [{}])[0]
            text = choice.get("text", "")
            if text:
                if first is None:
                    first = time.monotonic()
                chunks.append(text)
    end = time.monotonic()
    text = "".join(chunks)
    result = {
        "prompt_tokens": len(ids),
        "output_chars": len(text),
        "ttft_s": None if first is None else first - start,
        "total_s": end - start,
        "text": text,
    }
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
