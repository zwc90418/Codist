import json
from pathlib import Path

from codist.impact_cone import write_record

record = json.loads(Path("dispatch/M7B/T0/impact-record.json").read_text(encoding="utf-16"))
record["affected"]["milestones"] = ["M3", "M5C", "M6", "M7B"]
path = write_record(".", record)
print(path.as_posix(), record["revision"], record["cone"]["sha256"])
