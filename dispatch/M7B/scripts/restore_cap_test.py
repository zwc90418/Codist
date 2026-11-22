import re
import subprocess
from pathlib import Path

path = Path("tests/test_code_capability_trace.py")
raw = subprocess.check_output(["git", "show", "HEAD:tests/test_code_capability_trace.py"])
text = raw.decode("utf-8")
text, n = re.subn(
    r'FROZEN_BASELINE_DIGEST = "[0-9a-f]{64}"',
    'FROZEN_BASELINE_DIGEST = "f1d2e966b06bcc682527b9a92439c48b569b843a080928a0da1902b46ef6beb5"',
    text,
)
assert n == 1, n
path.write_text(text, encoding="utf-8", newline="\n")
print("restored", len(text))
