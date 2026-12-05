"""修复 review-execution-bridge 讨论文档的判定：重建 claims 绑定字段、补 #04 锚点。"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(".")
DOC = "codist/2026-11-29-review-execution-bridge"
MD_REL = "reqdiscuss/codist/2026-11-29-review-execution-bridge.md"

# ---- coverage ----
cov_path = ROOT / "reqdiscuss/codist/coverage.json"
cov = json.loads(cov_path.read_text(encoding="utf-8"))
anchors = cov["anchors"]
anchors[f"{DOC}#04"] = {
    "reason": (
        "取舍记录：操作员拒绝为 manual 验收新增「忽略 codist 规则的跳过态」，"
        "理由（全局放宽门禁、自证利益冲突、需自带 REQ/用例/图纸）已冻结，不再重议；不构成新需求"
    ),
    "title": "04 拒绝的选项：新增「忽略 codist 规则的跳过态」",
    "verdict": "out_of_scope",
}
cov_path.write_text(json.dumps(cov, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8", newline="\n")

# ---- claims: 丢掉手写骨架，重建成带绑定字段的骨架 ----
claims_path = ROOT / "reqdiscuss/codist/claims.json"
doc_claims = json.loads(claims_path.read_text(encoding="utf-8"))
claims = doc_claims["claims"]
dropped = [key for key in claims if DOC in key]
for key in dropped:
    del claims[key]
claims_path.write_text(json.dumps(doc_claims, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8", newline="\n")
print("dropped stubs:", len(dropped))

proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.claims", "init",
                       "--project", "codist", "--write"], capture_output=True, text=True,
                      encoding="utf-8", errors="replace")
print(proc.stdout[-1500:])
print(proc.stderr[-800:])
if proc.returncode != 0:
    raise SystemExit(proc.returncode)

# ---- 判定 ----
doc_claims = json.loads(claims_path.read_text(encoding="utf-8"))
claims = doc_claims["claims"]
VERDICTS = {
    "#01": ("out_of_scope", "背景叙述：记录实测证据与调查结论，不是可执行需求", None),
    "#02": ("prd", "决策条款：评审执行位置移到宿主，落成 REQ-182", "REQ-182"),
    "#03": ("out_of_scope", "边界叙述：明确不做的事与 M10 顺延，不构成新需求", None),
    "#04": ("out_of_scope",
            "取舍记录：操作员拒绝「忽略规则的跳过态」，理由已冻结，不构成新需求", None),
}
count = 0
for key, value in claims.items():
    if DOC not in key:
        continue
    anchor = value["anchor"].rsplit("#", 1)[-1]
    tag = "#" + anchor
    if tag not in VERDICTS:
        raise SystemExit(f"未判定锚点 {key}")
    verdict, reason, target = VERDICTS[tag]
    value["verdict"] = verdict
    value["reason"] = reason
    if target:
        value["target"] = target
    count += 1
claims_path.write_text(json.dumps(doc_claims, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                       encoding="utf-8", newline="\n")
print("judged", count)
