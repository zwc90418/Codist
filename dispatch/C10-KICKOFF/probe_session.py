import json
import os
import sys
import uuid
from pathlib import Path
from urllib.request import Request, build_opener

sys.path.insert(0, str(Path(r"F:\codist\src")))
from codist import dsh_bridge as bridge  # noqa: E402

base = os.environ["DSH_WEB_URL"].rstrip("/")
home = Path(os.environ["DSH_HOME"])
secret = bridge._read_secret(home / ".credentials.yaml")
cookie = bridge.sign_cookie(base, secret)

body = {"type": "client-request", "rpcId": uuid.uuid4().hex,
        "method": "session/list", "payload": {"args": {"_request": {}}}}
req = Request(base + "/api/session/list", method="POST",
              data=json.dumps(body).encode(),
              headers={"Content-Type": "application/json", "Cookie": cookie})
with build_opener().open(req, timeout=60) as response:
    value = json.loads(response.read())["result"]["value"]

target = "session-2f61b779-3799-4df6-a374-d4495f5ac40b"
sessions = value.get("sessions") or value.get("items") or []
for item in sessions:
    if item.get("sessionId") == target or item.get("id") == target:
        print(json.dumps(item, ensure_ascii=False)[:1200])
