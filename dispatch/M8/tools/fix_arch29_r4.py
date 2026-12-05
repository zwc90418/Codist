"""按 ARCH rev29 r4 的 P3 修 /layers/4/definition 的依赖方向（r3 修法把箭头写反了）。"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
DOC = ROOT / "arch" / "ARCH-0001.md"

NEW = (
    "外部适配器：与宿主或第三方协议对接的边界。失败要分类，不冒充业务拒绝。"
    "`adapter` 层可依赖 `io`/`domain`；当前其他层都未声明对 `adapter` 的依赖，"
    "所以真实通道实现归 `io`（`dsh_bridge`/`review_channel`/`channel_adapter` 都在 `io`），"
    "由 CLI 构造后注入运行服务。"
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
    print("adapter layer direction fixed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
