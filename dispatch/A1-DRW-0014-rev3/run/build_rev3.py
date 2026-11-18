from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime

from run_steps import (MD, REVIEW_STEP, ROOT, RUN, block,
                       review_codes, review_is_pending, selected_steps, step_runs, write_plan_baseline)

from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger

BACKUP = RUN.parent / "DRW-0014.rev2.md"
PROBE = "{python} dispatch/A1-DRW-0014-rev3/run/probe.py "
PREFIX = "{python} -m "
TEST = PREFIX + "unittest tests.drw0014_rev3_probes.Evidence.test_"
CAPABILITY = "operator@2026-11-18T14:55+08:00:C3B-rework-DRW-0014#milestone-override"
FENCE = re.compile(r"(?<=```codist-drawing\n).*?(?=\n```)", re.S)
RECEIPT = RUN.parent / "confirm.md"
SIGN_STATE = RUN / "sign-state.json"
SUPERSEDED = RUN.parent / "superseded-r1"
PLAN_TEST = PREFIX + "unittest tests.drw0014_rev3_probes.PlanTest.test_rev2_registered_then_rev3_draft"
PLAN_EXPECT = ("临时根执行真实 plan --check：已注册 rev2 经 --write 生成进度后退出 0；换未注册 rev3 后退出 2"
               "（E_PROGRESS_STALE），派生文本只改 M4 行的图纸/状态和 DRW-0014 行的版本/注册状态，恰好两行。")
REVIEW_EXPECT = ("只读检查本稿结构及同版评审门；评审未落盘时保留实际退出与拒绝码，"
                 "由督导在评审落盘后复跑并记 run/06-post-review-check.out")


def run(command, exit_code=0):
    return {"cmd": command, "expect_exit": exit_code}


def set_step(task, number, command, assertion):
    step = task["steps"][number - 1]
    reference = f"C-{number:02d}"
    assert step["run"]["id"] == reference
    step.update(intent="green", action=assertion, do=assertion, expect=f"{reference} 退出 0：{assertion}")
    step["run"].update(run(command))
    for expected in task["expected"]:
        if expected.get("kind") == "machine" and expected.get("run") == reference:
            expected["assert"] = assertion


def add_step(task, command, assertion):
    number = len(task["steps"]) + 1
    reference = f"C-{number:02d}"
    task["steps"].append({"n": number, "intent": "green", "run": {"id": reference}})
    task["expected"].append({"kind": "machine", "id": f"X-{number:02d}", "run": reference})
    task["done_when"]["evidence"].append(reference)
    set_step(task, number, command, assertion)


