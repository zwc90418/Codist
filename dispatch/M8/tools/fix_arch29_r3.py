"""按 ARCH rev29 r3 的 P3 修 /layers/4/definition（去掉与 dsh_bridge 归层相反的示例）。"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
DOC = ROOT / "arch" / "ARCH-0001.md"

NEW = (
    "外部适配器：与宿主或第三方协议对接的边界。失败要分类，不冒充业务拒绝。"
    "注意：真实通道实现现行归 `io`（`dsh_bridge`/`review_channel`/`channel_adapter` 都在 `io`）；"
    "落在本层的模块只可被 `io`/`domain` 依赖，`cli`/`service` 不得直接 import，"
    "适配器由 cli 构造后注入。"
)


def main() -> int:
    text = DOC.read_text(encoding="utf-8")
    m = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
    block = json.loads(m.group(1))
    hit = 0
    for layer in block["layers"]:
        if layer.get("id") == "adapter":
            layer["definition"] = NEW
            hit += 1
    if hit != 1:
        raise SystemExit(f"adapter layer not found once (hit={hit})")
    dumped = json.dumps(block, ensure_ascii=False, indent=2)
    DOC.write_text(text[: m.start(1)] + dumped + text[m.end(1):], encoding="utf-8")
    print("adapter layer definition updated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
