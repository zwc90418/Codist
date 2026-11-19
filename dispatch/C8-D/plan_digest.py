from pathlib import Path
from codist import milestones
p = Path(r"F:\codist\docs\MILESTONES.draft.md")
block, findings = milestones.parse_document(p.read_text(encoding="utf-8"))
print("findings", findings)
print("content_hash", milestones.content_hash(block))
print("expected e611279ae01589f4daea1b6ef38370f46261213b25905dfd18b15c165832fa5e")
