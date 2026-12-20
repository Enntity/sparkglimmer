#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-only
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
if [[ ${1:-} == --version ]]; then exec python3 "$root/install/engine.py" --version; fi
if [[ -f "$root/.env" ]]; then
  set -a
  # shellcheck source=/dev/null
  . "$root/.env"
  set +a
fi
export SPARKGLIMMER_HOME=${SPARKGLIMMER_HOME:-"$root/.work"}
work=$SPARKGLIMMER_HOME
weights=${SPARKGLIMMER_WEIGHTS:-"${MODEL_ROOT:-$HOME/models/sparkglimmer}/Muse-Glimmer-1.5-30B-NVFP4"}
atlas=${ATLAS_SOURCE:-"$work/atlas"}
export MODE=${MODE:-strict} PORT=${PORT:-8895} CONTEXT=${CONTEXT:-32768}
export SERVED_MODEL_NAME=${SERVED_MODEL_NAME:-sparkglimmer}
export ATLAS_TARGET_HW=gb10 ATLAS_TARGET_MODEL=muse-glimmer-1.5 ATLAS_TARGET_QUANT=nvfp4
export CUDARC_CUDA_VERSION=13000 CARGO_BUILD_JOBS=${CARGO_BUILD_JOBS:-4}
export CUDA_HOME=${CUDA_HOME:-/usr/local/cuda}
export RUSTUP_HOME=${RUSTUP_HOME:-"$HOME/.local/rust/rustup"}
export CARGO_HOME=${CARGO_HOME:-"$HOME/.local/rust/cargo"}
export PATH="$HOME/.local/rust/cargo/bin:$HOME/.cargo/bin:$CUDA_HOME/bin:$PATH"
export LIBRARY_PATH="/usr/lib/wsl/lib:$CUDA_HOME/lib64/stubs:${LIBRARY_PATH:-}"
export LD_LIBRARY_PATH="/usr/lib/wsl/lib:$CUDA_HOME/lib64:${LD_LIBRARY_PATH:-}"
if [[ -e "$HOME/inkling2/libs/libnccl.so.2" ]]; then
  mkdir -p "$work/lib"
  ln -sfn "$HOME/inkling2/libs/libnccl.so.2" "$work/lib/libnccl.so"
  ln -sfn "$HOME/inkling2/libs/libnccl.so.2" "$work/lib/libnccl.so.2"
  export LIBRARY_PATH="$work/lib:${LIBRARY_PATH:-}"
  export LD_LIBRARY_PATH="$work/lib:${LD_LIBRARY_PATH:-}"
fi
bin="$atlas/target/release/spark"
usage() {
  cat <<'EOF'
./start.sh [--mode strict] [--port N] [--context N]
           [up|stop|status|logs|build|download|verify|test|check|serve|ask "prompt"]
./start.sh --version
EOF
}
while (($#)); do
  case "$1" in
    --mode) MODE=${2:?missing mode}; shift 2 ;;
    --port) PORT=${2:?missing port}; shift 2 ;;
    --context) CONTEXT=${2:?missing context}; shift 2 ;;
    --version) exec python3 "$root/install/engine.py" --version ;;
    -h|--help|help) usage; exit 0 ;;
    *) break ;;
  esac
done
action=${1:-up}
shift || true
[[ $MODE == strict ]] || { echo 'SparkGlimmer currently supports --mode strict only' >&2; exit 2; }
case "$action" in
  status|stop) exec python3 "$root/install/service.py" "$action" ;;
  logs) exec tail -n 100 "$work/service.log" ;;
esac
build_engine() (
  GIT_LFS_SKIP_SMUDGE=1 python3 "$root/install/engine.py" "$atlas"
  cd "$atlas"
  cargo build --locked --release -p spark-server
  cp "$root/install/atlas-source.json" "$work/installed.json"
)
serve_args=("$bin" serve "$weights" --model-name "$SERVED_MODEL_NAME" --port "$PORT"
  --max-seq-len "$CONTEXT" --kv-cache-dtype bf16 --no-tui --bind 127.0.0.1
  --max-num-seqs 1 --max-batch-size 1 --max-prefill-tokens "${PREFILL_TOKENS:-8192}"
  --no-auto-swap)
if [[ ${LAYER_PROFILE:-0} == 1 ]]; then serve_args+=(--profile); fi
if [[ ${DFLASH:-0} == 1 ]]; then
  draft=${DRAFT_MODEL:-"$weights-assistant"}
  serve_args+=(--dflash --draft-model "$draft")
  [[ -n ${DFLASH_GAMMA:-} ]] && serve_args+=(--dflash-gamma "$DFLASH_GAMMA")
  [[ -n ${DFLASH_WINDOW:-} ]] && serve_args+=(--dflash-window-size "$DFLASH_WINDOW")
fi
case "$action" in
  build) build_engine ;;
  download|verify)
    flag=()
    if [[ "$action" == verify ]]; then flag=(--check); fi
    python3 "$root/install/fetch.py" "$weights" "${flag[@]}"
    ;;
  test)
    PYTHONPATH="$root/install" python3 -m unittest discover -s "$root/tests"
    cd "$atlas"
    cargo test --locked --release -p atlas-core muse_glimmer
    cargo test --locked --release -p spark-server --bin spark reasoning_parser::tests::muse
    ;;
  up)
    if [[ ! -x "$bin" ]] || ! cmp -s "$work/installed.json" "$root/install/atlas-source.json"; then
      build_engine
    fi
    python3 "$root/install/fetch.py" "$weights"
    cd "$atlas"
    exec python3 "$root/install/service.py" up "${serve_args[@]}"
    ;;
  serve)
    cd "$atlas"
    exec "${serve_args[@]}"
    ;;
  check)
    cd "$atlas"
    exec "${serve_args[@]}" --check-kernels
    ;;
  ask)
    exec python3 "$root/install/ask.py" "${1:?supply a prompt}" --port "$PORT" "${@:2}"
    ;;
  *) usage >&2; exit 2 ;;
esac
