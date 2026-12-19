# SPDX-License-Identifier: AGPL-3.0-only
"""Small loopback client for SparkGlimmer's OpenAI-compatible endpoint."""

import argparse
import json
import urllib.request


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("prompt")
    parser.add_argument("--port", type=int, default=8895)
    parser.add_argument("--max-tokens", type=int, default=256)
    parser.add_argument("--effort", default="xhigh")
    args = parser.parse_args()
    body = {
        "model": "sparkglimmer",
        "messages": [{"role": "user", "content": args.prompt}],
        "max_tokens": args.max_tokens,
        "reasoning_effort": args.effort,
        "stream": False,
    }
    request = urllib.request.Request(
        f"http://127.0.0.1:{args.port}/v1/chat/completions",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=600) as response:
        data = json.load(response)
    message = data["choices"][0]["message"]
    print(message.get("content") or message.get("reasoning_content") or "")


if __name__ == "__main__":
    main()
