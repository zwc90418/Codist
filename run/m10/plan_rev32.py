"""plan rev32：M10 拆成 M10A/M10B/M10C，pin 跟到 PRD rev48 / ARCH rev49，REQ 全数归属。"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DRAFT = ROOT / "docs/MILESTONES.draft.md"
PRD_REV, PRD_HASH = 48, "7c555eacf96c7bb36dcf2fcce81f4fd011a0bb5a2e02b7cec97b344de7453452"
ARCH_REV, ARCH_HASH = 49, "df32f2461d22c437c1f479da2f5b18557e909fa81a67a0664b232aba95ff428e"

SECTIONS = {
    "M10A": {
        "title": "止血与解锁：发布卫生、到期债、运行期缺陷、重派路由、预检、棘轮额度、图纸终态与仪式命令化",
        "after": ["M9"],
        "_scope": "先修每条后续都要过的关卡（行限与棘轮、仓外 TEMP、重派、收口摘要、到期债、Git），再谈新能力",
        "from_state": "M9 已收口：REQ-182 的实现已由 DRW-0045/T01 交付但 M9 的 plan 未声明它；棘轮每修一次门禁都要先升 ARCH；仓内临时目录与缺少超时的 `supervisor wait` 会让 worker 轮白等；已收口里程碑里的未受理任务没有重派入口；21 张前账本图与 DRW-0044 关不了图；148 条账本事件不在 Git 里；11-30 有 4 条契约债到期",
        "to_state": "REQ-182 的 AC-208 四例在 M9 之上重跑通过；棘轮额度可常设授权（50%/100%）、单文件行限进 `.codist/agents.json` 且改配置不追溯基线；`doctor --preflight` 与派工器把仓外 TEMP、超时、pin 漂移挡在通道之前；`worker run --dispatch-target` 可重派已收口里程碑的激活任务并新增 `BLOCK_NO_ROUTE`；46 张图全部有终态（三种 `basis`）；收口摘要同树两次逐字相等；11-30 的 4 条契约债按授权顺延到 M10 收口；M9 收口成果分四个提交入 Git；`codist grant record/list/revoke` 可用",
        "req_refs": ["REQ-182", "REQ-184", "REQ-186", "REQ-190", "REQ-192", "REQ-193", "REQ-196", "REQ-197", "REQ-198", "REQ-201"],
    },
    "M10B": {
        "title": "门禁说真话：受理版钉 basis、收口两栏、红绿配对、负例阻断、证据豁免、文档评审桥与裁决扩展",
        "after": ["M10A"],
        "_scope": "让「红」和「绿」都能被信任：同一份证据按当时规则判、历史与当前分栏、缺口可经性质评审永久豁免、文档评审真跑、门禁与评审冲突可裁决",
        "from_state": "A1–A4/A6 未落地：验收门与收口回放对同一红项给出相反结论；文档类评审仍是占位（不调模型、`independent=false`），46 条占位只是记账；门禁码与评审 finding 冲突时没有出口",
        "to_state": "受理时把规则版本钉进 `task.accepted.basis`，收口按 `policy_id` 输出历史与当前两栏，红绿配对改为同任务同断言的一次修前红加一次修后绿，负例在编写期阻断，replay-basis 删除；四类文档经宿主桥产出真评审且注册门按 findings 判（生效点后不接受占位）；`discipline_only` 缺口可写 `evidence.waived` 永久豁免；`finding.adjudicated` 支持 `source=gate` 的裁决并自动生成门禁缺陷待办",
        "req_refs": ["REQ-185", "REQ-187", "REQ-188", "REQ-195"],
    },
    "M10C": {
        "title": "通道与教学：简易修订通道、设计阶段派工、错误封套、教学遥测与决策收件箱",
        "after": ["M10B"],
        "_scope": "把剩下的能力装齐：fastlane、设计阶段自动派工、统一错误封套与排障文档、撞墙遥测与提示包、人话收件箱与访谈引导",
        "from_state": "B 段已交付可信任的门禁与评审出口；但用户要微调需求仍走完整链路，常驻督导只在 dispatch 阶段派 code worker，拒绝码多数不带可执行 fix，教学门只要求有增量文档，待人工决定的事项散在五个命令里",
        "to_state": "操作员授权 `fastlane@1` 后 ≤3 条 REQ 可在一次事务里批量注册并插队（退役不删）；常驻督导在 prd/arch/milestones/drawing 阶段按 route 派设计类 worker（走 adhoc 通道、PRD 需 operator 授权串）；所有 CLI 的拒绝输出带可执行 fix 与按码索引的排障文档；teaching stats 与提示包让撞墙可追；`codist inbox` 把五类待决事项汇成一屏并给可复制命令；访谈 skill 能产出过 `sources check` 的讨论记录",
        "req_refs": ["REQ-183", "REQ-189", "REQ-191", "REQ-194", "REQ-199", "REQ-200"],
    },
}

RATIONALE = (
    "201 条 REQ / 227 条 AC / 15 个里程碑（M1…M6、M5B、M5C、M7、M7B、M8、M9、M10A、M10B、M10C）。"
    "M10 按操作员 2026-11-29 决定拆成三段：A 只放「后面每一轮都要过、且现在会阻塞或失真」的关卡"
    "（棘轮与行限、仓外 TEMP、重派、收口摘要、到期债、Git），B 让门禁与评审说真话（受理版、两栏、"
    "配对单位、负例、豁免、文档评审桥、裁决），C 才装剩余通道与教学。共 19 条新 REQ 按依赖分派："
    "A 九条、B 四条、C 六条；REQ-182 的正式验收随 A 段。拆分沿用 M5B/M5C/M7B 的既有先例。"
)


def main() -> None:
    text = DRAFT.read_text(encoding="utf-8")
    match = re.search(r"```codist-milestones\n(.*?)\n```", text, re.S)
    if not match:
        raise SystemExit("找不到 codist-milestones 围栏")
    block = json.loads(match.group(1))
    assert block["prd"]["rev"] == 47 and block["arch"]["rev"] == 48
    milestones = block["milestones"]
    assert milestones[-1]["id"] == "M10", milestones[-1]["id"]

    block["milestones"] = milestones[:-1] + [
        {k: v for k, v in {"id": key, **spec}.items() if not k.startswith("_")} for key, spec in SECTIONS.items()
    ]
    block["prd"] = {"id": "PRD-0001", "rev": PRD_REV, "hash": PRD_HASH}
    block["arch"] = {"id": "ARCH-0001", "rev": ARCH_REV, "hash": ARCH_HASH}
    block["scale_hint"] = {
        "mode": "target_count",
        "target": 15,
        "derived_count": 15,
        "rationale": RATIONALE,
    }
    payload = json.dumps(block, ensure_ascii=False, indent=2)

    section = f"""## rev32（2026-11-29）：M10 拆成 M10A / M10B / M10C，上游 pin 升到 PRD rev48 / ARCH rev49

