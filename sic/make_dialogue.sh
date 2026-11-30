#!/bin/bash
# Usage: SPEC=/abs/dialogue_spec.json OUT=/abs/out.mp4 bash make_dialogue.sh
set -e
cd "$(dirname "$0")"
[ -f kokoro.onnx ] || curl -sSL -o kokoro.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
[ -f voices.bin ] || curl -sSL -o voices.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
python3 -c "import kokoro_onnx" 2>/dev/null || pip install --break-system-packages -q kokoro-onnx soundfile scipy
python3 dialogue.py "$SPEC" "$OUT"