def build():
    text = BACKUP.read_text(encoding="utf-8")
    drawing = json.loads(FENCE.search(text).group())
    drawing["revision"] = 3
    prose, fence = text.split("<!-- codist-drawing:begin -->", 1)
    prose = prose.replace("**rev2**", "**rev3**").replace(
        "`confirmation` 由督导代签。", "`confirmation` 按 seq277 操作员授权在最终干跑落盘后确认。")
    prose = prose.replace(
        "  baseline 复核”。`created` 只用于本图/A5 真正新建的 8 份 `dispatch/DRW-0014/T0x/receipt.md`\n"
        "  与 `tests/test_artifact_review.py`。",
        "  baseline 复核”。`created` 包含原施工交付的 8 份 `dispatch/DRW-0014/T0x/receipt.md`\n"
        "  与 `tests/test_artifact_review.py`，以及 rev3 新增的验证文件 `tests/drw0014_rev3_probes.py`。")
    prose = prose.replace("三档×四通道×两个 hold 制品 + PRD/ARCH 注册入口复跑", "三档×四通道及无通道对照，同格验证四类制品")
    prose = re.sub(r"（17 条目标模块复跑 \+ PRD 一致性）。*?入口 \*\*15\*\*（13 \+ EP-14/EP-15）。",
                   "（真实根命令、固定快照与目标测试）。17 条 AC 仍逐条落在 `traces.ac_refs`。\n"
                   "本轮修正回滚注册未接影响面门的缺口；其余 baseline 不改实现。", prose, flags=re.S)
    prose = re.sub(r"- \*\*`ledger#main` 已移交给 T07\*\*：.*?\n- \*\*EP-14",
                   "- **`ledger#main` 仅外部消费**：由 `DRW-0002/T09` 交付，T08/C-10 真实调用；\n"
                   "  T07 交付 `ledger_core`，不申报 `ledger` 属主，不登记新移交。\n- **EP-14", prose, flags=re.S)
    prose = prose.replace("；影响面缺失另由 T05/C-03 的影响面门判", "；真实 ARCH 注册缺记录拒绝且不追加事件")
    prose = prose.replace(" + `tests.test_prd_registration` + `tests.test_arch_register`；T08/C-01 复跑",
                          "；矩阵内调用真实 PRD/ARCH 注册；T08/C-01 复跑")
    prose = re.sub(r"## 4 .*?(?=## 5)", "## 4 rev3 相对 rev2 改了什么\n\n"
                   "| 复评 | 修改 |\n|---|---|\n"
                   "| R01 | T08/C-16 首次过门追加一次，再重复短路；C-18 单独证明首次被挡且不追加。 |\n"
                   "| R02 | T01/C-02 新回滚先核验目标与比较基线快照，再核影响面；失败不写快照或事件；幂等重放顺序不变。 |\n"
                   "| R03 | T07/C-02 同一矩阵的每格分别走 PRD/ARCH 真注册，并核对事件。 |\n"
                   "| R04 | W-25/W-26、W-38…W-41 以合法 CLI、真实阻塞对和无副作用断言复跑。 |\n"
                   "| R05 | T08/C-15 固定 PRD rev33，按 seq244 重算 `prd_hash`。 |\n"
                   "| R06 | T07 不再申报 `ledger#main`；T08/C-10 只消费 DRW-0002/T09 的入口。 |\n"
                   "| R07 | 临时根验 plan 退出 0/2 与恰好两行差异；真实根注册前证据独立保留，注册后督导复跑。保留 strict claims、全档 findings 和目标测试。 |\n"
                   "| R08 | 负例码从实际输出或通过的测试断言读取，缺码即失败。 |\n"
                   "| R09 | W-31 改向实际哈希链校验；W-34 验收口缺口投影；W-35 喂可派生但过期的进度。 |\n"
                   "| R10 | T01/C-04、T08/C-03 只判可重建；对照显示现存索引落后，不写回。 |\n"
                   "| R11 | 按最终干跑摘要签字，并绑定 MD 及摘要 SHA-256。 |\n\n", prose, flags=re.S)

    tasks = {task["task_id"]: task for task in drawing["tasks"]}
    registry = TEST + "rebuild"
    claims = TEST + "claims_baseline"
    matrix = PREFIX + "unittest tests.test_impact_matrix"
    dispatch = TEST + "dispatch_replay"
    closure = TEST + "closure_pass"
    set_step(tasks["T01"], 2, PREFIX + "unittest tests.test_arch_rollback",
             "回滚新 revision + rollback_of；同内容不 stale；验目标和基线快照、签字及影响面，"
             "拒绝时无快照或新增事件；合法新回滚与幂等重放均通过")
    set_step(tasks["T01"], 4, registry, "只读推导 ARCH 索引且未写；现存投影差异仅报告")
    rollback = tasks["T01"]
    for item in rollback["deliverables"]:
        if item.get("id") == "D-05" or "rollback_of 形状" in item.get("shape", ""):
            item["shape"] = "AC-115：新 revision + rollback_of，缺签字或合法影响面记录即拒；同内容不 stale"
    rollback["must_not"] = [item for item in rollback["must_not"] if "不得声称 arch 注册链" not in item]
    rollback["must_not"].append("不得用下游影响面 hold 冒充回滚注册门，也不得在缺合法记录时写快照或事件")
    set_step(tasks["T03"], 4, PLAN_TEST, PLAN_EXPECT)
    matrix_claim = "三档×四通道及无通道对照：每格里程碑/图纸 hold，另各走新 PRD、非回滚 ARCH 真注册并核对事件"
    set_step(tasks["T05"], 3, matrix, matrix_claim)
    t07 = tasks["T07"]
    t07["declarations"]["authority_of"].remove("ledger#main")
    t07["declarations"]["authority_of"].remove("ledger_core#verify_events")
    t07["declarations"]["authority_of"].append("ledger_core#verify_chain")
    tasks["T05"]["declarations"]["authority_of"].append("closure#_hold_gap_rows")
    tasks["T03"]["declarations"]["authority_of"].append("plan_model#derive")
    tasks["T03"]["declarations"]["authority_of"].remove("plan_model#plan_document")
    tasks["T03"]["declarations"]["authority_of"].append("milestones#check_scale")
    tasks["T08"]["declarations"]["authority_of"].remove("prd_revision#scan_impact")
    tasks["T08"]["declarations"]["authority_of"].append("prd_revision#scan_report")
    tasks["T01"]["declarations"]["created"].append({
        "path": "tests/drw0014_rev3_probes.py", "reason": "rev3 CLI 验证入口；不持有被调用模块"})
    matrix_command = t07["steps"][1]["run"]["cmd"]
    set_step(t07, 2, matrix_command, matrix_claim + "；既有注册回归与码/fix/变异测试仍保留")
    for task_id in ("T05", "T07"):
        for item in tasks[task_id]["deliverables"]:
            if "POINTS" in item.get("shape", ""):
                item["shape"] = matrix_claim

    t08 = tasks["T08"]
    target_tests = t08["steps"][13]["run"]["cmd"]
    for number, command, assertion in (
        (3, registry, "只读推导 ARCH 索引且未写；现存投影差异仅报告"),
        (8, claims, "真实根 claims check --strict 退出 2，错误码及定位与已落盘基线精确相等"),
        (10, TEST + "ledger_full", "实际执行 ledger verify --full，消费 DRW-0002/T09 的 ledger#main"),
        (11, PREFIX + "codist.drawing check --stage list drawings/DRW-0014.md", REVIEW_EXPECT),
        (14, TEST + "findings", "在真实根枚举 p0、p1、p2、p3 全部 findings 并合并计数"),
        (15, TEST + "prd_pin", "PRD-0001.rev33.json 外层及机器块 revision=33；规范化 prd_hash 等于产物与 seq244"),
        (16, dispatch, "首次走门追加一次 dispatch.requested；重复返回 duplicate 且事件数不变"),
        (17, closure, "收口合法 CLI 在放行夹具上缺口 0，不追加业务事件"),
    ):
        set_step(t08, number, command, assertion)
    set_step(t08, 5, PLAN_TEST, PLAN_EXPECT)
    add_step(t08, TEST + "dispatch_hold", "首次请求被影响面门以 E_IMPACT_HOLD 拒绝且无事件追加")
    add_step(t08, TEST + "closure_hold", "closure check 只有结构化 E_IMPACT_HOLD 缺口且不追加事件")
    add_step(t08, target_tests, "保留既有 17 个目标测试模块的补充回归（不是 unittest discover）")
    add_step(t08, PREFIX + "unittest tests.test_claims_strict", "保留 claims 严判目标测试作为补充")
    add_step(t08, TEST + "plan_fixture", "保留 plan 夹具作为补充")
    add_step(t08, PREFIX + "codist.prd check prd/PRD-0001.md", "保留当前 PRD 工作稿健康检查，不替代固定 rev33 判据")

    architecture = drawing["architecture"]
    architecture["modules"] = [module for module in architecture["modules"] if module["id"] != "ledger"]
    prose = re.sub(r"^\| `ledger` \|.*\n", "", prose, flags=re.M)
    prose = prose.replace("其余 22 个模块 id 与层", f"图纸声明的 {len(architecture['modules'])} 个模块 id 与层")
    review_authorities = tasks["T06"]["declarations"]["authority_of"]
    review_authorities[review_authorities.index("prd#review_gate")] = "prd#_review_gate"
    entries = {entry["id"]: entry for entry in architecture["entrypoints"]}
    add_step(t08, entries["EP-01"]["invoke"], "直接走真实根 ARCH rebuild --dry-run；不改索引")
    entries["EP-07"].update(invoke=PLAN_TEST, e2e=run(PLAN_TEST))
    for key, evidence in (
        ("EP-09", claims), ("EP-11", TEST + "ledger_full"),
        ("EP-14", dispatch), ("EP-15", closure),
    ):
        entries[key].update(invoke=evidence, e2e=run(evidence))
    for key in ("EP-02", "EP-08", "EP-15"):
        entries[key].pop("resolution_by", None)
    entries["EP-11"]["resolution_by"] = ["T07"]
    edits = {
        "W-23": (PROBE + "impact-status", 2, "E_IMPACT_SHAPE",
                 "已生效的临时根删除影响面记录的 evidence；实际 impact status 输出 E_IMPACT_SHAPE，退出 2，账本不变。"),
        "W-27": (PROBE + "test tests.test_review_placeholder.PrdRegisterGateTest.test_prd_register_refuses_missing_review",
                 0, "E_PLACEHOLDER_MISSING",
                 "临时根的合法 PRD 候选经 prd register 进入 _review_gate；缺占位和评审时退出 2、拒绝，不新增 prd.registered。"),
        "W-28": (PROBE + "test tests.test_review_placeholder.PrdRegisterGateTest.test_prd_register_refuses_stale_review",
                 0, "E_REVIEW_RECORD_STALE",
                 "临时根的合法 PRD 候选经 _review_gate 转到 legacy require_record；评审所绑哈希陈旧时退出 2、拒绝，不新增 prd.registered。"),
        "W-09": (PREFIX + "codist.claims check --strict --claims dispatch/A1-DRW-0014-rev3/run/missing-claims.json",
                 2, "E_CLAIM_SHAPE", "合法参数指向缺失 claims 文件；CLI 实际返回 E_CLAIM_SHAPE。"),
        "W-19": (PROBE + "test tests.test_arch_layers_declared.DeclaredLayersTest.test_module_in_undeclared_layer_is_rejected",
                 0, "E_ARCH_LAYER_UNKNOWN", "同一条命令：用未声明层输入触发 arch_model.check 的 finding，测试分别核对 model 和 layers 检查。"),
        "W-21": (PROBE + "test tests.test_milestone_arch_gate.GateTest.test_unresolved_hold_blocks_confirmation",
                 0, "E_MS_ARCH_HOLD", "同一条命令：确认入口调用 arch_gate，消费 check_hold 的拒绝并投影为 E_MS_ARCH_HOLD。"),
        "W-22": (PROBE + "test tests.test_milestone_scale.ScaleMutationTest.test_removing_the_checker_removes_the_code",
                 0, "E_MS_SCALE_MISMATCH", "数量不匹配经 validate 调 check_scale；测试移除该调用后码消失。"),
        "W-25": (PROBE + "dispatch hold", 2, "E_IMPACT_HOLD", "同一条命令中的首次请求从 impact_gate 进入 check_hold；移除调用则派工事件被写。"),
        "W-26": (PROBE + "closure hold", 2, "E_IMPACT_HOLD", "同一条命令走真实 closure check；移除 check_hold 会丢唯一影响面缺口。"),
        "W-34": (PROBE + "closure hold", 2, "E_IMPACT_HOLD", "同一条命令验证 hold 投影为 subject=impact、level=L0 的唯一结构化缺口。"),
        "W-35": (PROBE + "stale-plan", 2, "E_PROGRESS_STALE", "有效 PRD、计划和账本可派生；只改派生文件，真实 plan --check 报逐字节差异。"),
        "W-36": (PREFIX + "codist.prd_revision scan --root tests/fixtures/prd-revision-impact/bad --json",
                 2, "E_PRD_HASH_MISMATCH", "scan_report 把坏 PRD 钉版返回为结构化 finding；不把这一分支冒充七类影响面派生。"),
        "W-38": (PROBE + "dispatch hold", 2, "E_IMPACT_HOLD", "同一条命令以合法 CLI 参数走真实派工入口且不追加事件。"),
        "W-39": (PROBE + "dispatch hold", 2, "E_IMPACT_HOLD", "同一条命令经 dispatch.once 走 impact_gate，否则新增业务事件。"),
        "W-40": (PROBE + "closure hold", 2, "E_IMPACT_HOLD", "同一条命令以合法 CLI 参数走真实 closure check，且无新增业务事件。"),
        "W-41": (PROBE + "closure hold", 2, "E_IMPACT_HOLD", "同一条命令证明 closure.check 调用 _impact_hold_findings，否则检查没有缺口。"),
    }
    removed = {"W-11", "W-24", "W-29", "W-30", "W-32", "W-37"}
    architecture["wiring"] = [edge for edge in architecture["wiring"] if edge["id"] not in removed]
    for edge in architecture["wiring"]:
        key = edge["id"]
        if key in edits:
            command, exit_code, code, case = edits[key]
            edge.update(negative={**run(command, exit_code), "error_code": code}, negative_case=case)
        elif edge["negative"]["cmd"].startswith(PREFIX + "unittest "):
            edge["negative"]["cmd"] = PROBE + "test " + edge["negative"]["cmd"].split()[-1]
        if key in {"W-15", "W-18"}:
            edge["e2e"] = run(PREFIX + "codist.arch rebuild --dry-run")
        if key == "W-27":
            edge["to"] = "prd#_review_gate"
        if key == "W-28":
            edge["from"] = "prd#_review_gate"
        if key in {"W-25", "W-38", "W-39"}:
            edge["e2e"] = run(dispatch)
        if key in {"W-26", "W-34", "W-40", "W-41"}:
            edge["e2e"] = run(closure)
        if key in {"W-07", "W-35"}:
            edge["e2e"] = run(PLAN_TEST)
        if key == "W-07":
            edge["negative_case"] = "BOM 作为入口输入无效，在进入派生前拒绝；只覆盖 plan#main。"
        if key == "W-09":
            edge["e2e"] = run(claims)
        if key == "W-20":
            edge["to"] = "arch_schema#finding"
            edge["negative_case"] = "非法 role 由 arch_layers 的声明检查调用 arch_schema.finding 给出 E_ARCH_LAYER_ROLE。"
        if key == "W-22":
            edge["to"] = "milestones#check_scale"
        if key == "W-31":
            edge["from"] = "entrypoint:EP-11"
            edge["to"] = "ledger_core#verify_chain"
            edge["negative_case"] = "ledger.main 经 ledger_store.verify / Ledger._verify_scanned 调用 verify_chain；断线后坏链不报。"
        if key == "W-34":
            edge["to"] = "closure#_hold_gap_rows"
        if key == "W-35":
            edge["to"] = "plan_model#derive"
        if key == "W-36":
            edge["to"] = "prd_revision#scan_report"

    total = sum(len(task["steps"]) for task in drawing["tasks"])
    prose += "\n## 7 判据与收据\n\n"
    prose += (f"- 44 → {total} 步；wiring 41 → {len(architecture['wiring'])}；入口仍为 15。"
              "W-11 并入 W-31（外部 CLI 只消费）；移除 W-24/W-29/W-30/W-32/W-37：原反例未走所声称的内部边。\n"
              "- 逐步、逐边证据见 `dispatch/A1-DRW-0014-rev3/run/`；严格 claims 仍为既有红灯。\n"
              "- 本轮不注册、不跑全量测试；独立评审及注册由督导另行处理。\n\n")
    prose = re.sub(r"## 6 .*?(?=## 7)", "## 6 干跑与注册前验证\n\n"
                   "- T03/C-04、T08/C-05 在临时根跑真实 `plan --check`，验证注册 rev2 时退出 0、"
                   "换未注册 rev3 草稿时退出 2，派生文本恰好只差 M4 和 DRW-0014 两行。\n"
                   "- 真实根注册前退出 2，差异恰好两行，见 `run/04-plan-diff.out` 与 `run/plan-baseline.json`；"
                   "注册后未验，由督导复跑并记 `post-register.md`。\n"
                   "- T08/C-11 的目标仍是退出 0；当前取实际输出，只有缺同版评审时才可按 pending 放行签字。"
                   "评审落盘后由督导复跑并记 `run/06-post-review-check.out`。\n"
                   "- 最终干跑落盘后由督导签字；届时生成 `dispatch/A1-DRW-0014-rev3/confirm.md`。\n"
                   "- rev2 历史、已有评审、账本及注册表均不改动。\n\n", prose, flags=re.S)
    drawing["confirmation"] = {"by": "supervisor", "at": "", "capability_ref": CAPABILITY,
                               "drawing_hash": drawing_hash(drawing)}
    draft = prose + "<!-- codist-drawing:begin -->" + fence
    check_unsigned(rebuild=True)
    write_plan_baseline()
    MD.write_text(FENCE.sub(lambda match: json.dumps(drawing, ensure_ascii=False, indent=2,
                                                     sort_keys=True), draft),
                  encoding="utf-8", newline="\n")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check_unsigned(*, rebuild: bool = False) -> None:
    if SIGN_STATE.exists():
        expected = json.loads(SIGN_STATE.read_bytes())["md_sha256"]
        if sha256(MD.read_bytes()) != expected:
            raise ValueError("signed Markdown SHA-256 differs from run/sign-state.json")
        raise ValueError("refusing to overwrite signed Markdown")
    document = FENCE.search(MD.read_text(encoding="utf-8")) if MD.exists() else None
    draft = json.loads(document.group()) if document else {}
    if RECEIPT.exists():
        raise ValueError("refusing to overwrite an already confirmed draft")
    if draft.get("revision") == 3 and draft.get("confirmation", {}).get("at"):
        archive = SUPERSEDED / "DRW-0014.rev3-signed.md"
        receipt = SUPERSEDED / "confirm-signed.md"
        state = SUPERSEDED / "sign-state.json"
        if rebuild and archive.is_file() and receipt.is_file() and state.is_file():
            old_hash = json.loads(state.read_bytes())["md_sha256"]
            raw = MD.read_bytes()
            if (raw == archive.read_bytes() and sha256(raw) == old_hash
                    and f"md_sha256: {old_hash}" in receipt.read_text(encoding="utf-8").splitlines()):
                return
        raise ValueError("refusing to overwrite an already confirmed draft")


