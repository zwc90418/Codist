import subprocess
import sys

cmd = (
    "{python} -m codist.drawing check tests/fixtures/relations/milestone-not-ready.md 2>&1 | "
    "{python} -c \"import sys; out=sys.stdin.read(); lines=out.splitlines(); "
    "sys.exit(0 if lines and lines[0].startswith('E_MILESTONE_NOT_READY') else 1)\""
).replace("{python}", sys.executable)
print("CMD:", cmd)
r = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                   encoding="utf-8", errors="replace")
print("EXIT:", r.returncode)
print("OUT:", r.stdout[:300])
print("ERR:", r.stderr[:300])
