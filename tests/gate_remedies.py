"""测试侧全码扫描与状态码解除表（M7B T5 / REQ-155 / AC-181 c5）。

按设计稿 §3 T5 与裁减决定，只放测试侧，不新增产品侧 ``remedy_registry`` 模块。
三分类与 ``tests/fixtures/emitted-codes.json``（``EDIT_CANDIDATE``）共同构成
``src/codist/*.py`` AST 扫描全集（含独立码字面量与错误消息开头 ``CODE:`` 前缀）
的不相交三划分。
"""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path
from typing import Any

from tests.support import ROOT

#: 匹配独立产出码字面量（宁多勿漏）；排除末尾带 ``_`` 的前缀字面量（如 review_rubric.py:322 的 ``"E_RUBRIC_"``）。
CODE_PATTERN = re.compile(r"^(?:(?:E|W)_[A-Z0-9_]+|BLOCK_[A-Z0-9_]+)\Z")
#: 匹配写在错误消息或 f-string 开头的真实 CLI/运行期拒绝码（如 ``E_FAIL_ON_UNKNOWN: ...``）。
MESSAGE_CODE_PREFIX = re.compile(r"^((?:(?:E|W)_[A-Z0-9_]+|BLOCK_[A-Z0-9_]+)):")
SRC_DIR = ROOT / "src" / "codist"
EMITTED_CODES_FIXTURE = ROOT / "tests" / "fixtures" / "emitted-codes.json"