def check_dryrun(draft: dict, evidence: dict, pending: set[str]) -> None:
    expected = step_runs(draft)
    if evidence.keys() != expected.keys():
        raise ValueError("dry run step IDs do not match the draft")
    for key, step in expected.items():
        row = evidence[key]
        output = (RUN / "dryrun" / f"{key}.out").read_bytes()
        if (row["cmd"] != step["cmd"] or row["expect_exit"] != step["expect_exit"]
                or row["output_sha256"] != sha256(output)
                or not output.endswith(f"\n[exit {row['exit']}]\n".encode("ascii"))):
            raise ValueError(f"dry run command, exit or output digest mismatch: {key}")
        if key in pending:
            if not review_is_pending(row) or review_codes(output.decode("utf-8")) != row["review_codes"]:
                raise ValueError(f"cannot sign: {key} is not pending solely for missing review")
            continue
        if row.get("ok") is not True or row["exit"] != step["expect_exit"] or "pending" in row:
            raise ValueError(f"cannot sign with unresolved evidence: {key}")


def check_negatives(draft: dict, negatives: dict) -> None:
    expected = {edge["id"]: edge["negative"] for edge in draft["architecture"]["wiring"]}
    if negatives.keys() != expected.keys():
        raise ValueError("negative run wiring IDs do not match the draft")
    for key, edge in expected.items():
        row = negatives[key]
        if (row.get("ok") is not True or row["cmd"] != edge["cmd"]
                or row["exit"] != edge["expect_exit"] or row["expect_exit"] != edge["expect_exit"]
                or row["declared_code"] != edge["error_code"] or row["observed_code"] != edge["error_code"]):
            raise ValueError(f"cannot sign with invalid negative evidence: {key}")


