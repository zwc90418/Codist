import json
import re
import sys

path = sys.argv[1]
revision = int(sys.argv[2]) if len(sys.argv) > 2 else 26
text = open(path, encoding="utf-8").read()
start = text.index("```codist-drawing")
head, tail = text[:start], text[start:]
tail, n1 = re.subn(r'"schema":\s*"codist/drawing@6"', '"schema": "codist/drawing@7"', tail, count=1)
tail, n2 = re.subn(r'"revision":\s*25,', f'"revision": {revision},', tail, count=1)
assert n1 == 1 and n2 == 1, (n1, n2)
open(path, "w", encoding="utf-8", newline="").write(head + tail)
print("patched", path, "schema", n1, "revision", n2)
