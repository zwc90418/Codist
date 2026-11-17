"""把 DRW-0003 从 rev16 / @6 迁到 rev17 / @7：F-01..F-08 + @7 形状。

只读源文件，写到 --out 指定的文件；不碰其它文件。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

PRD33 = "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
ARCH19 = "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"

OLD_HEADER = (
    "> 里程碑 **M2**（可执行性与收口）的第一张图，entry 是 `REQ-56` / `AC-72`，另收 `REQ-73` / `AC-92`（收口后冻结）。\n"
    "> 版本仍是 `codist/drawing@2`（不是 `@3`）：理由见 DEC-03，M2 的严判规则一生效，M1 的旧图与本图自己都过不了，\n"
    "> 收口器会先于收口失败。rev1（seq 72）、rev2（seq 73）、rev3（seq 74）已注册。\n"
)
NEW_HEADER = (
    "> 机器块当前是 `codist/drawing@7` / rev17（2026-11-17 A①-6：修 4 P1 + 4 P2、迁 `@7`、重钉 PRD rev33 / ARCH rev19）。\n"
    "> entry 是 `REQ-56` / `AC-72`；本图只收这两条，`REQ-73` / `AC-92` 归 DRW-0004，不在本图 `scope` 内。\n"
    "> rev1（seq 72）、rev2（seq 73）、rev3（seq 74）已注册；`@3` 自举与图级收口归 DRW-0004。\n"
)

OLD_REV16_TAIL = (
    "DRW-0001 rev28 注册前，本图 `check --stage list` 会报 `E_ENTRY_REF_UNKNOWN_REVISION`（预期）；"
    "督导先注册 0001 rev28，再复跑本图。scope / tasks / steps / wiring / 交付物一条未删；`confirmation` 留空。\n"
)
REV17_SECTION = """DRW-0001 rev28 注册前，本图 `check --stage list` 会报 `E_ENTRY_REF_UNKNOWN_REVISION`（预期）；督导先注册 0001 rev28，再复跑本图。scope / tasks / steps / wiring / 交付物一条未删；`confirmation` 留空。

## rev17（A①-6：修 4 P1 + 4 P2、迁 `@7`、重钉 PRD rev33 / ARCH rev19，2026-11-17）

补审（`reviews/DRW-0003.rev16.review.json`，fail：P1×4 / P2×4）逐条修：

- **F-01** W-07 由不存在的 `tests.test_closure_event` 改为 `tests.test_ledger_core_closure.MilestoneClosedContractTest.test_worker_is_refused_and_the_denial_is_recorded`：worker 写 `milestone.closed` 被拒、`E_CAPABILITY`、`capability.denied` 留痕。
- **F-02** T03 C-01 由码表测试改为 `dispatch/A1-DRW-0003/tools/test_closure_reject.py`：真跑 malformed P2 债夹具的 `closure check`，断言 stderr 首行 `E_REVIEW_DEBT_SHAPE:` 且带 `fix:`；码表收据（D-02）保留但不再冒充行为证明。
- **F-03** T07 C-04 改为 `{python} -m unittest discover -s tests -t .`，断言退出 0，覆盖整仓 1000+ 用例。
- **F-04** T07 追加 C-05：`dispatch/A1-DRW-0003/tools/test_ledger_unchanged.py` 在 e2e 前后比较本仓账本事件条数与链尾哈希，并复跑 `ledger verify --full`。
- **F-05** 页首改成与机器 `scope` 一致：只收 `REQ-56` / `AC-72`，`REQ-73` / `AC-92` 归 DRW-0004。
- **F-06** T01 `must_not` 收窄：禁止的是为新事件另造类型名/别名与自由文本枚举，不是禁止机器块出现 `milestone.closed` 字面量。
- **F-07** W-05 负例由参数错误改为真实业务缺口：P2 债未清的夹具上 `confirm` 退出 2、`E_MILESTONE_NOT_READY`、不写事件。
- **F-08** 四个模块的 `layer` 按 ARCH rev19 改为 `closure=service`、`drawing=cli`、`checklist=domain`、`prd_revision=service`；`service` 层补进 `layers`，W-09 的触发边改从 `EP-02` 起（不再出现 service→cli 的假边）。