def check_authority() -> None:
    event = next((row for row in Ledger(ROOT).verified_events() if row["seq"] == 277), {})
    if (event.get("type") != "operator.override" or event["payload"]["capability_ref"] != CAPABILITY
            or event["payload"]["scope"] != {"drawing_id": "DRW-0014", "revision": 3}):
        raise ValueError("seq277 does not authorize this revision")


def confirm(timestamp: str, pending: set[str]) -> None:
    if (not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}"
                         r"(?::[0-9]{2}(?:\.[0-9]+)?)?(?:Z|[+-][0-9]{2}:[0-9]{2})", timestamp)
            or datetime.fromisoformat(timestamp).utcoffset() is None):
        raise ValueError("--confirm-at must be an ISO 8601 timestamp with timezone")
    original = MD.read_bytes()
    draft = block()
    canonical_hash = drawing_hash(draft)
    if draft["confirmation"] != {"by": "supervisor", "at": "", "capability_ref": CAPABILITY,
                                 "drawing_hash": canonical_hash}:
        raise ValueError("draft confirmation does not match the recomputed drawing hash or authority")
    dryrun = (RUN / "dryrun/summary.json").read_bytes()
    negatives = (RUN / "negatives/summary.json").read_bytes()
    check_dryrun(draft, json.loads(dryrun), pending)
    check_negatives(draft, json.loads(negatives))
    check_authority()
    placeholder = b'"at": ""'
    if original.count(placeholder) != 1:
        raise ValueError("expected exactly one empty confirmation timestamp")
    signed = original.replace(placeholder, f'"at": "{timestamp}"'.encode("ascii"), 1)
    signed_block = json.loads(FENCE.search(signed.decode("utf-8")).group())
    if signed_block["confirmation"]["at"] != timestamp or drawing_hash(signed_block) != canonical_hash:
        raise ValueError("confirmation changed material other than the signature timestamp")
    if MD.read_bytes() != original or SIGN_STATE.exists() or RECEIPT.exists():
        raise ValueError("draft or signing state changed during signing")
    signed_hash = sha256(signed)
    pending_note = "T08-C-11（评审落盘后由督导复跑，见 run/06-post-review-check.out）" if pending else "无"
    MD.write_bytes(signed)
    with SIGN_STATE.open("x", encoding="utf-8", newline="\n") as state:
        state.write(json.dumps({"md_sha256": signed_hash}, indent=2) + "\n")
    with RECEIPT.open("x", encoding="utf-8", newline="\n") as receipt:
        receipt.write(f"# rev3 签字收据\n"
                      f"md: drawings/DRW-0014.md\n"
                      f"md_sha256: {signed_hash}\n"
                      f"bytes_len: {len(signed)}\n"
                      f"drawing_hash: {canonical_hash}\n"
                      f"confirmation_at: {timestamp}\n"
                      f"dryrun_summary_sha256: {sha256(dryrun)}\n"
                      f"negatives_summary_sha256: {sha256(negatives)}\n"
                      f"pending: {pending_note}\n"
                      f"signed_by: supervisor\n"
                      f"note: 最终干跑（除 pending 项）已落盘后才签字；本收据绑定其摘要哈希，不用 mtime 证明顺序。\n")
    print(f"md_sha256: {signed_hash}\nbytes_len: {len(signed)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm-at")
    parser.add_argument("--pending")
    args = parser.parse_args()
    try:
        check_unsigned(rebuild=args.confirm_at is None)
        pending = selected_steps(args.pending, frozenset({REVIEW_STEP}), "--pending")
        if args.confirm_at is not None:
            confirm(args.confirm_at, pending)
        elif pending:
            parser.error("--pending requires --confirm-at")
        else:
            build()
    except (ValueError, KeyError, OSError) as exc:
        parser.error(str(exc))
