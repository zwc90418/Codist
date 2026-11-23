import pathlib
import re

text = pathlib.Path("src/codist/review_schema.py").read_text(encoding="utf-8")
# find the block that validates findings
idx = text.find("def _validate_findings")
if idx == -1:
    idx = text.find("findings")
print(text[idx:idx + 2500])
