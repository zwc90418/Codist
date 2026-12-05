"""Show ARCH / MILESTONES confirmation blocks."""
import json
import re

ROOT = r"F:\codist"


def block(path, tag):
    text = open(path, encoding="utf-8").read()
    m = re.search(r"```" + tag + r"\n(.*?)\n```", text, re.S)
    return json.loads(m.group(1))


arch = block(ROOT + r"\arch\ARCH-0001.md", "codist-arch")
print("ARCH revision:", arch.get("revision"))
print("ARCH prd pin:", json.dumps(arch.get("prd"), ensure_ascii=False))
print("ARCH confirmation:", json.dumps(arch.get("confirmation"), ensure_ascii=False))

ms = block(ROOT + r"\docs\MILESTONES.draft.md", "codist-milestones")
print("\nMS revision:", ms.get("revision"), "keys:", list(ms.keys()))
print("MS prd:", json.dumps(ms.get("prd"), ensure_ascii=False))
print("MS arch:", json.dumps(ms.get("arch") or ms.get("architecture"), ensure_ascii=False)[:300])
print("MS confirmation:", json.dumps(ms.get("confirmation"), ensure_ascii=False))
