import subprocess
import sys

cmd = (
    "{python} -c \"import subprocess,sys; "
    "r=subprocess.run([sys.executable,'-m','codist.drawing','check',"
    "'tests/fixtures/relations/step-uses-later-entrypoint.md'],"
    "capture_output=True,text=True,encoding='utf-8',errors='replace'); "
    "lines=(r.stdout or r.stderr).splitlines(); "
    "sys.exit(0 if r.returncode==2 and lines and "
    "lines[0].startswith('E_MILESTONE_NOT_READY') else 1)\""
).replace("{python}", sys.executable)
print("CMD:", cmd)
r = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                   encoding="utf-8", errors="replace")
print("EXIT:", r.returncode)
print("OUT:", r.stdout)
print("ERR:", r.stderr)

