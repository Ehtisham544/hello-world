#!/bin/bash
# Usage: SPEC=/abs/spec.json OUT=/abs/out.mp4 bash make_dialogue.sh
# Works for Shorts ("format":"short") and long videos ("format":"long"; also writes chapters to $OUT.chapters.txt)
set -e
cd "$(dirname "$0")"
[ -f kokoro.onnx ] || curl -sSL -o kokoro.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
[ -f voices.bin ] || curl -sSL -o voices.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
python3 -c "import kokoro_onnx" 2>/dev/null || pip install --break-system-packages -q kokoro-onnx soundfile scipy
WORK=$(mktemp -d /tmp/dlgXXXX)
python3 dialogue.py prep "$SPEC" "$WORK"
N=$(nproc); [ "$N" -gt 4 ] && N=4; [ "$N" -lt 1 ] && N=1
for i in $(seq 0 $((N-1))); do python3 dialogue.py render "$SPEC" "$WORK" $i $N & done
wait
for i in $(seq 0 $((N-1))); do [ -f $WORK/part_$i.mp4 ] || { echo "part $i failed"; exit 1; }; echo "file $WORK/part_$i.mp4"; done > $WORK/parts.txt
ffmpeg -v error -y -f concat -safe 0 -i $WORK/parts.txt -c copy $WORK/v.mp4
ffmpeg -v error -y -i $WORK/v.mp4 -i $WORK/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest "$OUT.tmp.mp4" && mv "$OUT.tmp.mp4" "$OUT"
[ -f $WORK/chapters.txt ] && cp $WORK/chapters.txt "$OUT.chapters.txt" && cat $WORK/chapters.txt
echo "done $OUT"