**为什么拆。** PRD rev48 一次新增 19 条 REQ（`REQ-183`…`REQ-201`）与 19 组验收（`AC-209`…`AC-227`），
一次收口会把「止血」和「新能力」混在同一个里程碑里：A 段的每一项都是后面每一轮都要过的关卡
（棘轮行限、仓外临时目录、重派路由、收口摘要可复跑、到期债、Git），不先修它们，B/C 的每一轮
都会多花时间等阻塞。拆分沿用 M5B/M5C/M7B 的既有先例。

**拓扑与归属。** `M10` 由三段取代：`M10A after ["M9"]`、`M10B after ["M10A"]`、`M10C after ["M10B"]`；
REQ 归属按依赖切：A 段 10 条（含 `REQ-182` 的正式验收）、B 段 4 条、C 段 6 条，合计 201 条。
M1…M9 的 `req_refs`、`after` 与起止状态一字未动；`prd` 钉 `PRD-0001 rev48`（`{PRD_HASH[:8]}…`），
`arch` 钉 `ARCH-0001 rev49`（`{ARCH_HASH[:8]}…`）。

**规模口径。** `scale_hint` 由 `target_count=13` 改为 `15`，与 15 个里程碑对齐；REQ 由 182 增到 201、
AC 由 208 增到 227，全部来自 README 已判定的 M10 需求文档二十二个锚点。

**A 段为什么含 `REQ-201`（统一授权命令）与 `REQ-193`（仪式命令化）。** A 段的棘轮额度、历史关图与到期债
顺延都需要「操作员授权一次」这个动作；现在 16 条 `grant.recorded` 全是一次性脚本写的，没有统一入口，
五类授权会各自发明一种写法。仪式命令化里的「拒未来 `--at`」与「`wait` 有界」正是 A 段白等的两个成因。

"""
    at = text.index("```codist-milestones")
    text = text[:at] + section + "```codist-milestones\n" + payload + "\n```" + text[match.end():]
    DRAFT.write_text(text, encoding="utf-8", newline="\n")
    print("plan rev32 草案已写入：", len(block["milestones"]), "个里程碑，", len({r for m in block["milestones"] for r in m["req_refs"]}), "条 REQ")


if __name__ == "__main__":
    main()