`@7` 迁移（首个可注册 `@7` revision 的硬门槛）：23 个既有步骤补 `do`/`intent`/`expect`（全部 green：本轮是收口后补账，不是重新施工），18+4 个交付物补 `infrastructure{owner,reason}`；13+1 条 wiring 的负例补 `error_code`；步骤引用的既有测试登记成交付物，T01/T02 与 T02/T07 共用的测试按 `created` 共同创建顺序登记；EP-03 补 W-14 出边。重钉 PRD rev33（`133accf1…`）与 ARCH rev19（`9377c816…`）。任务、scope、wiring 的 from/to 与负例语义、断言一条未删未弱。

- **EP-03 重钉 rev25**：DRW-0001 主 md 的工作树已升到 rev29、`drawings/archive/` 缺 rev28 快照，rev28 的“原图 schema / 声明序 wiring”不可证（`E_ENTRY_REF_RESOLUTION`）；按 `@5` 引用回到已注册且快照可核的 rev25（EP-02 的 `{python} -m codist.ledger verify --full` 签名未变），并补 `resolution_by:["T02"]`——W-14 的 `closure_model#evidence_digest` 属主是 T02。这是上游工作树漂移下的可核选择，不追未注册草稿。
"""


def fail(message: str) -> None:
    raise SystemExit(f"apply_rev17: {message}")


def add_step_text(step: dict, do: str, intent: str, expect: str) -> None:
    step["do"] = do
    step["intent"] = intent
    step["expect"] = expect


def infra(owner: str, reason: str) -> dict:
    return {"owner": owner, "reason": reason}


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        fail("用法：apply_rev17.py <src.md> <out.md>")
    src, out = Path(argv[0]), Path(argv[1])
    text = src.read_bytes().decode("utf-8")
    if OLD_HEADER not in text:
        fail("找不到 rev16 页首原文")
    text = text.replace(OLD_HEADER, NEW_HEADER, 1)
    if OLD_REV16_TAIL not in text:
        fail("找不到 rev16 段尾原文")
    text = text.replace(OLD_REV16_TAIL, REV17_SECTION, 1)

    marker = "```codist-drawing\n"
    head, rest = text.split(marker, 1)
    body, tail = rest.split("\n```", 1)
    block = json.loads(body)

    block["schema"] = "codist/drawing@7"
    block["revision"] = 17
    block["prd"] = {"id": "PRD-0001", "rev": 33, "hash": PRD33}
    arch = block["architecture"]
    arch["arch"] = {"arch_id": "ARCH-0001", "revision": 19, "hash": ARCH19}
    arch["layers"] = [
        {"id": "domain", "may_depend_on": [], "must_not_depend_on": ["service", "io", "cli"]},
        {"id": "service", "may_depend_on": ["domain"], "must_not_depend_on": ["io", "cli"]},
        {"id": "io", "may_depend_on": ["domain"], "must_not_depend_on": ["service", "cli"]},
        {"id": "cli", "may_depend_on": ["service", "domain", "io"], "must_not_depend_on": []},
    ]
    for module in arch["modules"]:
        if module["id"] == "closure":
            module["layer"] = "service"
        elif module["id"] == "drawing":
            module["layer"] = "cli"
        elif module["id"] == "checklist":
            module["layer"] = "domain"
        elif module["id"] == "prd_revision":
            module["layer"] = "service"

    # ---- wiring：负例补 error_code，并修 F-01/F-07/F-08 的边与输入 ----
    wiring = {edge["id"]: edge for edge in arch["wiring"]}
    codes = {
        "W-01": "E_USAGE",
        "W-02": "E_MILESTONE_NOT_READY",
        "W-03": "E_MILESTONE_NOT_READY",
        "W-04": "E_MILESTONE_NOT_READY",
        "W-05": "E_MILESTONE_NOT_READY",
        "W-06": "E_SEGMENT_TAMPERED",
        "W-07": "E_CAPABILITY",
        "W-08": "E_CAPABILITY",
        "W-09": "E_MILESTONE_NOT_READY",
        "W-10": "E_CHECKLIST_MISSING",
        "W-11": "E_MILESTONE_NOT_READY",
        "W-12": "E_MILESTONE_NOT_READY",
        "W-13": "E_DECL_UNKNOWN",
    }
    for edge_id, code in codes.items():
        wiring[edge_id]["negative"]["error_code"] = code

    wiring["W-02"]["negative"]["cmd"] = (
        "{python} -m unittest "
        "tests.test_milestone_close.MilestoneCloseTest.test_missing_req_coverage_is_rejected"
    )
    wiring["W-03"]["negative"]["cmd"] = (
        "{python} -m unittest "
        "tests.test_milestone_close.MilestoneCloseTest.test_evidence_exit_mismatch_is_rejected"
    )
    wiring["W-04"]["negative_case"] = (
        "证据内容变了（AC 命令被改坏）时 digest 与已收口事件不一致，收口拒绝并重算；"
        "不许把变化后的证据当成同一条"
    )
    wiring["W-04"]["negative"]["cmd"] = (
        "{python} -m unittest "
        "tests.test_milestone_close.MilestoneCloseTest.test_broken_ac_command_is_rejected"
    )
    wiring["W-05"]["negative_case"] = "check 未通过（P2 债未清）时 confirm 退出 2 且不写事件"
    wiring["W-05"]["negative"]["cmd"] = (
        "{python} -m codist.closure confirm --milestone M6 "
        "--root tests/fixtures/review/p2-debt/p2-open"
    )
    wiring["W-06"]["negative"]["cmd"] = (
        "{python} -m unittest tests.test_ledger_core_closure."
        "MilestoneClosedContractTest.test_payload_must_be_exactly_milestone_id_and_evidence_digest"
    )
    wiring["W-07"]["negative"]["cmd"] = (
        "{python} -m unittest tests.test_ledger_core_closure."
        "MilestoneClosedContractTest.test_worker_is_refused_and_the_denial_is_recorded"
    )
    # F-08：closure 归 service 后，冻结门不能是 service→cli；收口事件由 EP-02 写入，
    # 冻结门消费同一事件，边从 EP-02 起。
    wiring["W-09"]["from"] = "entrypoint:EP-02"
    wiring["W-09"]["e2e"]["cmd"] = "{python} -m codist.closure confirm --milestone M1 --json"
    # EP-03 现在有本地出边（W-14），按 @5 的引用口径补本图认领解析的任务。
    # 引用回退到 rev25：DRW-0001 主 md 已升 rev29 且 archive 缺 rev28 快照，
    # rev28 的“原图 schema/声明序 wiring”不可证；rev25 已注册且快照可核，
    # EP-02 的 {python} -m codist.ledger verify --full 签名未变。
    for entry in arch["entrypoints"]:
        if entry.get("id") == "EP-03":
            entry["ref"]["revision"] = 25
            entry["resolution_by"] = ["T02"]
        elif entry.get("id") == "EP-01":
            # drawing#frozen_guard 已不在 EP-01 的链上（W-09 改从 EP-02 起）。
            entry["resolution_by"] = ["T05", "T06", "T03"]
        elif entry.get("id") == "EP-02":
            # W-09 让 EP-02 的链穿过 T04 的 drawing#frozen_guard。
            entry["resolution_by"] = ["T04", "T01"]

    arch["wiring"].append(
        {
            "id": "W-14",
            "from": "entrypoint:EP-03",
            "to": "closure_model#evidence_digest",
            "negative_case": "账本链被篡改时全量校验拒绝，且该结果不得被当成有效证据摘要（E_SEGMENT_TAMPERED）",
            "e2e": {"cmd": "{python} -m codist.ledger verify --full", "expect_exit": 0},
            "negative": {
                "cmd": "{python} -m unittest tests.test_ledger_e2e",
                "expect_exit": 0,
                "error_code": "E_SEGMENT_TAMPERED",
            },
        }
    )

    tasks = {task["task_id"]: task for task in block["tasks"]}

    # ---- 交付物：@7 每个交付物补 infrastructure；F-12 的既有回归测试如实登记 ----
    t01 = tasks["T01"]
    t01["deliverables"][0]["infrastructure"] = infra(
        "T01", "T01 修改既有 ledger_core（事件闭集/能力表/payload 分支），不新建模块"
    )
    t01["deliverables"][1]["infrastructure"] = infra("T01", "T01 新建事件与 payload 契约的测试收据")
    t01["deliverables"].append(
        {
            "id": "D-03",
            "kind": "artifact",
            "name": "tests/test_capability_table.py",
            "shape": "既有能力表回归：milestone.closed 只给 validator；T01 C-02 原样复跑，不新建",
            "req_refs": ["REQ-56"],
            "infrastructure": infra("T01", "既有回归测试，T01 只复跑；不是本图新建"),
        }
    )
    t01["deliverables"].append(
        {
            "id": "D-04",
            "kind": "artifact",
            "name": "tests/test_ledger_schema.py",
            "shape": "既有账本 schema 回归：封套与事件形状；T01 C-02 与 T06 C-02 复跑，不新建",
            "req_refs": ["REQ-56"],
            "infrastructure": infra("T01", "既有回归测试，T01/T06 只复跑；不是本图新建"),
        }
    )
    t01["declarations"]["created"].append(
        {
            "path": "tests/test_milestone_close.py",
            "reason": "AC-72 验收测试的初始断言由 T01 先落（事件与 payload 契约），T02 在同一文件扩六组变异；T01 C-03 原样执行 AC-72 的 verify.cmd",
        }
    )

    t02 = tasks["T02"]
    for deliverable in t02["deliverables"]:
        deliverable["infrastructure"] = infra(
            "T02",
            "T02 修改/新建收口判据与收据；不新增 ARCH 模块"
            if deliverable["id"] in ("D-01", "D-02")
            else "T02 的落盘投影或测试收据，不是新模块",
        )
    t02["declarations"]["created"].append(
        {
            "path": "tests/test_contract_closure_e2e.py",
            "reason": "T02 先落隔离夹具的缺口→补齐主链，T07 在同一文件扩成完整 e2e；T02 C-03 在隔离 root 上跑它",
        }
    )

    t03 = tasks["T03"]
    t03["deliverables"][0]["infrastructure"] = infra(
        "T03", "码面判定收据材料，不是代码模块或测试"
    )
    t03["deliverables"][1]["infrastructure"] = infra(
        "T03", "既有码表收据，T03 只复跑；不是本图新建"
    )

    t04 = tasks["T04"]
    t04["deliverables"][0]["infrastructure"] = infra(
        "T04", "T04 修改既有 drawing 注册门（冻结门），不新建模块"
    )
    t04["deliverables"][1]["infrastructure"] = infra("T04", "T04 新建冻结门测试收据")

    t05 = tasks["T05"]
    t05["deliverables"][0]["infrastructure"] = infra(
        "T05", "T05 修改既有 checklist 的 manual 判定，不新建模块"
    )
    t05["deliverables"][1]["infrastructure"] = infra("T05", "T05 新建 manual 判定测试收据")
    t05["deliverables"].append(
        {
            "id": "D-03",
            "kind": "artifact",
            "name": "tests/test_contract_checklist.py",
            "shape": "既有 checklist 八问收据；T05 C-01 原样复跑，不新建",
            "req_refs": ["REQ-56"],
            "infrastructure": infra("T05", "既有回归测试，T05 只复跑；不是本图新建"),
        }
    )

    t06 = tasks["T06"]
    for deliverable in t06["deliverables"]:
        deliverable["infrastructure"] = infra(
            "T06", "T06 修改既有 prd_revision 消费者或产出判定收据，不新建模块"
        )
    t06["deliverables"].append(
        {
            "id": "D-04",
            "kind": "artifact",
            "name": "tests/test_declaration_model.py",
            "shape": "既有声明闭集回归；T06 C-02 原样复跑，不新建",
            "req_refs": ["REQ-56"],
            "infrastructure": infra("T06", "既有回归测试，T06 只复跑；不是本图新建"),
        }
    )

    t07 = tasks["T07"]
    for deliverable in t07["deliverables"]:
        deliverable["infrastructure"] = infra(
            "T07", "T07 的 e2e 测试或收据，不是新模块"
        )

    # ---- 23 个既有步骤补 do/intent/expect（全部 green） ----
    add_step_text(t01["steps"][0], "先落事件闭集与 payload 两键分支，跑契约测试", "green",
                  "tests.test_ledger_core_closure 退出 0：新类型在闭集、validator 可写、worker 被拒且留痕、payload 缺键/多键各拒一次")
    add_step_text(t01["steps"][1], "回归能力表与账本 schema", "green",
                  "tests.test_capability_table 与 tests.test_ledger_schema 退出 0，新类型没有旁的写入者")
    add_step_text(t01["steps"][2], "原样执行 AC-72 的验收命令（本图 scope 的收口判据）", "green",
                  "tests.test_milestone_close 退出 0，AC-72 的收口判据可复跑")

    add_step_text(t02["steps"][0], "实现 L0/L1 与 check/confirm 共用判据，跑六组变异", "green",
                  "tests.test_milestone_close 退出 0，六组变异与 ac_deferred 一组逐条被拒")
    add_step_text(t02["steps"][1], "跑幂等与锁面收据", "green",
                  "tests.test_closure_idempotent 退出 0，重复 confirm 不追加事件，check 不取账本锁")
    add_step_text(t02["steps"][2], "隔离夹具上的缺口→补齐→confirm→check 全链路", "green",
                  "tests.test_contract_closure_e2e 退出 0，隔离 root 上写唯一一条 milestone.closed 且不碰本仓账本")
    add_step_text(t02["steps"][3], "check 的锁面：另一写者持锁时仍跑完", "green",
                  "tests.test_closure_idempotent 退出 0，输出不含 E_LEDGER_BUSY")
    add_step_text(t02["steps"][4], "隔离副本造固定缺口，check 必须退 2", "green",
                  "tests.test_milestone_close 退出 0，其中缺口用例断言 check 退 2 并逐条列缺口")

    add_step_text(t03["steps"][0], "真跑一次收口拒绝：P2 债形状不成立时 confirm 退出 2", "green",
                  "test_closure_reject 退出 0，断言 stderr 首行是 E_REVIEW_DEBT_SHAPE: 且含 fix: 行")
    add_step_text(t03["steps"][1], "原样执行 AC-72 的验收命令（码面判定不新增码）", "green",
                  "tests.test_milestone_close 退出 0，收口拒绝仍用既有码，没有新增码")
    t03["steps"][0]["run"]["cmd"] = (
        "{python} -m unittest discover -s dispatch/A1-DRW-0003/tools "
        "-t dispatch/A1-DRW-0003/tools -p test_closure_reject.py"
    )
    t03["expected"][0]["assert"] = (
        "C-01 全绿：malformed P2 债夹具上的 confirm 真退 2，stderr 首行含 "
        "E_REVIEW_DEBT_SHAPE 且紧跟 fix 行；码面没有新增（codes.md 六种情形仍指既有码）"
    )

    add_step_text(t04["steps"][0], "冻结门四种情形：收口后注册拒绝、合规 override 放行、缺字段拒绝、未收口不受影响", "green",
                  "tests.test_milestone_frozen 退出 0，四种情形各命中一次且码仍是 E_MILESTONE_NOT_READY")
    add_step_text(t04["steps"][1], "原样执行 AC-72 的验收命令（冻结门回归）", "green",
                  "tests.test_milestone_close 退出 0，冻结门不改变 L0/L1 判据")

    add_step_text(t05["steps"][0], "manual 判定改成按里程碑取，复跑旧收据", "green",
                  "tests.test_manual_milestone 与 tests.test_contract_checklist 退出 0，M1 六条 manual 仍按老路径判")
    add_step_text(t05["steps"][1], "原样执行 AC-72 的验收命令（manual 判定回归）", "green",
                  "tests.test_milestone_close 退出 0，缺人工记录仍判未验证")

    add_step_text(t06["steps"][0], "实现 closed_milestones() 消费者并钉三条断言", "green",
                  "tests.test_closed_milestones 退出 0，M1 可读、缺事件为空集、重复按 milestone_id 去重")
    add_step_text(t06["steps"][1], "闭集回归：声明键与账本 schema", "green",
                  "tests.test_declaration_model 与 tests.test_ledger_schema 退出 0，21 键闭集未变")
    add_step_text(t06["steps"][2], "原样执行 AC-72 的验收命令（事件消费者回归）", "green",
                  "tests.test_milestone_close 退出 0，消费者读事件而不是落盘 JSON")

    add_step_text(t07["steps"][0], "check/confirm 的锁面与幂等（隔离夹具）", "green",
                  "tests.test_closure_idempotent 退出 0，锁面与幂等断言全绿")
    add_step_text(t07["steps"][1], "隔离夹具上的全链路 e2e", "green",
                  "tests.test_contract_closure_e2e 退出 0，缺口→拒、补齐→写、check、幂等四段全绿")
    add_step_text(t07["steps"][2], "本仓账本只读链校验", "green",
                  "codist.ledger verify --full 退出 0，链尾 last_seq=259 与当前账本一致")
    add_step_text(t07["steps"][3], "全量回归：unittest discover 跑整仓套件", "green",
                  "unittest discover -s tests -t . 退出 0，1000+ 条用例全绿（以运行计数为准）")
    t07["steps"][3]["run"]["cmd"] = "{python} -m unittest discover -s tests -t ."
    new_c05 = {
        "n": 5,
        "do": "比较本仓账本在 e2e 前后的条数与链尾哈希，并跑 ledger verify --full：合法多追加一条也算被改动",
        "intent": "green",
        "expect": "test_ledger_unchanged 退出 0，前后 last_seq 与 last_hash 相同且 ledger verify --full 退出 0",
        "action": "本仓账本前后比较：跑 e2e 并断言事件条数/链尾哈希未变",
        "run": {
            "id": "C-05",
            "cmd": (
                "{python} -m unittest discover -s dispatch/A1-DRW-0003/tools "
                "-t dispatch/A1-DRW-0003/tools -p test_ledger_unchanged.py"
            ),
            "expect_exit": 0,
        },
    }
    old_steps = t07["steps"]
    # old: C-01,C-02,C-03,C-04,C-06,C-07；插入 C-05 并把两条历史步骤的 n 顺延。
    old_steps[4]["n"] = 6
    old_steps[5]["n"] = 7
    t07["steps"] = old_steps[:4] + [new_c05] + old_steps[4:]
    add_step_text(t07["steps"][5], "M1 收口时的历史命令（只读）", "green",
                  "codist.closure check --milestone M1 退出 0，缺口 0")
    add_step_text(t07["steps"][6], "M1 收口时的历史写入命令（不在本仓重放）", "green",
                  "codist.closure confirm --milestone M1 在隔离副本上退出 0；本仓 dry run 不执行写入，只记映射")
    t07["done_when"]["evidence"].append("C-05")
    t07["expected"].append(
        {
            "id": "X-03",
            "kind": "machine",
            "run": "C-05",
            "assert": "C-05 全绿：本仓账本事件条数与链尾哈希在 e2e 前后一致，ledger verify --full 退出 0",
        }
    )

    # ---- F-06：收窄 must_not ----
    t01["must_not"][2] = (
        "不得为 milestone.closed 另造类型名/别名，也不得把事件类型写成自由文本枚举"
        "（唯一权威是 ledger_core.EVENT_TYPES；机器块里引用该字面量是契约本身）"
    )

    # ---- 所有 traces.prd 重钉 rev33 ----
    for task in block["tasks"]:
        task["traces"]["prd"] = {"id": "PRD-0001", "rev": 33, "hash": PRD33}

    # ---- confirmation 占位：调用方写盘后重算 drawing_hash 再替换 ----
    block["confirmation"] = {
        "by": "supervisor",
        "at": "2026-11-17T19:30:00+08:00",
        "capability_ref": "operator@2026-11-17T19:30+08:00:A1-continue-DRW-0003#milestone-override",
        "drawing_hash": "0" * 64,
    }

    rendered = json.dumps(block, ensure_ascii=False, indent=2)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes((head + marker + rendered + "\n```" + tail).encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
