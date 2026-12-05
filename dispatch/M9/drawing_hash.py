import json
import sys

from codist import drawing_schema

path = sys.argv[1]
raw = open(path, encoding="utf-8").read()
fence = "```" + "codist-drawing"
start = raw.index(fence) + len(fence)
end = raw.index("```", start)
block = json.loads(raw[start:end])
block.pop("confirmation", None)
print(drawing_schema.drawing_hash(block))
