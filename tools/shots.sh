# usage: shots.sh <bus> <outdir>
cd "$(dirname "$0")/.."; mkdir -p "$2"
G="../tools/godot-4.8/Godot_v4.8-stable_win64_console.exe"
if ! timeout 20 "$G" --headless --path godot --check-only --script res://main.gd 2>&1 | grep -A2 "SCRIPT ERROR"; then
SHOT_DIR="$2" SHOT_BUS=$1 timeout 80 "$G" --path godot --resolution ${3:-1600x900} --position 40,40 2>&1 | grep -E "SCRIPT|ERROR|at:|WARN" | grep -v StringName | head -${4:-14}; fi
