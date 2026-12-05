"""生成 `docs/teaching/M8.json`（教学增量 + 冷启动重跑豁免）。

M8 的教学增量落在三处真实改动上：
- `docs/WORKER.md` 新增「M8 评审真值、派工前置与作战卡」一节（派工前置、正式 JSON 报告、作战卡与只读自检）；
- `docs/DRAWING-CODES.md` 新增四条码契约（`E_AMEND_DROPS_ACCEPTED` 与三条 `E_PREFLIGHT_*`）；
- `worker/{arch,code,management,requirements}.md` 四张作战卡（各 19 行）本身是 M8 的交付物。

冷启动重跑（`rerun`）本轮**没有真实 run 记录**，按 `codist/teaching@1` 的债条款入账为 `waived`：
授权与到期都写清，不伪造 run。
"""

from __future__ import annotations

import json
import pathlib

OUT = pathlib.Path("docs/teaching/M8.json")

material = {
    "schema": "codist/teaching@1",
    "milestone": "M8",
    "increments": [
        {
            "doc": "docs/WORKER.md",
            "lines": "160-179",
            "changed_lines": "160-179",
            "note": "M8 操作口径：codist.next preflight 四类判与机器头、正式 @2 JSON 报告与发布不变量、"
                    "四张作战卡 60 行口径与 doctor --worker-cards、drawing check --stage list 只读 vs "
                    "--stage full 会注册、干跑记录的机器结论行与逐条处置",
        },
        {
            "doc": "docs/DRAWING-CODES.md",
            "lines": "340",
            "changed_lines": "340",
            "note": "M8 新增码契约：E_AMEND_DROPS_ACCEPTED（受理丢失需显式确认，REPAIR-01/F02）",
        },
        {
            "doc": "worker/code.md",
            "lines": "1-19",
            "changed_lines": "1-19",
            "note": "M8 交付的四张作战卡之一：首段安全阀 + 禁止写集红线 + 本类型标准四步命令流 + ≤5 条实证坑",
        },
    ],
    "debt": [
        {
            "id": "M8-NO-COLDSTART",
            "owner": "operator",
            "due": "2026-12-31",
            "status": "waived",
            "waiver": {
                "authorization": "operator@2026-11-23:M8-teaching-no-coldstart",
                "expires_at": "2026-12-31T23:59:59+08:00",
            },
            "reason": "M8 交付的是施工链工具自身；真实的冷启动重跑需要一次独立派工（新图 + 新 REVIEW 轮），"
                      "本轮不伪造 run 记录。M9 第一件事补一次真实冷启动并与 M7B 的 RUN10B 对比。",
        }
    ],
}

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(material, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({"written": OUT.as_posix(), "bytes": OUT.stat().st_size}, ensure_ascii=False))
