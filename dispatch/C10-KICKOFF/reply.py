import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(r"F:\codist\src")))
from codist import dsh_bridge as bridge  # noqa: E402

text = Path(r"F:\codist\dispatch\C10-KICKOFF\reply-to-c10.md").read_text(encoding="utf-8")
base = os.environ["DSH_WEB_URL"].rstrip("/")
home = Path(os.environ["DSH_HOME"])
secret = bridge._read_secret(home / ".credentials.yaml")
cookie = bridge.sign_cookie(base, secret)
bridge.send_prompt(base, cookie, "session-2f61b779-3799-4df6-a374-d4495f5ac40b", text)
print("sent")
