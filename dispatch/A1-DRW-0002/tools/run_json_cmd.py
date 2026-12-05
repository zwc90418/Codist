import json
import subprocess
import sys

cmd = json.loads(sys.argv[1])
cmd = cmd.replace("{python}", sys.executable)
print("CMD:", cmd)
r = subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
print("EXIT:", r.returncode)
print("OUT:", r.stdout)
print("ERR:", r.stderr)
