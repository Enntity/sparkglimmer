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
    parser.add_argument("--raw", action="store_true")
    args = parser.parse_args()
    if args.raw:
        url = f"http://127.0.0.1:{args.port}/v1/completions"
        body = {
            "model": "sparkglimmer",
            "prompt": args.prompt,
            "max_tokens": args.max_tokens,
            "add_special_tokens": False,
            "stream": False,
        }
    else:
        url = f"http://127.0.0.1:{args.port}/v1/chat/completions"
        body = {
            "model": "sparkglimmer",
            "messages": [{"role": "user", "content": args.prompt}],
            "max_tokens": args.max_tokens,
            "reasoning_effort": args.effort,
            "stream": False,
        }
    request = urllib.request.Request(
        url,
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=600) as response:
        data = json.load(response)
    choice = data["choices"][0]
    if args.raw:
        print(choice.get("text") or "")
    else:
        message = choice["message"]
        print(message.get("content") or message.get("reasoning_content") or "")


if __name__ == "__main__":
    main()
