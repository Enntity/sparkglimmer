# Engine

SparkGlimmer pins [Atlas](https://github.com/Enntity/atlas) at the commit and
Git tree in [`install/atlas-source.json`](../install/atlas-source.json). The
launcher builds the `spark-server` binary with the `gb10 / muse-glimmer-1.5 /
nvfp4` kernel target and runs `spark serve` against the local checkpoint.

Atlas owns the model parser, weight loader, attention and dense-FFN execution,
KV cache and OpenAI-compatible server. SparkGlimmer owns the product pin,
checkpoint manifest, launcher, process control and receipts.

The text path is:

- `crates/atlas-core/src/config/parsers/muse_glimmer.rs` — nested config,
  layer pattern, per-layer RoPE/NoPE, scaling constants.
- `crates/spark-model/src/weight_loader/muse_glimmer.rs` — NVFP4 MLP and
  lm_head loading, W4A16 attention dequantization, gated Q/G interleave,
  weightless Q/K norm, embedding normalization.
- `crates/spark-server/src/reasoning_parser/` — the `muse` parser for
  recipient-addressed `to=self` / `to=user` blocks.
- `kernels/gb10/muse-glimmer-1.5/MODEL.toml` — target dimensions, sampling
  presets and strict-mode defaults.

The kernel target reuses `laguna-s-2.1`'s compiled SM121 kernel set. The
target-local `MODEL.toml` supplies the Muse Glimmer dimensions and behavior.
