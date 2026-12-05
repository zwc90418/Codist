"""把 codex 的 rev31 delta 评审组装成 reviews/PRD-0001.rev31.review.json。

形状照 rev30 记录：沿用 139 条需求 / 164 条验收的既有判定，只覆盖本轮 delta。
status 默认透传 codex 机读块的 ``prior_issue_dispositions``；RV-11/RV-12 的主体
措辞已解决，但剩余覆盖部分仍记 ``residuals``。只有显式
``--mark-resolved <id>=<理由>`` 才把 open 写成 resolved，并在条目里留下
``status_override.reason``。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
from datetime import datetime

from codist.canonical import prd_hash

ROOT = pathlib.Path(r"F:\codist")
BASE = ROOT / "reviews" / "PRD-0001.rev30.review.json"
CODEX = ROOT / "dispatch" / "PRD-REV31" / "review-rev31.codex.json"
PRD = ROOT / "prd" / "PRD-0001.md"
OUT = ROOT / "reviews" / "PRD-0001.rev31.review.json"

#: RV-11 / RV-12 的主体措辞已解决；原条目附带的 AC 覆盖增强受冻结约束，转入 residuals。
RV11_NOTE = (
    "主体措辞已解决（RV-11），剩余部分见 residuals[RV-11-residual]："
    "prd/PRD-0001.md REQ-127 已写清评审者只读、worker 不直接写账本、"
    "request/tick/argue/waive 由督导经同一张能力表（REQ-03）落账；与 REQ-137（worker 经 argue 申请）"
    "与 AC-152 c3（评审只写报告）相容，未新增能力。原条目附带的 AC-152 账本写权限成对断言"
    "受本轮 AC-152…AC-164 冻结约束，登记为 residual，不计本轮新增。"
)
RV12_NOTE = (
    "主体措辞已解决（RV-12），剩余部分见 residuals[RV-12-residual]："
    "prd/PRD-0001.md REQ-130 已把确定性限定为「给定同一份输入快照"
    "（制品字节 + 上游 pin + rubric + 材料哈希）与同一份报告内容时的校验与序列化结果」，"
    "明确不承诺重新评审或跨快照的字节相同；AC-155 c3 据此可读成同一快照/同一报告内容的重放。"
    "原条目附带的 brief >600 字反例受 AC-155 冻结约束，登记为 residual，不计本轮新增。"
)

RESIDUALS = [
    {
        "id": "RV-13",
        "severity": "p2",
        "target": "/acceptance/AC-151",
        "owner": "supervisor",
        "due": "M6 收口前",
        "why_not_this_round": (
            "要补 RUN6 收据存在/可核验 case 与缺收据反例，须改已收口里程碑 M5C 的 AC-151 case 集合，"
            "会牵动已注册图纸的逐 case 认领；本轮合同要求不动。"
        ),
    },
    {
        "id": "RV-14",
        "severity": "p2",
        "target": "/acceptance/AC-154",
        "owner": "supervisor",
        "due": "M6 收口前",
        "why_not_this_round": (
            "要补上游 pin / rubric / 材料哈希单独变化的拒绝例，须改 AC-154；AC-154 落在本轮"
            "「不碰 AC-152…AC-164」的冻结区。合同 §3 未单列本条，属合同缺口；"
            "本轮按同一冻结记债，建议 supervisor 裁决为 repair（并入 §3 清单）或授权下轮改 AC-154。"
        ),
    },
    {
        "id": "RV-15",
        "severity": "p2",
        "target": "/acceptance/AC-150",
        "owner": "supervisor",
        "due": "M6 收口前",
        "why_not_this_round": (
            "要补「文件已存在但方法不存在仍须拒绝」的 case，须改已收口里程碑 M5C 的 AC-150 case 集合；"
            "本轮合同要求不动。"
        ),
    },
    {
        "id": "RV-16",
        "severity": "p2",
        "target": "/acceptance/AC-27",
        "owner": "supervisor",
        "due": "M6 收口前",
        "why_not_this_round": (
            "要补「按优先级串行选第一个成功组」的调用轨迹 case，须改尚未出图的 AC-27 验收；"
            "本轮合同要求不动。"
        ),
    },
    {
        "id": "RV-11-residual",
        "severity": "p2",
        "target": "/acceptance/AC-152",
        "owner": "supervisor",
        "due": "M6 权限契约定稿前",
        "why_not_this_round": (
            "AC-152 在本轮冻结区；主体边界已在 REQ-127 澄清，账本写权限成对断言留给 M6 权限契约实现。"
        ),
    },
    {
        "id": "RV-12-residual",
        "severity": "p2",
        "target": "/acceptance/AC-155",
        "owner": "supervisor",
        "due": "M6 报告契约验收前",
        "why_not_this_round": (
            "AC-155 在本轮冻结区；REQ-130 已澄清确定性对象，brief >600 字反例与同快照重放留给"
            "M6 报告契约实现。"
        ),
    },
    {
        "id": "RV-17",
        "severity": "p2",
        "target": "/process/review-record-transcription",
        "owner": "supervisor",
        "due": "M6 收口前",
        "why_not_this_round": (
            "本轮记录把评审者机读块中的 status: open 转写成 resolved（RV-11/RV-12）；"
            "本轮改正字段并让转换脚本默认透传评审者 status，后续记录需按机读块逐条核对"
            " status、残债与计数。"
        ),
    },
]

REVIEWER_STATUSES = frozenset({"open", "resolved"})


def parse_mark_resolved(values: list[str]) -> dict[str, str]:
    """解析 ``--mark-resolved RV-11=理由``；缺理由或重复 ID 一律拒绝。"""
    overrides: dict[str, str] = {}
    for value in values:
        issue_id, separator, reason = value.partition("=")
        issue_id, reason = issue_id.strip(), reason.strip()
        if not separator or not issue_id or not reason:
            raise SystemExit(f"--mark-resolved 需要 <id>=<理由>，收到 {value!r}")
        if not re.fullmatch(r"RV-\d{2}", issue_id):
            raise SystemExit(f"--mark-resolved 的 id 形状不对：{issue_id!r}")
        if issue_id in overrides:
            raise SystemExit(f"--mark-resolved 重复指定 {issue_id}")
        overrides[issue_id] = reason
    return overrides


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="把 codex rev31 delta 评审组装成正式评审记录",
    )
    parser.add_argument(
        "--mark-resolved",
        action="append",
        default=[],
        metavar="RV-ID=理由",
        help=(
            "显式把评审者标为 open 的既有问题写成 resolved；"
            "理由会写入该条目的 status_override.reason"
        ),
    )
    args = parser.parse_args(argv)
    overrides = parse_mark_resolved(args.mark_resolved)

    base = json.loads(BASE.read_text(encoding="utf-8"))
    codex = json.loads(CODEX.read_text(encoding="utf-8"))
    text = PRD.read_text(encoding="utf-8")
    block = json.loads(re.search(r"```codist-prd\n(.*?)\n```", text, re.S).group(1))
    assert block["revision"] == 31, block["revision"]
    digest = prd_hash(block)
    rev30_block = json.loads((ROOT / "prd" / "PRD-0001.rev30.json").read_text(encoding="utf-8"))["machine"]
    rev30_hash = prd_hash(rev30_block)

    record = json.loads(json.dumps(base, ensure_ascii=False))
    record["artifact"] = {"kind": "prd", "id": "PRD-0001", "rev": 31, "hash": digest}

    new_issues = codex.get("issues") or []
    p0 = sum(1 for item in new_issues if item.get("severity") == "p0")
    p1 = sum(1 for item in new_issues if item.get("severity") == "p1")
    p2 = sum(1 for item in new_issues if item.get("severity") == "p2")
    dispositions = {
        item["id"]: item
        for item in codex.get("prior_issue_dispositions") or []
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    inherited_ids = ("RV-11", "RV-12", "RV-13", "RV-14", "RV-15", "RV-16")
    override_ids = [issue_id for issue_id in inherited_ids if issue_id in overrides]
    if override_ids:
        final_status = "/".join(
            "resolved"
            if issue_id in overrides
            else dispositions.get(issue_id, {}).get("status", "open")
            for issue_id in ("RV-11", "RV-12")
        )
        rv_status_text = (
            f"评审者 status 为 open，最终 status={final_status}"
            f"（{'、'.join(override_ids)} 由显式 --mark-resolved 改为 resolved，"
            "理由见 status_override.reason）"
        )
    else:
        rv_status_text = "status 按评审者机读块保留 open"
    at = datetime.now().astimezone().isoformat(timespec="seconds")
    record["review"].update({
        "at": at,
        "conclusion": codex["conclusion"],
        "summary": (
            "rev31 delta 评审：新增 p0=0、p1=0、p2=0。AC-132 的 c5 已改为"
            "「缺 type/mode/stage 任一轴的 @1 必须拒」（test_c5_incomplete_axes_rejected），"
            "c6 独立保留「合法 @2、pass-with-notes 必须可注册」"
            "（test_c6_pass_with_notes_registrable），criterion 逐字点名 c1…c6 且未放宽；"
            "REQ-127 写清评审者只读 / 督导写账本 / worker 只 propose 的主体边界；"
            "REQ-130 把逐字节可复现限定为同一输入快照与同一报告内容的校验与序列化。"
            f"RV-11/RV-12 主体措辞已解决，{rv_status_text}"
            "（剩余部分见 residuals[RV-11-residual]/[RV-12-residual]）；"
            "RV-13/14/15/16 与两条 AC 覆盖增强为既有收口债，列 residuals，不计本轮新增；"
            "RV-17 是本轮记录转写过程债。评审只读，未运行测试套件。"
        ),
        "scope": {
            "requirements": "REQ-01..REQ-139",
            "acceptance": "AC-01..AC-164",
            "direct_review": [
                "AC-132（c1…c6）",
                "REQ-127",
                "REQ-130",
                "顶部 rev31 版本记录与 revision 31",
            ],
            "inherited": "其余 137 条需求与 163 条验收沿用 rev30 判定；RV-11…RV-16 为 rev30 已披露的 P2 收口债",
            "exclusions": [
                "实现代码评审",
                "测试套件执行（评审者只读、未跑套件）",
                "注册、账本与 Git 写入",
                "RV-13/RV-14/RV-15/RV-16 的 case 集合变更",
            ],
        },
        "severity_counts": {"p0": p0, "p1": p1, "p2": p2},
        "severity_counts_basis": (
            "只统计本轮新增 issues；RV-11…RV-16 及两条 AC 覆盖增强是 rev30 已披露的收口债"
            "（残余覆盖另列 residuals），RV-17 是本轮记录转写过程债，均不计新增。"
        ),
        "unresolved_count": 0,
        "unresolved_count_basis": (
            "本轮新增 issues 为 0；RV-11…RV-16 的继承状态与 residuals（含 RV-17）"
            "是既有或本轮登记的债务，不阻塞注册门；unresolved_count 只计本轮新增 issues。"
        ),
        "new_open_p2_count": 0,
        "new_open_p2_basis": (
            "只计本轮新增 issues；RV-17 是记录转写过程债，列 residuals，不计新增 open p2。"
        ),
        "pass_rule": (
            "新增 p0+p1=0 且无新增 open p2 才可 pass / pass-with-notes；"
            "注册门只拒未清 P0/P1，既有 residuals 带 owner/due 保留。"
        ),
        "operator_authorizations": {
            "req81_waiver": "operator@2026-11-09:authorize-blind-extraction-waiver#dispatch/M5B/PLAN.md",
            "p2_policy": "P2 必须处置：不得留下新的 open p2；既有 RV-11…RV-16 等收口债可保留并写 owner/due。",
            "conclusion_policy": "结论：新增 p0+p1=0 且无新增 open p2 才可 pass / pass-with-notes。",
        },
    })
    record["reviewer"] = {
        "by": "codex-independent-prd-rev31-r1",
        "id": "codex-independent-prd-rev31-r1",
        "role": "independent-reviewer",
        "independence_declared": True,
        "read_prd": False,
        "read_first_extraction": False,
        "blind_extractor": "codex-gpt-6-astra-r6",
        "declaration_scope": (
            "盲抽取身份沿用 rev29/rev30 的 codex-gpt-6-astra-r6（read_prd=false）；"
            "本轮 current_verifier 只读评审 rev31 delta，未重做盲抽取。"
        ),
        "current_verifier": {
            "id": "codex-independent-prd-rev31-r1",
            "read_prd": True,
            "read_prior_review": True,
            "read_candidate_list": True,
            "performed_new_blind_extraction": False,
        },
        "scope": "delta：AC-132 c1…c6、REQ-127、REQ-130 与 rev31 版本记录；其余沿用 rev30",
        "blind_extraction_waiver": base["reviewer"].get("blind_extraction_waiver", ""),
    }

    issues = {item["id"]: item for item in record["issues"]}
    unknown_overrides = sorted(set(overrides) - set(inherited_ids))
    if unknown_overrides:
        raise SystemExit(
            f"--mark-resolved 指向未知或非既有问题：{', '.join(unknown_overrides)}"
        )
    for issue_id in inherited_ids:
        item = issues[issue_id]
        disposition = dispositions.get(issue_id)
        if not isinstance(disposition, dict):
            raise SystemExit(
                f"评审者机读块缺少 {issue_id} 的 prior_issue_dispositions；"
                "不自行推断 status，也不把'措辞已解决'推成 resolved"
            )
        reviewer_status = disposition.get("status")
        if reviewer_status not in REVIEWER_STATUSES:
            raise SystemExit(
                f"评审者对 {issue_id} 的 status={reviewer_status!r} 不在 "
                f"{sorted(REVIEWER_STATUSES)} 内"
            )
        item["status"] = reviewer_status
        if issue_id in ("RV-11", "RV-12") or issue_id in overrides:
            item["reviewer_status"] = reviewer_status
        item["disposition"] = "accept"
        item["owner"] = disposition.get("owner") or "supervisor"
        item["due"] = disposition.get("due") or (
            "M6 权限契约定稿前"
            if issue_id == "RV-11"
            else "M6 报告契约验收前"
            if issue_id == "RV-12"
            else "M6 收口前"
        )
        item["note"] = {
            "RV-11": RV11_NOTE,
            "RV-12": RV12_NOTE,
        }.get(issue_id, disposition.get("note") or item.get("note", ""))
        if issue_id in ("RV-11", "RV-12"):
            item["fix"] = (
                "prd/PRD-0001.md 的 REQ-127 / REQ-130 文本已按措辞澄清修订并注册于 rev31"
            )
        item["review_round"] = 2
        item["previous_status"] = "open"
        if issue_id in overrides:
            if reviewer_status == "resolved":
                raise SystemExit(
                    f"评审者对 {issue_id} 已给 resolved，不需要 --mark-resolved"
                )
            item["status"] = "resolved"
            item["status_override"] = {
                "source": "--mark-resolved",
                "reason": overrides[issue_id],
            }
    record["issues"] = [
        issues[key]
        for key in sorted(issues, key=lambda value: int(value.split("-")[1]))
    ]

    open_inherited_ids = [
        issue_id for issue_id in inherited_ids if issues[issue_id]["status"] == "open"
    ]
    inherited_override_ids = [
        issue_id for issue_id in inherited_ids if "status_override" in issues[issue_id]
    ]
    record["review"]["inherited_open_debt_count"] = len(open_inherited_ids)
    record["review"]["inherited_open_debt_ids"] = open_inherited_ids
    if not inherited_override_ids:
        inherited_open_text = "RV-11…RV-16 均按评审者机读块保持 open"
    else:
        inherited_open_text = (
            "评审者机读块对 RV-11…RV-16 均为 open；最终记录中 open 的是 "
            f"{', '.join(open_inherited_ids) or '无'}，由显式 --mark-resolved 改为 resolved 的是 "
            f"{', '.join(inherited_override_ids)}（理由见 status_override.reason）"
        )
    record["review"]["inherited_open_debt_basis"] = (
        f"rev30 继承的 {inherited_open_text}；"
        "RV-11/RV-12 的主体措辞已解决，剩余覆盖部分单列 "
        "residuals[RV-11-residual]/[RV-12-residual]；"
        "RV-17 是本轮新增过程债，不计入 inherited。"
    )
    record["review"]["all_issue_counts"] = {
        "p0": sum(1 for item in record["issues"] if item.get("severity") == "p0"),
        "p1": sum(1 for item in record["issues"] if item.get("severity") == "p1"),
        "p2": sum(1 for item in record["issues"] if item.get("severity") == "p2"),
    }
    open_p2 = [
        item["id"]
        for item in record["issues"]
        if item.get("severity") == "p2" and item.get("status") == "open"
    ]
    if open_p2 == list(inherited_ids):
        open_p2_text = "RV-11…RV-16 按评审者机读块保持 open"
        p2_override_text = ""
    else:
        open_p2_text = f"{', '.join(open_p2) or '无'} 按最终 status 为 open"
        p2_override_text = (
            f"；{', '.join(inherited_override_ids)} 由 --mark-resolved 改为 resolved"
            "（评审者原为 open）"
            if inherited_override_ids
            else ""
        )
    record["review"]["all_issue_counts_basis"] = (
        "issues 数组含 rev30 继承的 RV-01…RV-16：p1 全部 resolved，"
        f"p2 的 {open_p2_text}{p2_override_text}"
        "（RV-11/RV-12 主体措辞已解决，剩余部分见 residuals）；"
        "RV-17 是本轮新增转写过程债、列 residuals；severity_counts 只计本轮新增。"
    )

    for verdict in record["architecture"]["verdicts"]:
        if verdict["req_id"] == "REQ-127":
            verdict.update({
                "rules": ["R3", "R20"],
                "conclusion": "fit",
                "reason": (
                    "主体权限与唯一授权判定直接涉及逻辑归属及安全边界；rev31 已写清评审者只读、"
                    "worker 申请、督导经同一能力表落账，与 REQ-03/REQ-137/AC-152 相容。"
                ),
                "meaning": (
                    "reviewer 不改制品或账本；worker 可经 argue 申请但不直接落账；"
                    "督导经 codist.review 执行写入，权限仍由同一能力表判定。"
                ),
            })
        elif verdict["req_id"] == "REQ-130":
            verdict.update({
                "rules": ["R12", "R21", "R22"],
                "conclusion": "fit",
                "reason": (
                    "报告版本、资源上限和确定性分别对应三项规则；rev31 已把确定性限定为"
                    "同一输入快照与同一报告内容的校验/序列化，与 AC-155 c3 相容。"
                ),
                "meaning": (
                    "重放必须使用同一快照及同一报告内容，报告中的时间、通道和 findings 不得重新采样；"
                    "重新评审可以产生不同报告。"
                ),
            })

    candidates = {item["req_id"]: item for item in record["atomicity"]["candidates"]}
    split_debt = {
        "owner": "supervisor",
        "due": "M6 收口前",
        "disposition": "tracked_debt",
        "scope": "按评审理由拆成多条 REQ/AC，M6 权限契约定稿前裁决；本轮措辞未新增耦合。",
    }
    candidates["REQ-127"] = {
        "req_id": "REQ-127",
        "conclusion": "split",
        "reason": (
            "沿用 rev30 的结构建议：命令/type 闭集及 skill 同步，与主体权限隔离可独立变化和验收；"
            "本轮澄清未新增耦合，不要求本轮拆分。"
        ),
        **split_debt,
    }
    candidates["REQ-130"] = {
        "req_id": "REQ-130",
        "conclusion": "keep",
        "reason": (
            "澄清后，格式、上限、历史兼容及确定性共同约束同一报告契约；"
            "重新评审明确不属于确定性承诺，上一轮的拆分理由已消歧。"
        ),
    }
    record["atomicity"]["candidates"] = [candidates[key] for key in sorted(candidates)]
    record["atomicity"]["machine_candidate_count"] = 139

    record["acceptance_review"] = [
        {
            "ac_id": "AC-132",
            "conclusion": "pass",
            "positive": [
                "c1：完整、有效、未 stale 的 @2 报告，结论 pass 或 pass-with-notes 时放行",
                "c6：合法 @2 报告，三轴、input 绑定与 coverage 齐全且未 stale，pass-with-notes 必须可注册",
            ],
            "negative": [
                "c2：只写结论的 stub 被注册门拒绝",
                "c3：fail 结论不得作为放行依据",
                "c4：缺时区的评审时点被拒",
                "c5：分别缺 type / mode / stage 任一轴的 @1 报告均不得放行，测试断言拒绝码、自身退出 0",
            ],
            "note": (
                "criterion 逐字点名 c1…c6，覆盖全部 cases.id；c5/c6 命令分别绑定缺轴拒绝与带债注册，"
                "expect_exit 均为 0。c1…c4 未改；c5 从「缺三轴」明确为「缺任一轴」，没有放宽；"
                "c6 独立保留 rev25 的合法 @2 带债注册。c5/c6 测试方法由 DRW-0016/T02 补齐，本轮未执行。"
            ),
        }
    ]
    record["acceptance_execution_scope"] = (
        "AC-132 在本轮只做静态判据评审；c5/c6 的测试方法由 DRW-0016/T02 施工轮补齐，"
        "本轮不声称已实现或已通过。其余 AC 沿用 rev30 判定。"
    )

    # 用同一口径直接比较 rev30/rev31 机器块，别依赖列表位置。
    rev30_reqs = {item["req_id"]: item for item in rev30_block["requirements"]}
    rev31_reqs = {item["req_id"]: item for item in block["requirements"]}
    changed_reqs = sorted(
        key for key in rev31_reqs
        if rev30_reqs.get(key) != rev31_reqs[key]
    )
    rev30_acs = {item["ac_id"]: item for item in rev30_block["acceptance"]}
    rev31_acs = {item["ac_id"]: item for item in block["acceptance"]}
    changed_acs = sorted(key for key in rev31_acs if rev30_acs.get(key) != rev31_acs[key])
    changed_keys = sorted(
        key for key in set(block) | set(rev30_block)
        if key != "confirmation" and block.get(key) != rev30_block.get(key)
    )

    record["version_comparison"] = {
        "rev30_source": "reviews/PRD-0001.rev30.review.json",
        "rev31_source": "prd/PRD-0001.md#codist-prd",
        "method": "codist.canonical.prd_hash 口径：只排除 confirmation，包含 revision；递归排序、ensure_ascii=False、UTF-8",
        "rev30_prd_hash": rev30_hash,
        "rev31_prd_hash": digest,
        "excluded_keys": ["confirmation"],
        "changed_top_level_keys": changed_keys,
        "changed_requirements": changed_reqs,
        "changed_acceptance": changed_acs,
        "unchanged_inherited": {
            "requirements": len(rev31_reqs) - len(changed_reqs),
            "acceptance": len(rev31_acs) - len(changed_acs),
        },
    }
    record["previous_review_source"] = {
        "path": "reviews/PRD-0001.rev30.review.json",
        "sha256": hashlib.sha256(BASE.read_bytes()).hexdigest(),
        "issue_count": len(base["issues"]),
        "conclusion": base["review"]["conclusion"],
        "severity_counts": base["review"]["severity_counts"],
    }
    record["validation"]["writes_allowed"] = ["reviews/PRD-0001.rev31.review.json"]
    record["validation"]["prd_hash_recomputed"] = True

    waiver = {
        "requirement": "REQ-81",
        "authorization": base["blind_extraction"]["waiver"]["authorization"],
        "scope": "PRD rev31 的 delta 评审（AC-132、REQ-127、REQ-130）",
        "reason": "本轮是措辞与 case 命令的 delta 评审，未重做盲抽取；沿用 rev29/rev30 已完成的独立抽取，抽取差异清单为空。",
        "authority_source": "操作员 2026-11-11 会话明确授权代签与按 M5C→M6 方案推进；本豁免仅覆盖 rev31 增量。",
    }
    record["blind_extraction"] = {
        "schema": "codist/blind-extraction@1",
        "at": at,
        "independence_declared": True,
        "mode": "delta-review-inherits-rev29-extraction",
        "extractor": "codex-gpt-6-astra",
        "original_at": base["blind_extraction"].get("original_at"),
        "snapshot": "reviews/PRD-0001.rev30.review.json",
        "snapshot_sha256": hashlib.sha256(BASE.read_bytes()).hexdigest(),
        "diff": [],
        "diff_note": "rev31 增量来自本轮合同规定的三处对齐，不由新盲抽取产生；与 rev29/rev30 抽取的差异为空。",
        "waiver": waiver,
    }
    record["residuals"] = RESIDUALS

    OUT.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", OUT.name, "hash", digest, "at", at,
          "new", (p0, p1, p2), "changed_reqs", changed_reqs, "changed_acs", changed_acs)


if __name__ == "__main__":
    main()
