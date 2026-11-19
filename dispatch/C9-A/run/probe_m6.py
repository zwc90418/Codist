import contextlib
import io
import json

from codist import closure

buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    code = closure.main(["check", "--milestone", "M6", "--json"])
data = json.loads(buf.getvalue())
print("code", code)
for entry in data["evidence"]:
    text = json.dumps(entry, ensure_ascii=False)
    if entry.get("ok") is False or entry.get("actual_exit") not in (0, None):
        print(text[:800])
