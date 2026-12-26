cd "$(dirname "$0")"; PY=../tools/venv/Scripts/python
$PY bus.py vayu > log_vayu.txt 2>&1 & $PY bus.py neela > log_neela.txt 2>&1 & wait
$PY bus.py bijli > log_bijli.txt 2>&1 & $PY bus.py agni > log_agni.txt 2>&1 & wait
$PY bus.py raja > log_raja.txt 2>&1
for b in vayu bijli neela agni raja; do $PY exterior.py $b > log_ext_$b.txt 2>&1; done
grep -hE "verts|light pct|Error|error" log_*.txt; ls -la ../godot/models
