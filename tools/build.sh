#!/bin/bash
# Joins the data, exports the Godot stage for the web and copies the page into build/
cd "$(dirname "$0")/.."; G="../tools/godot-4.8/Godot_v4.8-stable_win64_console.exe"
python blender/merge.py && mkdir -p build && touch build/.gdignore
"$G" --headless --path godot --import 2>&1 | grep -E "SCRIPT|Failed"
"$G" --headless --path godot --export-release Web ../build/index.html 2>&1 | grep -E "SCRIPT|Failed|ERROR.*export|template"
cp -r site/* build/; ls -la build