def scan_emitted_codes(src_dir: Path | None = None) -> set[str]:
    """用 AST 遍历 ``src/codist/*.py`` 全部产出码（独立常量 + 非文档串的消息开头 ``CODE:`` 前缀）。"""
    base = SRC_DIR if src_dir is None else Path(src_dir)
    found: set[str] = set()
    for path in sorted(base.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
        for node in ast.walk(tree):
            parent = parents.get(node)
            is_doc_expr = isinstance(parent, ast.Expr) and parent.value is node
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                val = node.value
                if CODE_PATTERN.fullmatch(val) and not val.endswith("_"):
                    found.add(val)
                elif not is_doc_expr and not isinstance(parent, ast.JoinedStr):
                    m = MESSAGE_CODE_PREFIX.match(val)
                    if m and not m.group(1).endswith("_"):
                        found.add(m.group(1))
            elif isinstance(node, ast.JoinedStr) and not is_doc_expr:
                if (
                    node.values
                    and isinstance(node.values[0], ast.Constant)
                    and isinstance(node.values[0].value, str)
                ):
                    m = MESSAGE_CODE_PREFIX.match(node.values[0].value)
                    if m and not m.group(1).endswith("_"):
                        found.add(m.group(1))
    return found


def load_edit_candidate(fixture_path: Path | None = None) -> list[str]:
    """读取冻结的 ``EDIT_CANDIDATE`` 有序码清单。"""
    path = EMITTED_CODES_FIXTURE if fixture_path is None else Path(fixture_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    codes = data.get("codes")
    if not isinstance(codes, list) or not all(isinstance(c, str) for c in codes):
        raise ValueError(f"{path} 的 codes 必须是字符串数组")
    return codes


def _state(
    scenario: str,
    remedy: list[list[str]],
    *,
    state_changes: list[str] | None = None,
    verify: list[list[str]] | None = None,
    alt_state_changes: list[str] | None = None,
    alt_remedy: list[list[str]] | None = None,
    human_decision_only: bool = False,
    note: str = "",
) -> dict[str, Any]:
    """构造一条状态门定义：显式拆分非 CLI 状态变更（state_changes）、变更 CLI（remedy）、复验 CLI（verify）及次路径（alt_*）。"""
    return {
        "scenario": scenario,
        "state_changes": list(state_changes or []),
        "remedy": remedy,
        "verify": list(verify or []),
        "alt_state_changes": list(alt_state_changes or []),
        "alt_remedy": list(alt_remedy or []),
        "human_decision_only": human_decision_only,
        "note": note,
    }


def _corrupt(
    remedy: list[list[str]],
    *,
    state_changes: list[str] | None = None,
    verify: list[list[str]] | None = None,
    note: str = "",
) -> dict[str, Any]:
    return {
        "state_changes": list(state_changes or []),
        "remedy": remedy,
        "verify": list(verify or []),
        "note": note,
    }


#: 跨制品状态 / 账本事实 / 时间与里程碑推进门禁：
#: 非 human_decision_only 条目必须全部在 test_gate_liveness.py 的场景族里被真实触发、
#: 逐码渲染并实跑其 remedy/verify 命令直至清零。
STATE_GATES: dict[str, dict[str, Any]] = {
    "E_AMEND_DROPS_ACCEPTED": _state(
        "HUMAN",
        [["{python}", "-m", "codist.drawing", "amend", "{drawing_file}", "--of", "{of_rev}",
          "--reason", "{reason}", "--root", "{root}", "--ack-drop-accepted"]],
        human_decision_only=True,
        note="操作员复核任务清单后确认丢受理，或恢复已受理任务块；不会自动重放受理事件",
    ),
    # --- 预算封顶 / 人工裁决类 BLOCK_*（8 条，全部 human_decision_only=True，均为可执行操作员决定命令） ---
    "BLOCK_AMEND_BUDGET": _state(
        "HUMAN",
        [
            [
                "{python}", "-m", "codist.drawing", "close", "{drawing_file}",
                "--reason", "{reason}", "--capability-ref", "{capability_ref}",
                "--scope", "{scope}", "--root", "{root}",
            ],
        ],
        human_decision_only=True,
        note="图纸修订/重开预算到顶，操作员裁决收口旧图后另立新图",
    ),
    "BLOCK_AUTH_REQUIRED": _state(
        "HUMAN",
        [
            [
                "{python}", "-m", "codist.drawing", "reopen", "{drawing_file}",
                "--reason", "{reason}", "--approved-by", "operator",
                "--capability-ref", "{capability_ref}", "--scope", "{scope}",
                "--root", "{root}",
            ],
        ],
        human_decision_only=True,
        note="操作越权或缺少操作员授权，须操作员签发授权重开/授能命令后再推进",
    ),
    "BLOCK_CONFIRM_REQUIRED": _state(
        "HUMAN",
        [["{python}", "-m", "codist.doctor", "--rules", "--confirmed", "--root", "{root}"]],
        human_decision_only=True,
        note="规则块首次注入尚未获操作员确认，须操作员带 --confirmed 显式落盘",
    ),
    "BLOCK_LEDGER_UNRECOVERABLE": _state(
        "HUMAN",
        [["{python}", "-m", "codist.ledger", "recover", "--root", "{root}"]],
        state_changes=["operator_restore_ledger_backup"],
        verify=[["{python}", "-m", "codist.ledger", "verify", "--full", "--root", "{root}"]],
        human_decision_only=True,
        note="账本自动恢复失败，操作员从备份恢复事件段后执行 ledger recover 并全链复验",
    ),
    "BLOCK_REQUIREMENT_CONFLICT": _state(
        "HUMAN",
        [
            [
                "{python}", "-m", "codist.prd", "confirm", "{prd_file}",
                "--by", "operator", "--authorized-by", "{authorization}",
                "--at", "{at}", "--resign", "--root", "{root}",
            ],
        ],
        state_changes=["operator_resolve_prd_conflict"],
        verify=[["{python}", "-m", "codist.prd", "check", "--stage", "list", "{prd_file}", "--root", "{root}"]],
        human_decision_only=True,
        note="两条需求互斥冲突，操作员裁决修改 PRD 后显式重签确认并校验",
    ),
    "BLOCK_REVIEW_WAIVER": _state(
        "HUMAN",
        [
            [
                "{python}", "-m", "codist.review", "waive",
                "--root", "{root}",
                "--type", "{artifact_type}",
                "--artifact-id", "{artifact_id}",
                "--revision", "{revision}",
                "--expires-at", "{expires_at}",
                "--authorization", "{authorization}",
                "--reason", "{reason}",
                "--at", "{at}",
            ],
        ],
        human_decision_only=True,
        note="评审轮次预算耗尽，操作员按授权来源落 review.waived 豁免或决定返工",
    ),
    "BLOCK_SCOPE_CHANGE": _state(
        "HUMAN",
        [
            [
                "{python}", "-m", "codist.drawing", "amend",
                "--reason", "scope", "--of", "{of_rev}", "{drawing_file}", "--root", "{root}",
            ],
        ],
        human_decision_only=True,
        note="修复超出既定范围，操作员批准范围变更后执行 drawing amend --reason scope 留痕",
    ),
    "BLOCK_VERDICT_CONFLICT": _state(
        "HUMAN",
        [
            [
                "{python}", "-m", "codist.review", "waive",
                "--root", "{root}",
                "--type", "{artifact_type}",
                "--artifact-id", "{artifact_id}",
                "--revision", "{revision}",
                "--expires-at", "{expires_at}",
                "--authorization", "{authorization}",
                "--reason", "{reason}",
                "--at", "{at}",
            ],
        ],
        human_decision_only=True,
        note="独立评审与反驳证据对等，操作员终裁落 review.waived 豁免或退回返工",
    ),
    # --- F2：PRD 改已认领 REQ → 缺 impact@2 → 记录 → 冻结冲突派工 → align 修订 + 受理 → 解除 ---
    "E_IMPACT_MISSING": _state(
        "F2",
        [
            [
                "{python}", "-m", "codist.impact_cone", "record",
                "--root", "{root}", "--prd-rev", "{prd_rev}", "--arch-rev", "{arch_rev}",
                "--level", "minor", "--milestones", "{milestone}",
                "--summary", "{summary}", "--rationale", "{rationale}",
                "--decided-by", "operator", "--at", "{at}",
                "--defenses", "{defenses}", "--write",
            ],
        ],
        verify=[
            [
                "{python}", "-m", "codist.impact_cone", "check",
                "--pair", "PRD-0001.rev{prd_rev}__ARCH-0001.rev{arch_rev}",
                "--root", "{root}", "--json",
            ],
        ],
        note="新 (prd_rev, arch_rev) 对缺少 impact@2 影响面记录",
    ),
    "E_IMPACT_HOLD": _state(
        "F2",
        [
            [
                "{python}", "-m", "codist.impact_cone", "record",
                "--root", "{root}", "--prd-rev", "{prd_rev}", "--arch-rev", "{arch_rev}",
                "--level", "minor", "--milestones", "{milestone}",
                "--summary", "{summary}", "--rationale", "{rationale}",
                "--decided-by", "operator", "--at", "{at}",
                "--defenses", "{defenses}", "--write",
            ],
        ],
        verify=[
            [
                "{python}", "-m", "codist.impact_cone", "check",
                "--pair", "PRD-0001.rev{prd_rev}__ARCH-0001.rev{arch_rev}",
                "--root", "{root}", "--json",
            ],
        ],
        alt_state_changes=["prepare_claiming_arch_file"],
        alt_remedy=[
            [
                "{python}", "-m", "codist.arch", "register",
                "{arch_file}", "--no-placeholder", "--root", "{root}",
            ],
            [
                "{python}", "-m", "codist.impact_cone", "record",
                "--root", "{root}", "--prd-rev", "{prd_rev}", "--arch-rev", "{arch_rev}",
                "--level", "minor", "--milestones", "{milestone}",
                "--summary", "{summary}", "--rationale", "{rationale}",
                "--decided-by", "operator", "--at", "{at}",
                "--defenses", "{defenses}", "--write",
            ],
        ],
        note="影响面 hold 生效（缺记录或 degraded_unknown），落合规 complete impact@2（或先注册认领 ARCH 再记录）后解除",
    ),
    "E_ALIGNMENT_REQUIRED": _state(
        "F2",
        [
            [
                "{python}", "-m", "codist.impact_cone", "record",
                "--root", "{root}", "--prd-rev", "{prd_rev}", "--arch-rev", "{arch_rev}",
                "--level", "minor", "--milestones", "{milestone}",
                "--summary", "{summary}", "--rationale", "{rationale}",
                "--decided-by", "operator", "--at", "{at}",
                "--defenses", "{defenses}", "--write",
            ],
            [
                "{python}", "-m", "codist.drawing", "amend",
                "--reason", "align", "--of", "{of_rev}", "{align_drawing}", "--root", "{root}",
            ],
        ],
        state_changes=["supervisor_accept_align_task:task.accepted"],
        verify=[
            [
                "{python}", "-m", "codist.impact_cone", "check",
                "--pair", "PRD-0001.rev{prd_rev}__ARCH-0001.rev{arch_rev}",
                "--root", "{root}", "--json",
            ],
        ],
        note="待对齐集合非空：记录 impact@2、执行 drawing amend --reason align 并落 task.accepted 后解除",
    ),
    # --- F3：impact@2 被篡改或漏答 → 重新记录 → 解除 ---
    "E_IMPACT_CONE_MISMATCH": _state(
        "F3",
        [
            [
                "{python}", "-m", "codist.impact_cone", "record",
                "--root", "{root}", "--prd-rev", "{prd_rev}", "--arch-rev", "{arch_rev}",
                "--level", "minor", "--milestones", "{milestone}",
                "--summary", "{summary}", "--rationale", "{rationale}",
                "--decided-by", "operator", "--at", "{at}",
                "--defenses", "{defenses}", "--write",
            ],
        ],
        verify=[
            [
                "{python}", "-m", "codist.impact_cone", "check",
                "--pair", "PRD-0001.rev{prd_rev}__ARCH-0001.rev{arch_rev}",
                "--root", "{root}", "--json",
            ],
        ],
        note="impact@2 的 cone.sha256 或 cone.inputs[] 与账本权威清单重算值不符",
    ),
    "E_IMPACT_CONE_UNANSWERED": _state(
        "F3",
        [
            [
                "{python}", "-m", "codist.impact_cone", "record",
                "--root", "{root}", "--prd-rev", "{prd_rev}", "--arch-rev", "{arch_rev}",
                "--level", "minor", "--milestones", "{milestone}",
                "--summary", "{summary}", "--rationale", "{rationale}",
                "--decided-by", "operator", "--at", "{at}",
                "--defenses", "{defenses}", "--write",
            ],
        ],
        verify=[
            [
                "{python}", "-m", "codist.impact_cone", "check",
                "--pair", "PRD-0001.rev{prd_rev}__ARCH-0001.rev{arch_rev}",
                "--root", "{root}", "--json",
            ],
        ],
        note="impact@2 的 three_defenses.contract_break 漏答 second_order 目标或证据路径缺失",
    ),
    # --- F4：已注册 ARCH 订阅 REQ 真变化 → 注册新 ARCH；图纸 E_ARCH_STALE → align 修订 ---
    "E_ARCH_PRD_NOT_LATEST": _state(
        "F4",
        [
            [
                "{python}", "-m", "codist.arch", "register",
                "{arch_file}", "--no-placeholder", "--root", "{root}",
            ],
        ],
        state_changes=["prepare_arch_rev2_file"],
        verify=[
            ["{python}", "-m", "codist.arch", "check", "{arch_file}", "--root", "{root}", "--json"],
        ],
        note="已注册 ARCH 订阅的 PRD 切片发生实质变化，升版写入新 ARCH 文件并执行 arch register",
    ),
    "E_ARCH_STALE": _state(
        "F4",
        [
            [
                "{python}", "-m", "codist.drawing", "amend",
                "--reason", "align", "--of", "{of_rev}", "{align_drawing}", "--root", "{root}",
            ],
        ],
        state_changes=["sync_working_drawing_to_aligned_rev"],
        verify=[
            [
                "{python}", "-m", "codist.drawing", "check", "--stage", "list",
                "{working_drawing}", "--root", "{root}", "--json",
            ],
        ],
        note="上游 ARCH 升版且消费切片实质变化，图纸升版重钉并完成对齐修订",
    ),
    # --- F5：评审因真切片变化 stale / 缺独立评审占位或记录 → 重评或落占位 → 解除 ---
    "E_REVIEW_RECORD_STALE": _state(
        "F5",
        [
            [
                "{python}", "-m", "codist.review", "request",
                "--root", "{root}", "--type", "arch",
                "--artifact", "{artifact}", "--at", "{at}",
            ],
        ],
        state_changes=["write_refreshed_review_pinned_to_latest_prd"],
        verify=[
            [
                "{python}", "-m", "codist.review", "check",
                "--type", "arch", "--root", "{root}", "--json",
            ],
        ],
        note="上游 PRD/ARCH/里程碑发生真实切片变化，既有评审结论作废，申请重评并落新评审记录后复验",
    ),
    "E_PLACEHOLDER_MISSING": _state(
        "F5",
        [
            [
                "{python}", "-m", "codist.review", "request",
                "--root", "{root}", "--type", "arch",
                "--artifact", "{artifact}", "--at", "{at}",
            ],
            [
                "{python}", "-m", "codist.arch", "register",
                "{arch_file}", "--root", "{root}", "--json",
            ],
        ],
        state_changes=["write_matching_review_placeholder"],
        verify=[
            [
                "{python}", "-m", "codist.review_placeholder", "check",
                "{placeholder_file}", "--root", "{root}", "--json",
            ],
            [
                "{python}", "-m", "codist.arch", "check",
                "{arch_file}", "--root", "{root}", "--placeholder", "--json",
            ],
        ],
        note="候选制品本身无错，跨制品缺少匹配摘要的独立评审占位或评审记录；不改候选，落占位后注册门放行",
    ),
    # --- F6：双锚/到期例外（里程碑收口或时间推进触发）→ 逐项清例外/改代码（state_changes）+ 独立复验（verify） ---
    "E_ARCH_LAYER_IMPORT_OVERDUE": _state(
        "F6",
        [],
        state_changes=["remove_layer_violation_and_clear_layers_allowlist"],
        verify=[
            ["{python}", "-m", "codist.arch", "check", "{arch_file}", "--root", "{root}", "--json"],
        ],
        note="arch/layers-allowlist.json 双锚例外逾期，移除越层导入并清例外后复验 arch check",
    ),
    "E_ARCH_CLOCK_READ": _state(
        "F6",
        [],
        state_changes=["inject_clock_and_clear_clock_allowlist"],
        verify=[
            ["{python}", "-m", "codist.arch", "check", "{arch_file}", "--root", "{root}", "--json"],
        ],
        note="arch/clock-allowlist.json 双锚例外逾期，改为注入时钟并清例外后复验 arch check",
    ),
    "E_ARCH_RATCHET": _state(
        "F6",
        [],
        state_changes=["clear_ratchet_allowlist"],
        verify=[
            [
                "{python}", "-m", "codist.closure", "check",
                "--milestone", "{milestone}", "--root", "{root}", "--now", "{now}", "--json",
            ],
        ],
        note="arch/ratchet.json 双锚例外到期或锚在已收口里程碑，清例外/降行数后复验 closure check",
    ),
    "E_RUN_DEBT_EXPIRED": _state(
        "F6",
        [],
        state_changes=["remove_expired_run_debt"],
        verify=[
            [
                "{python}", "-m", "codist.closure", "check",
                "--milestone", "{milestone}", "--root", "{root}", "--now", "{now}", "--json",
            ],
        ],
        note="drawings/RUN-DEBT.json 到期，清债后复验 closure check",
    ),
    "E_PORT_EXEMPTION_EXPIRED": _state(
        "F6",
        [],
        state_changes=["clear_expired_portability_exemptions"],
        verify=[
            [
                "{python}", "-m", "codist.portability", "check",
                "--paths-from", "{paths_from}", "--root", "{root}", "--now", "{now}",
            ],
        ],
        note="docs/PORTABILITY-EXEMPTIONS.json 豁免到期，清除后复验 portability check",
    ),
    # --- F8：收口被未完成的 align / retires / 里程碑前置挡住 → 落地退役并收口 ---
    "E_ALIGN_RETIRE_REQUIRED": _state(
        "F8",
        [
            [
                "{python}", "-m", "codist.closure", "confirm",
                "--milestone", "{milestone}", "--root", "{root}", "--now", "{now}", "--json",
            ],
        ],
        state_changes=["retire_old_symbols_and_land_tests"],
        verify=[
            [
                "{python}", "-m", "codist.closure", "check",
                "--milestone", "{milestone}", "--root", "{root}", "--now", "{now}", "--json",
            ],
        ],
        note="kind:align 任务的 retires[] 谓词尚未在代码库中满足，完成退役后复验并收口通过",
    ),
    "E_MILESTONE_NOT_READY": _state(
        "F8",
        [
            [
                "{python}", "-m", "codist.closure", "confirm",
                "--milestone", "{milestone}", "--root", "{root}", "--now", "{now}", "--json",
            ],
        ],
        state_changes=["retire_old_symbols_and_land_tests"],
        verify=[
            [
                "{python}", "-m", "codist.closure", "check",
                "--milestone", "{milestone}", "--root", "{root}", "--now", "{now}", "--json",
            ],
        ],
        note="里程碑任务或验收证据尚未就绪，补齐实现与验收证据后复验并收口通过",
    ),
    # --- F9：空账本初始注册、图纸激活、派生进度与里程碑 ARCH pin/hold 状态门 ---
    "E_LEDGER_EMPTY": _state(
        "F9",
        [
            [
                "{python}", "-m", "codist.arch", "register",
                "{arch_file}", "--no-placeholder", "--root", "{root}",
            ],
        ],
        note="账本无任何事件时 codist.plan 拒绝生成进度；完成首个制品注册落账后解除",
    ),
    "E_DRAWING_NOT_ACTIVE": _state(
        "F9",
        [
            [
                "{python}", "-m", "codist.dispatch", "activate",
                "--drawing-id", "{drawing_id}", "--revision", "{drawing_rev}",
                "--at", "{at}", "--root", "{root}",
            ],
        ],
        note="已注册图纸尚未激活，派工前须经 dispatch activate 落 drawing.activated",
    ),
    "E_PROGRESS_MISSING": _state(
        "F9",
        [
            ["{python}", "-m", "codist.plan", "--write", "--root", "{root}"],
        ],
        verify=[
            ["{python}", "-m", "codist.plan", "--check", "--root", "{root}"],
        ],
        note="docs/PROGRESS.md 缺失，执行 codist.plan --write 派生落盘后复验",
    ),
    "E_PROGRESS_STALE": _state(
        "F9",
        [
            ["{python}", "-m", "codist.plan", "--write", "--root", "{root}"],
        ],
        verify=[
            ["{python}", "-m", "codist.plan", "--check", "--root", "{root}"],
        ],
        note="账本或计划推进后 docs/PROGRESS.md 过期，执行 codist.plan --write 刷新后复验",
    ),
    "E_MS_ARCH_STALE": _state(
        "F9",
        [
            [
                "{python}", "-m", "codist.milestones", "--root", "{root}",
                "confirm", "{milestones_file}", "--now", "{now}", "--json",
            ],
        ],
        state_changes=["repin_milestones_draft_to_latest_arch"],
        note="ARCH 已升版，重钉里程碑草案 arch pin 后执行 milestones confirm",
    ),
    "E_MS_ARCH_HOLD": _state(
        "F9",
        [
            [
                "{python}", "-m", "codist.impact_cone", "record",
                "--root", "{root}", "--prd-rev", "{prd_rev}", "--arch-rev", "{arch_rev}",
                "--level", "minor", "--milestones", "{milestone}",
                "--summary", "{summary}", "--rationale", "{rationale}",
                "--decided-by", "operator", "--at", "{at}",
                "--defenses", "{defenses}", "--write",
            ],
            [
                "{python}", "-m", "codist.milestones", "--root", "{root}",
                "confirm", "{milestones_file}", "--now", "{now}", "--json",
            ],
        ],
        note="里程碑确认被当前 (prd, arch) 对影响面 hold 挡住，落合规 impact@2 后重新 confirm",
    ),
}


#: 账本、派生缓存/快照或宿主环境损坏：解除命令为 ledger recover / arch rebuild / drawing registry rebuild / doctor。
CORRUPT_ENV: dict[str, dict[str, Any]] = {
    # 随 34af6eb 更新：旁路 JSONL 污染整个评审目录，同一候选报告无需修改。
    "E_REVIEW_JSONL_FORBIDDEN": _corrupt(
        [],
        state_changes=["archive_review_jsonl_outside_reviews"],
        verify=[["{python}", "-m", "codist.review", "check", "{report}", "--blast", "--root", "{root}"]],
        note="把 reviews/ 下所有 review.jsonl 原样移出该目录，再验证原候选；不得改写正式 JSON 报告",
    ),
    "E_LEDGER": _corrupt(
        [["{python}", "-m", "codist.ledger", "recover", "--root", "{root}"]],
        verify=[["{python}", "-m", "codist.ledger", "verify", "--full", "--root", "{root}"]],
        note="只读入口（如 codist.next）读到损坏或不可用账本，恢复并全链复验",
    ),
    "E_LEDGER_MISSING": _corrupt(
        [["{python}", "-m", "codist.ledger", "recover", "--root", "{root}"]],
        note="账本目录或活跃事件段缺失",
    ),
    "E_SEGMENT_TAMPERED": _corrupt(
        [["{python}", "-m", "codist.ledger", "recover", "--root", "{root}"]],
        state_changes=["restore_untampered_ledger_segment"],
        verify=[["{python}", "-m", "codist.ledger", "verify", "--full", "--root", "{root}"]],
        note="账本段被篡改、哈希链断开或 seq 空洞，恢复原始段后 recover 并复验",
    ),
    "E_HEAD_MISMATCH": _corrupt(
        [["{python}", "-m", "codist.ledger", "recover", "--root", "{root}"]],
        verify=[["{python}", "-m", "codist.ledger", "verify", "--full", "--root", "{root}"]],
        note="ledger/HEAD.json 与事件链尾不一致，经 ledger recover 重建 HEAD",
    ),
    "E_LEDGER_BUSY": _corrupt(
        [],
        verify=[["{python}", "-m", "codist.ledger", "verify", "--full", "--root", "{root}"]],
        note="另一写者持有账本锁，待锁释放后重试",
    ),
    "E_LEDGER_SCHEMA": _corrupt(
        [["{python}", "-m", "codist.ledger", "recover", "--root", "{root}"]],
        state_changes=["restore_valid_ledger_envelope"],
        verify=[["{python}", "-m", "codist.ledger", "verify", "--full", "--root", "{root}"]],
        note="账本事件封套格式损坏，恢复合法段后 recover 并复验",
    ),
    "E_ARCH_SNAPSHOT_MISSING": _corrupt(
        [["{python}", "-m", "codist.arch", "rebuild", "--root", "{root}"]],
        state_changes=["restore_arch_snapshot_bytes"],
        note="已注册 ARCH 的磁盘快照缺失，恢复快照原始字节后 arch rebuild",
    ),
    "E_ARCH_SNAPSHOT_HASH": _corrupt(
        [["{python}", "-m", "codist.arch", "rebuild", "--root", "{root}"]],
        state_changes=["restore_arch_snapshot_bytes"],
        note="已注册 ARCH 快照被篡改，恢复原始字节后 arch rebuild",
    ),
    "E_ARCH_PRD_REGISTRY": _corrupt(
        [["{python}", "-m", "codist.prd", "register", "prd/PRD-0001.md", "--root", "{root}"]],
        note="prd/REGISTRY.json 缺失或损坏，须重建 PRD 索引",
    ),
    "E_REGISTRY_DRIFT": _corrupt(
        [["{python}", "-m", "codist.drawing", "registry", "rebuild", "--root", "{root}"]],
        verify=[["{python}", "-m", "codist.drawing", "registry", "rebuild", "--check", "--root", "{root}"]],
        note="drawings/REGISTRY.json 与账本事件漂移，经 drawing registry rebuild 重建",
    ),
    "E_REGISTRY_ARTIFACT": _corrupt(
        [["{python}", "-m", "codist.drawing", "registry", "rebuild", "--root", "{root}"]],
        state_changes=["restore_drawing_artifact_bytes"],
        note="drawings/<id>.rev<n>.json 产物损坏或缺失，恢复产物后重建索引",
    ),
    "E_REGISTRY_ORPHAN": _corrupt(
        [["{python}", "-m", "codist.drawing", "registry", "rebuild", "--root", "{root}"]],
        note="drawings/REGISTRY.json 存在账本无对应事件的孤儿条目，核查后重建索引",
    ),
    "E_REGISTRY_MISMATCH": _corrupt(
        [
            ["{python}", "-m", "codist.ledger", "recover", "--root", "{root}"],
            ["{python}", "-m", "codist.drawing", "registry", "rebuild", "--root", "{root}"],
        ],
        note="registry、账本事件与磁盘产物三方不一致",
    ),
    "E_ARCH_CLOCK_STRUCTURE": _corrupt(
        [["{python}", "-m", "codist.doctor", "--root", "{root}"]],
        state_changes=["restore_clock_source_bytes"],
        note="src/codist/clock.py 核准字节被篡改或存在同名遮蔽，恢复源码并经 doctor 复核",
    ),
    "E_ARCH_MODULE_UNREADABLE": _corrupt(
        [["{python}", "-m", "codist.doctor", "--root", "{root}"]],
        note="工作区缺少可读 src/codist Python 模块",
    ),
    "E_ARCH_LAYER_IMPORT_INPUT": _corrupt(
        [["{python}", "-m", "codist.doctor", "--root", "{root}"]],
        note="Python 源码语法损坏或 arch/layers-allowlist.json 不可读",
    ),
    "E_RUBRIC_FACTS_UNREADABLE": _corrupt(
        [["{python}", "-m", "codist.arch", "rebuild", "--root", "{root}"]],
        note="被评审制品或历史注册快照在磁盘损坏不可读",
    ),
    "E_CHANNEL_CONFIG": _corrupt(
        [["{python}", "-m", "codist.doctor", "--root", "{root}"]],
        note="worker/<type>.json 通道配置缺失或格式损坏，修复配置后复核",
    ),
    "E_DOCTOR_MISSING": _corrupt(
        [["{python}", "-m", "codist.doctor", "--root", "{root}"]],
        note="宿主环境缺少必需解释器、依赖包、布局或凭据",
    ),
    "E_DSH_AUTH": _corrupt(
        [["{python}", "-m", "codist.doctor", "--root", "{root}"]],
        note="DSH 通道凭据失效或未配置",
    ),
    "E_DSH_CREATE_REJECTED": _corrupt(
        [["{python}", "-m", "codist.doctor", "--root", "{root}"]],
        note="DSH 通道拒绝新建会话",
    ),
    "E_DSH_PROMPT_REJECTED": _corrupt(
        [["{python}", "-m", "codist.doctor", "--root", "{root}"]],
        note="DSH 通道拒绝投递提示词",
    ),
    "E_DSH_UNREACHABLE": _corrupt(
        [["{python}", "-m", "codist.doctor", "--root", "{root}"]],
        note="DSH 通道服务不可达",
    ),
    "E_DRY_RUN_RUNNER_FAILED": _corrupt(
        [["{python}", "-m", "codist.doctor", "--root", "{root}"]],
        note="干跑隔离运行器异常退出",
    ),
    "E_DRY_RUN_WROTE_REPO": _corrupt(
        [["{python}", "-m", "codist.doctor", "--root", "{root}"]],
        note="干跑隔离被破坏并污染仓库工作树",
    ),
    "E_INTERNAL": _corrupt(
        [["{python}", "-m", "codist.doctor", "--root", "{root}"]],
        note="运行期内部故障，须排查宿主环境后重试",
    ),
    "E_CONFIG_WRITE_CONFLICT": _corrupt(
        [["{python}", "-m", "codist.config", "write", "--root", "{root}", "--scope", "{scope}"]],
        state_changes=[
            "inspect_original_and_current_config_dir_for_scope",
            "restore_real_config_dir_and_pipe_verified_layer_json_to_stdin",
        ],
        verify=[
            ["{python}", "-m", "codist.config", "validate", "--root", "{root}"],
            ["{python}", "-m", "codist.config", "read", "--root", "{root}"],
        ],
        note=(
            "agents.json 原子替换完成后父目录标识复核失败（写入期间目录被移动或替换）；"
            "先核查原目录与当前目录在目标 scope（global 对应 $CODIST_HOME/agents.json，未设 CODIST_HOME 时为 ~/.codist/agents.json；"
            "project 对应 <root>/.codist/agents.json）的实际落盘，"
            "恢复真实目录后必须从 stdin 读入经核对的整层 JSON 喂给 codist.config write 重写该层（空输入不能重写），"
            "再执行 config validate 与 read 复验"
        ),
    ),
    "E_LEDGER_VIEW": _corrupt(
        [
            ["{python}", "-m", "codist.ledger", "recover", "--root", "{root}"],
            ["{python}", "-m", "codist.drawing", "registry", "rebuild", "--root", "{root}"],
        ],
        state_changes=["locate_and_restore_corrupted_registered_drawing_or_view_source_from_exception"],
        verify=[
            ["{python}", "-m", "codist.ledger", "view", "--tier", "{tier}", "--root", "{root}"],
            ["{python}", "-m", "codist.ledger", "verify", "--full", "--root", "{root}"],
        ],
        note=(
            "ledger view 投影兜底捕获 OSError/ValueError（含已注册图纸无法通过真实性核验或底层账本/债务文件损坏）；"
            "ledger recover 仅修复 HEAD/缺失空 current、registry rebuild 不修复坏图纸，"
            "须先按异常明细定位并按损坏对象修复（恢复损坏的已注册图纸、账本段或债务文件），必要时再执行 ledger recover 与 drawing registry rebuild，"
            "最后用 ledger view --tier {tier} 重放原调用层并执行 ledger verify --full 全链校验（原调用是 L2 时必须重放 L2，L1 成功不算恢复收据）"
        ),
    ),
}
