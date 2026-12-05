import json
import re
import sys

path = sys.argv[1]
text = open(path, encoding="utf-8").read()
fence = chr(96) * 3
m = re.search(fence + "codist-drawing\n(.*?)\n" + fence, text, re.S)
if not m:
    print("no block")
    raise SystemExit(1)
head = text[: m.start()]
block = json.loads(m.group(1))
print("HEAD_BYTES", len(head))
print("HEAD:", head[:1200].replace("\n", " | "))
print("TOP", list(block))
for k, v in block.items():
    if isinstance(v, dict):
        print(" ", k, "dict", list(v))
    elif isinstance(v, list):
        print(" ", k, "list", len(v), (list(v[0]) if v and isinstance(v[0], dict) else ""))
    else:
        print(" ", k, type(v).__name__, repr(v)[:100])
for tk in block.get("tasks", []):
    print("TASK", tk.get("task_id"), tk.get("kind"), list(tk))
if len(sys.argv) > 2:
    print(json.dumps(block, ensure_ascii=False, indent=1)[: int(sys.argv[2])])
