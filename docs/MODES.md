# Strict mode

SparkGlimmer currently exposes one mode: `--mode strict`.

Strict keeps the official Muse Glimmer 1.5 NVFP4 checkpoint as the source of
truth. The MLP and lm_head use the checkpoint's NVFP4 weights directly. The
attention projections are dequantized from the checkpoint's W4A16 NVFP4
tensors to BF16 so the existing gated-attention path can run without a second
quantization step. The KV cache is BF16.

Strict does not re-quantize the target weights, does not use a lossy draft
model, and does not use a reduced vocabulary head. Floating-point reduction
order can still differ from another engine's implementation.

The model's text configuration is:

- 52 dense layers; 39 sliding-window RoPE layers and 13 full-attention NoPE
  layers (three sliding layers followed by one full layer).
- Hidden size 6656, intermediate size 19968, 32 Q heads and 2 KV heads at
  head dimension 128.
- Sliding window 2048; RoPE theta 500000; Q scaling 3.87 after weightless
  Q/K RMSNorm.
- Centered pre/post sublayer RMSNorm weights (`1 + w`), a vanilla final
  RMSNorm (`w`), output multiplier 0.19611613513818404 and a 20.0 tanh
  logit softcap.

Vision, DFlash-2 speculative decoding and multi-lane serving are not part of
this first strict text release.
