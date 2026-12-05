"""把图纸草稿的 ARCH pin 重钉到注册表最新一条（只改 arch 对象的 revision 与 hash 两个字面量）。"""

import json
import re
import sys
from pathlib import Path

draft = Path(sys.argv[1])
latest = max(json.loads(Path("arch/REGISTRY.json").read_text(encoding="utf-8"))["archs"],
             key=lambda item: item["revision"])
text = draft.read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", text, re.S).group(1))
pin = block["architecture"]["arch"]
old_rev = pin["revision"]
old_hash = pin["hash"]
if old_rev == latest["revision"] and old_hash == latest["arch_hash"]:
    raise SystemExit("already pinned to latest")

# 只替换 arch pin 里那两个值：用 arch 对象在机器块中的切片定位，避免误伤它处同名键。
fence = text.index("```codist-drawing")
start = text.index('"arch"', fence)
segment_end = text.index('"layers"', start)
segment = text[start:segment_end]
if old_hash not in segment:
    raise SystemExit("pin hash not found inside arch object slice")
segment = segment.replace(f'"{old_hash}"', f'"{latest["arch_hash"]}"')
segment = re.sub(r'("revision":\s*)\d+', lambda m: f'{m.group(1)}{latest["revision"]}', segment, count=1)
text = text[:start] + segment + text[segment_end:]
# 正文里 `ARCH-0001 revNN（`xxxxxxxx…`` 的表述
text = re.sub(r"(ARCH-0001 rev)\d+(（`)[0-9a-f]{8}(…`)", lambda m: f'{m.group(1)}{latest["revision"]}{m.group(2)}{latest["arch_hash"][:8]}{m.group(3)}', text)
draft.write_text(text, encoding="utf-8", newline="\n")

check = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", draft.read_text(encoding="utf-8"), re.S).group(1))
print("pin now:", json.dumps(check["architecture"]["arch"], ensure_ascii=False))
