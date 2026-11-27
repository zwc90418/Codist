"""生成 DRW-0030 rev3 候选稿：只做 upstream pin 对齐（PRD rev43 / ARCH rev47），任务与 scope 不动。

用法：py -X utf8 run/investigations/drw30_align.py <at ISO-8601 带时区>
输出：run/investigations/staging/DRAW-0030/DRW-0030.rev3.md
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import arch_schema, drawing_schema  # noqa: E402

AT = sys.argv[1] if len(sys.argv) > 1 else "2026-11-28T04:35:00+08:00"
CAP = "operator@2026-11-27:unattended-M9#DRW-0030-rev3-align"
PRD = {"id": "PRD-0001", "rev": 43, "hash": "72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181"}
ARCH = {"arch_id": "ARCH-0001", "revision": 47, "hash": "68f57278cd69a580ef2f7a9e4f8d4ee08c92566a74f4848c07a6b7f2cc5dbd34"}
FENCE = "```" + "codist-drawing\n"


def load(path):
    text = Path(path).read_text(encoding="utf-8")
    i = text.index(FENCE) + len(FENCE)
    j = text.index("\n```", i)
    return text, json.loads(text[i:j])


old_text, old = load("drawings/DRW-0030.md")
arch_text = Path("arch/ARCH-0001.md").read_text(encoding="utf-8")
arch_block, arch_findings = arch_schema.parse(arch_text)
if arch_findings:
    raise SystemExit(f"arch parse findings: {arch_findings}")
print("arch rev", arch_block.get("revision"), "keys", sorted(arch_block)[:12])

new = json.loads(json.dumps(old))
new.pop("confirmation", None)
new["revision"] = 3
new["prd"] = PRD
arch = new["architecture"]
arch["arch"] = ARCH
# layers / forbidden_edges / ceilings 保留 rev2 的图纸归一形态（ARCH 侧字段名与图纸 schema 不同，
# 直接把 ARCH 的 layers 搬进图纸会被 E_FIELD_UNKNOWN 拒），只换 pin。
digest = drawing_schema.drawing_hash(new)
new["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": digest}

prose = old_text[: old_text.index(FENCE)]
latest = prose.splitlines()
head = [
    "# DRW-0030 M9：督导租约仓外化、温/冷交接与临时单独任务（REQ-180 / REQ-181）",
    "",
    f"> rev3（{AT}）：只做 upstream pin 对齐——把图纸钉住的 PRD 与 ARCH 换成本期已注册的最新版"
    f"（PRD rev43、ARCH rev47），任务块、范围与禁写清单一处不动。",
    "> 起因：`DRW-0030/T03` 第 2 轮 worker 实测 `codist.next --preflight` 报 3 条 `upstream_pin` 阻断、"
    "`review_checks._check_pins` 报 `E_REVIEW_RECORD_STALE`（ARCH rev42→47 的切片不等价），而图纸在禁改清单内，"
    "worker 无权改；另有一条真实依赖：`T03` 依赖 `T01` 的租约模块，必须先做 `T01`。",
    "",
]
body = "\n".join(head) + "\n" + FENCE + json.dumps(new, ensure_ascii=False, indent=2) + "\n```\n"
out = Path("run/investigations/staging/DRAW-0030")
out.mkdir(parents=True, exist_ok=True)
(out / "DRW-0030.rev3.md").write_text(body, encoding="utf-8", newline="\n")
print("drawing_hash", digest)
print("recomputed", drawing_schema.drawing_hash(new))
print("bytes", len(body.encode("utf-8")))
