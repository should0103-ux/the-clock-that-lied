#!/bin/bash
cd "$(dirname "$0")/.."
for f in "$@"; do
  blender -b anim.blend -P scripts/render.py -- renders/t 20 420 746 "$f" "$f" 2>&1 | grep -E "^FRAME|Error"
done
