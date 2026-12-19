# SparkGlimmer

Muse Glimmer 1.5 30B NVFP4 on one NVIDIA DGX Spark, served by
[Atlas](https://github.com/Enntity/atlas). One command builds the pinned
engine, verifies the official checkpoint and starts a local OpenAI-compatible
endpoint.

```bash
git clone https://github.com/Enntity/sparkglimmer.git
cd sparkglimmer
./start.sh
./start.sh status
```

The default server binds to `127.0.0.1:8895`. It currently serves the
**strict text** path: the official NVFP4 MLP and lm_head weights are used as
published, attention projections are dequantized from the checkpoint's
W4A16 NVFP4 tensors, and the KV cache is BF16. Vision, DFlash-2 speculation
and multi-lane serving are follow-up work.

## Commands

| Command | Purpose |
|---|---|
| `./start.sh` | Build, download, verify and start the server |
| `./start.sh build` | Prepare the pinned Atlas checkout and build `spark` |
| `./start.sh download` / `verify` | Fetch or check the pinned checkpoint |
| `./start.sh status` / `logs` / `stop` | Manage the local server |
| `./start.sh serve` | Run in the foreground after setup |
| `./start.sh ask "Explain KV caching"` | Send one chat request |
| `./start.sh test` | Run launcher tests and the Atlas parser tests |
| `./start.sh --version` | Print the product and Atlas pin |

Set `CONTEXT`, `PORT`, `MODEL_ROOT`, `SPARKGLIMMER_WEIGHTS`, `CUDA_HOME` or
`ATLAS_SOURCE` in `.env` (see `.env.example`).

## Strict mode

The checkpoint is `meta-models/Muse-Glimmer-1.5-30B-NVFP4` at revision
`10be8b0abc62ea899ac715f7d9ad29517b203604`. Every file is pinned by SHA-256
in `install/checkpoints.json`. Strict mode does not re-quantize the target
weights. The model's 52 dense layers use 39 sliding-window RoPE layers and
13 full-attention NoPE layers, gated attention, weightless per-head Q/K RMS
normalization, centered pre/post sublayer norms, a vanilla final norm, an
output multiplier and a 20.0 tanh logit softcap.

## API

```bash
curl -sS http://127.0.0.1:8895/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"sparkglimmer","messages":[{"role":"user","content":"Say hello."}],"max_tokens":128}'
```

The endpoint also exposes `GET /health`, `GET /v1/models` and `POST /tokenize`.
Keep it on loopback; it has no authentication.

Chat uses the checkpoint's own `chat_template.jinja` and reasoning effort
`low`, `medium`, `high` or `xhigh` (default `xhigh`). Atlas's `muse` reasoning
parser splits the model's `to=self` reasoning from its `to=user` answer.

## Requirements

- One 128 GB NVIDIA DGX Spark with an idle SM121 GPU.
- Linux, Git, curl, Python 3.12, Rust 1.93.1 and CUDA 13 with SM121 support.
- About 18 GB for the checkpoint and enough disk for the Atlas build.

See [docs/ENGINE.md](docs/ENGINE.md) for the engine path and
[docs/MODES.md](docs/MODES.md) for the strict-mode contract.
