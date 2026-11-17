"""Build the rev26 machine block for DRW-0002 (findings + @7 migration)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MD = ROOT / "drawings" / "DRW-0002.md"

PRD_REV = 33
PRD_HASH = "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
ARCH_REV = 19
ARCH_HASH = "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"
CONF_AT = "2026-11-17T23:59:00+08:00"
CONF_CAP = "operator@2026-11-17T19:25+08:00:A1-continue-DRW-0002#milestone-override"

# ---------------------------------------------------------------- step metadata
# (task, run.id) -> (do, intent, expect)
STEP_META: dict[tuple[str, str], tuple[str, str, str]] = {
    ("T01", "C-01"): (
        "重生成进度表：先在临时根覆盖生成与过期判定，不写真仓库",
        "green",
        "tests.test_plan 全绿，退出 0：docs/PROGRESS.md 的生成、缺失与过期判定都被覆盖（AC-32/AC-77 的前置）",
    ),
    ("T01", "C-02"): (
        "进度表与账本一致",
        "green",
        "`{python} -m codist.plan --check` 退出 0 并打印与派生结果一致（AC-32）",
    ),
    ("T01", "C-03"): (
        "实现声明闭集、版本门控与三件套判定，跑 AC-77 的收据",
        "green",
        "tests.test_declaration_model 全绿：未登记键报 E_DECL_UNKNOWN、缺三件套报 E_DECL_NOT_REGISTERED、@2 下 forced 被拒（AC-77）",
    ),
    ("T01", "C-04"): (
        "在隔离副本里把本图块改成 @2 跑 full（不动已登记字节）",
        "green",
        "tests.test_declaration_at2 全绿：副本里 @2 full 通过；源文件与冻结产物 sha256 前后不变（AC-77/AC-32）",
    ),
    ("T01", "C-05"): (
        "对本次签署稿（rev26）做重复 full 校验（在临时副本里跑，不写真仓库）",
        "green",
        "drawing check drawings/DRW-0002.md 退出 0：注册口按本稿签名与六项检查放行（AC-31/AC-32）",
    ),
    ("T01", "C-06"): (
        "旧图在 @6 下 full check 仍通过（版本门控不是全局强制）",
        "green",
        "drawing check drawings/DRW-0001.md 退出 0：旧图按它自己的版本规则校验（AC-31）",
    ),
    ("T01", "C-07"): (
        "终态码进表（含 E_REGISTRY_MISMATCH）、文档移出 reqdiscuss 且各自带 fix",
        "green",
        "tests.test_drawing_codes_have_fix 全绿：每个终态码都有 fix 与归属（AC-35）",
    ),
    ("T01", "C-08"): (
        "补合同面收据：产物、确认、kind 闭集（字段认领在 T04）",
        "green",
        "tests.test_drawing_contract 全绿：产物、确认与 kind 闭集（AC-31/AC-33/AC-36/AC-61）",
    ),
    ("T01", "C-09"): (
        "全量回归（PROGRESS 已写新）",
        "green",
        "`{python} -m unittest discover -s tests -t .` 退出 0，0 failures / 0 errors",
    ),
    ("T01", "C-10"): (
        "注册事实来自账本：仅 registry 拒、仅事件放行、冲突、同 rev 改内容、带旗标缺一项各自报码（五条断言）",
        "green",
        "tests.test_check_registry 全绿：五条断言各自命中（AC-77）",
    ),
    ("T01", "C-11"): (
        "注册幂等：前后事件数相等",
        "green",
        "tests.test_registration_idempotent 全绿：同 rev 重复校验前后事件数相等（AC-78 幂等面）",
    ),
    ("T01", "C-12"): (
        "执行 AC-32 的验收命令：只读列一遍 DRW-0001（入口 EP-01 的 --stage list 形态，不写产物）",
        "green",
        "drawing check --stage list drawings/DRW-0001.md 退出 0，只读列出且不写产物（AC-32）",
    ),
    ("T02", "C-01"): (
        "实现六条派生规则与 OWNERS 表读写，跑 AC-78 的收据",
        "green",
        "tests.test_ownership 全绿：六条派生、最长前缀、writes 越权与 OWNERS 冲突各自被拒（AC-78）",
    ),
    ("T02", "C-02"): (
        "把声明判定搬进 ownership，跑五类声明的正反例",
        "green",
        "tests.test_scope_drift_owners 全绿：created 基线、modified 纯删除与越区、forced 在 @2 下失效（AC-78）",
    ),
    ("T02", "C-03"): (
        "旧图的 import_only 迁移在新判定下仍放行",
        "green",
        "`{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01` 退出 0（AC-78）",
    ),
    ("T02", "C-04"): (
        "跑 undeclared.diff 负例并断言退出 2 与首行拒绝码",
        "green",
        "外层退出 0：内层 `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/undeclared.diff --drawing drawings/DRW-0001.md --task T01` 退出 2 且 stdout 首行是 `E_SCOPE_DRIFT`（AC-78 负例）",
    ),
    ("T02", "C-05"): (
        "跑非法 writes 坏图负例并断言退出 2 与首行拒绝码",
        "green",
        "外层退出 0：内层 `{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/owned.diff --drawing tests/fixtures/owners/illegal-writes.md --task T02 --baseline tests/fixtures/owners/head.txt` 退出 2 且 stdout 首行是 `E_SCOPE_DECL_INVALID`",
    ),
    ("T02", "C-06"): (
        "regression：既有越界判定用例仍绿，scope_drift 已拆到 400 行内",
        "green",
        "tests.test_scope_drift 全绿：既有越界判定一条不少，scope_drift.py ≤400 行（AC-78）",
    ),
    ("T02", "C-07"): (
        "本图注册时物化 OWNERS.json（在临时副本里跑，不写真仓库）",
        "green",
        "drawing check drawings/DRW-0002.md 退出 0 且 OWNERS.json 落盘（AC-78/DEC-20）",
    ),
    ("T02", "C-08"): (
        "两图自检：移交表优先 + 模块声明；模拟 rev24 后整条入口链仍归本图",
        "green",
        "tests.test_owner_handover 全绿：两图注册序成立，6 个同名模块写权解析到 0002（AC-78/DEC-13）",
    ),
    ("T03", "C-01"): (
        "实现记录校验与引用规则，跑 AC-79 的收据",
        "green",
        "tests.test_decision_record 全绿：五段缺一拒、无记录拒、改写 decision 与重开同 gap 各拒（AC-79）",
    ),
    ("T03", "C-02"): (
        "本图 28 条记录过注册口（在临时副本里跑）",
        "green",
        "drawing check drawings/DRW-0002.md 退出 0：28 条记录逐条过 check（AC-79）",
    ),
    ("T03", "C-03"): (
        "确认前自检不因缺记录而变贵",
        "green",
        "drawing check --stage list drawings/DRW-0002.md 退出 0，list 阶段不要求决策记录（AC-79）",
    ),
    ("T03", "C-04"): (
        "两张合同的收据一起绿",
        "green",
        "tests.test_declaration_model 与 tests.test_decision_record 全绿（AC-77/AC-79）",
    ),
    ("T04", "C-01"): (
        "实现八问、字段认领、谓词闭集与 manual 记录形状，跑 AC-80 的收据",
        "green",
        "tests.test_contract_checklist 全绿：八问缺项/悬空、字段无 REQ、intent=yellow、prerequisite=task_blocked 各拒（AC-58/AC-80）",
    ),
    ("T04", "C-02"): (
        "本图按八问注册（在临时副本里跑）",
        "green",
        "drawing check drawings/DRW-0002.md 退出 0：本图八问逐条有指到（AC-58）",
    ),
    ("T04", "C-03"): (
        "字段认领与确认面的既有收据仍绿",
        "green",
        "tests.test_drawing_contract 全绿：字段认领与确认面（AC-58）",
    ),
    ("T04", "C-04"): (
        "八问与合同面的收据一起绿（收窄到本任务相关模块）",
        "green",
        "tests.test_contract_checklist 与 tests.test_drawing_contract 全绿（AC-58/AC-80）",
    ),
    ("T04", "C-05"): (
        "执行 AC-65 的验收命令：plan --check 证明进度表与已注册事实一致",
        "green",
        "`{python} -m codist.plan --check` 退出 0（AC-65）",
    ),
    ("T05", "C-01"): (
        "实现版本绑定、求交与里程碑门，跑 AC-54 的收据",
        "green",
        "tests.test_prd_revision 全绿：旧图钉旧版过、新 rev 钉旧版拒、scope 求交、里程碑门与引导期例外（AC-30/AC-54/AC-62）",
    ),
    ("T05", "C-02"): (
        "在真实仓库上跑一次只读扫描",
        "green",
        "`{python} -m codist.prd_revision scan --root .` 退出 0：无失效图、无未就绪里程碑（AC-54）",
    ),
    ("T05", "C-03"): (
        "跑 stale 夹具负例并断言退出 2 与首行拒绝码",
        "green",
        "外层退出 0：内层 `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/stale` 退出 2 且 stdout 首行是 `E_PRD_HASH_MISMATCH`（AC-54）",
    ),
    ("T05", "C-04"): (
        "跑 early 夹具负例并断言退出 2 与首行拒绝码",
        "green",
        "外层退出 0：内层 `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/early` 退出 2 且 stdout 首行是 `E_MILESTONE_NOT_READY`（AC-30）",
    ),
    ("T05", "C-05"): (
        "跑 unknown 夹具负例并断言退出 2 与首行拒绝码",
        "green",
        "外层退出 0：内层 `{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/unknown` 退出 2 且 stdout 首行是 `E_MILESTONE_UNKNOWN`（AC-62）",
    ),
    ("T05", "C-06"): (
        "拿收口器夹具验引导期例外放行",
        "green",
        "`{python} -m codist.prd_revision scan --root tests/fixtures/prd-revision/close-bootstrap` 退出 0，例外只放 DRW-0003（AC-62/DEC-10）",
    ),
    ("T05", "C-07"): (
        "本图在里程碑门下仍能注册（在临时副本里跑）",
        "green",
        "drawing check drawings/DRW-0002.md 退出 0：本图未被里程碑门误挡（AC-30）",
    ),
    ("T05", "C-08"): (
        "AC-30/62 的字面 verify：milestones check 退 0",
        "green",
        "`{python} -m codist.milestones check` 退出 0（AC-30/AC-62 的字面门）",
    ),
    ("T06", "C-01"): (
        "实现 doctor 与 credential_state，跑 set/unset 收据",
        "green",
        "tests.test_doctor 全绿：set/unset 与缺项路径，输出无凭据值（AC-08）",
    ),
    ("T06", "C-02"): (
        "实现 portability 与豁免表，跑扫描收据",
        "green",
        "tests.test_portability 全绿：绝对路径/盘符/主机名/凭据/未登记豁免各被点名（AC-09）",
    ),
    ("T06", "C-03"): (
        "离线跑 doctor 的三态与缺项判定（不碰真实宿主）",
        "green",
        "tests.test_doctor 全绿：离线三态与缺项判定（AC-08）",
    ),
    ("T06", "C-04"): (
        "清理文档类盘符后整仓扫一次",
        "green",
        "`{python} -m codist.portability check --all` 退出 0：判据面 0 命中、冻结项单独计数（AC-09）",
    ),
    ("T06", "C-05"): (
        "跑 leaky 夹具负例并断言退出 2 与 E_PORT_* 码",
        "green",
        "外层退出 0：内层 `{python} -m codist.portability check --paths-from tests/fixtures/portability/tracked-leaky.txt --root tests/fixtures/portability/leaky` 退出 2 且输出含 `E_PORT_PATH`/`E_PORT_SECRET` 并点名文件行号（AC-09）",
    ),
    ("T06", "C-06"): (
        "两份收据一起绿（收窄到本任务模块）",
        "green",
        "tests.test_portability 与 tests.test_doctor 全绿（AC-08/AC-09）",
    ),
    ("T06", "C-07"): (
        "执行 AC-08 的验收命令：真跑 EP-03 的 invoke（离线夹具判定，不联网、不建会话）",
        "green",
        "`{python} -m codist.doctor --json` 退出 0：固定键序摘要，凭据只报 set/unset（AC-08）",
    ),
    ("T07", "C-01"): (
        "实现三条关系判定、干跑门禁与 baseline 约束，跑 AC-59/AC-60 的收据",
        "green",
        "tests.test_drawing_relations 全绿：后置入口/双创建者/无 wiring/baseline 缺 must_not/干跑缺口各拒（AC-59/AC-60）",
    ),
    ("T07", "C-02"): (
        "本图在关系层与干跑门下仍能注册（在临时副本里跑）",
        "green",
        "drawing check drawings/DRW-0002.md 退出 0：本图未被自己的规则判红（AC-59）",
    ),
    ("T07", "C-03"): (
        "跑后置入口夹具负例并断言退出 2 与首行拒绝码",
        "green",
        "外层退出 0：内层 `{python} -m codist.drawing check --stage list tests/fixtures/relations/step-uses-later-entrypoint.md` 退出 2 且 stdout 首行是 `E_STEP_USES_LATER_ENTRYPOINT`（AC-59）",
    ),
    ("T07", "C-04"): (
        "跑 baseline 缺 must_not 夹具负例并断言退出 2 与首行拒绝码",
        "green",
        "外层退出 0：内层 `{python} -m codist.drawing check --stage list tests/fixtures/relations/baseline-without-mustnot.md` 退出 2 且 stdout 首行是 `E_BASELINE_MUST_NOT`（AC-61）",
    ),
    ("T07", "C-05"): (
        "跑前置里程碑未就绪夹具负例并断言退出 2 与首行拒绝码",
        "green",
        "外层退出 0：内层 `{python} -m codist.drawing check tests/fixtures/relations/milestone-not-ready.md` 退出 2 且 stdout 首行是 `E_MILESTONE_NOT_READY`（AC-59/AC-60）",
    ),
    ("T07", "C-06"): (
        "kind 闭集的收据仍绿",
        "green",
        "tests.test_drawing_contract 全绿：kind 闭集含 baseline、yellow 被拒（AC-61）",
    ),
    ("T08", "C-01"): (
        "实现基线判定与默认加载，并在隔离测试里锁三条：基线含 A、当前缺 A → 拒；拒时旧字节保留；重复执行幂等",
        "green",
        "tests.test_anchor_baseline 全绿：三条单调性断言各命中（AC-76）",
    ),
    ("T08", "C-02"): (
        "重建锚点基线：真实文件成功落盘（在临时副本执行，不写真仓库 docs/）",
        "green",
        "`{python} -m codist.sources baseline --write` 退出 0 且 docs/anchors.baseline.json 落盘（AC-76）",
    ),
    ("T08", "C-03"): (
        "双向核对在真实需求记录上仍绿",
        "green",
        "`{python} -m codist.sources check --prd prd/PRD-0001.md` 退出 0：锚点与 REQ 双向核对（AC-39）",
    ),
    ("T08", "C-04"): (
        "术语与闭集名字的收据",
        "green",
        "tests.test_prd_checks 全绿：术语缺席拒、闭集名字与 AC 不可达只 warning（AC-57/AC-68/AC-69）",
    ),
    ("T08", "C-05"): (
        "锚点侧的既有收据仍绿",
        "green",
        "tests.test_sources 全绿：锚点侧既有收据（AC-38/AC-39）",
    ),
    ("T08", "C-06"): (
        "PRD 校验退出 0：warning 只报不拒",
        "green",
        "`{python} -m codist.prd check prd/PRD-0001.md` 退出 0：warning 不升级为拒绝（AC-68/AC-69）",
    ),
    ("T08", "C-07"): (
        "执行 AC-38 的验收命令：真跑 EP-05 的最短形态（默认锚点基线）",
        "green",
        "`{python} -m codist.sources check` 退出 0（AC-38）",
    ),
    ("T09", "C-01"): (
        "实现封套报告与两个只读子模式，跑 AC-03/AC-04 的收据",
        "green",
        "tests.test_ledger_schema 全绿：四种坏输入各报码、31 类闭集与 EVENT_TYPES 一致（AC-03/AC-04）",
    ),
    ("T09", "C-02"): (
        "在真实账本上跑一次封套子模式",
        "green",
        "`{python} -m codist.ledger verify --schema` 退出 0：11 字段与 31 类，事件数与 --full 一致（AC-03）",
    ),
    ("T09", "C-03"): (
        "payload 上限子模式跑一次",
        "green",
        "`{python} -m codist.ledger verify --payload-limit` 退出 0（AC-04）",
    ),
    ("T09", "C-04"): (
        "缓存两态等价的收据",
        "green",
        "tests.test_ledger_head 全绿：删/改坏 HEAD 后读面与全量回放逐字相同、不追加 system.recovered（AC-02）",
    ),
    ("T09", "C-05"): (
        "全量校验不受影响",
        "green",
        "`{python} -m codist.ledger verify --full` 退出 0：校验路径不写事件（AC-03/AC-04）",
    ),
    ("T10", "C-01"): (
        "收口前在临时根重生成进度表并验过期判定（不写真仓库）",
        "green",
        "tests.test_plan 全绿，退出 0：临时根的生成与过期判定都成立（REQ-49/AC-65 的前置）",
    ),
    ("T10", "C-02"): (
        "进度表与账本一致（在 T10 被接受之前必须绿）",
        "green",
        "`{python} -m codist.plan --check` 退出 0（AC-65）",
    ),
    ("T10", "C-03"): (
        "入口 EP-01：对本次签署稿（rev26）的重复校验（在临时副本里跑）",
        "green",
        "drawing check drawings/DRW-0002.md 退出 0（EP-01）",
    ),
    ("T10", "C-04"): (
        "入口 EP-02：失效扫描",
        "green",
        "`{python} -m codist.prd_revision scan` 退出 0（EP-02）",
    ),
    ("T10", "C-05"): (
        "入口 EP-03：离线跑 doctor 判定（与 EP-03 的 e2e 同一条命令）",
        "green",
        "tests.test_doctor 全绿（EP-03 离线判定）",
    ),
    ("T10", "C-06"): (
        "入口 EP-04：可移植性（清理后 0，冻结项单列）",
        "green",
        "`{python} -m codist.portability check --all` 退出 0（EP-04）",
    ),
    ("T10", "C-07"): (
        "入口 EP-05：需求记录双向核对",
        "green",
        "`{python} -m codist.sources check --prd prd/PRD-0001.md` 退出 0（EP-05）",
    ),
    ("T10", "C-08"): (
        "入口 EP-06：账本封套",
        "green",
        "`{python} -m codist.ledger verify --schema` 退出 0（EP-06）",
    ),
    ("T10", "C-09"): (
        "入口 EP-07：越界判定跑一次，只改 import 行的 diff 必须放行",
        "green",
        "`{python} -m codist.scope_drift check --diff tests/fixtures/scope-drift/import-only.diff --drawing drawings/DRW-0001.md --task T01` 退出 0（EP-07）",
    ),
    ("T10", "C-10"): (
        "入口 EP-08：PRD 校验单跑一次（warning 不拒）",
        "green",
        "`{python} -m codist.prd check prd/PRD-0001.md` 退出 0（EP-08）",
    ),
    ("T10", "C-11"): (
        "--require-checks 不看注册表：任何 full 带旗标都要求六项齐全（正例：六项全在；在临时副本里跑）",
        "green",
        "`{python} -m codist.drawing check --require-checks drawings/DRW-0002.md` 退出 0（六项检查全在）",
    ),
    ("T10", "C-12"): (
        "把八个入口串成一条 e2e，并跑 EP-07 的负例",
        "green",
        "tests.test_contract_e2e 全绿：八入口各退出 0，坏输入退 2 且首行码成立，账本不追加（AC-03/AC-54/AC-77…80）",
    ),
    ("T10", "C-13"): (
        "三组单元收据之一：闭集与 @2、属主、记录、八问",
        "green",
        "tests.test_declaration_model、tests.test_declaration_at2、tests.test_ownership、tests.test_decision_record、tests.test_contract_checklist 全绿（AC-77…80）",
    ),
    ("T10", "C-14"): (
        "三组单元收据之二：版本、关系、环境",
        "green",
        "tests.test_prd_revision、tests.test_drawing_relations、tests.test_doctor、tests.test_portability 全绿（AC-54/AC-59/AC-60/AC-08/AC-09）",
    ),
    ("T10", "C-15"): (
        "三组单元收据之三：账本封套、缓存、PRD 侧、锚点",
        "green",
        "tests.test_ledger_schema、tests.test_ledger_head、tests.test_prd_checks、tests.test_sources、tests.test_anchor_baseline 全绿（AC-02/AC-03/AC-04/AC-38/AC-39/AC-57/AC-68/AC-69/AC-76）",
    ),
    ("T10", "C-16"): (
        "干净环境复跑（AC-65）：真仓库 check + 仓库外临时副本 venv；跳过即失败",
        "green",
        "外层退出 0：内层 `{python} -m unittest -v tests.test_install_clean_env` 退出 0，两个目标用例都打印 ok，输出无 skipped（AC-65）",
    ),
    ("T10", "C-17"): (
        "全量回归",
        "green",
        "`{python} -m unittest discover -s tests -t .` 退出 0，0 failures / 0 errors",
    ),
    ("T10", "C-18"): (
        "补跑入口 EP-03 的 e2e（AC-08 的同一命令）：doctor --json 证明环境判定这一条入口本身",
        "green",
        "`{python} -m codist.doctor --json` 退出 0（EP-03 的 e2e，AC-08）",
    ),
    ("T10", "C-19"): (
        "消费 DRW-0004 的 milestones check（本图不声明该入口）：证明里程碑门这一条外部入口本身",
        "green",
        "`{python} -m codist.milestones check` 退出 0（AC-30/AC-62 的同一命令）",
    ),
    ("T11", "C-01"): (
        "写移交数据的派生与校验，并删掉源码常量",
        "green",
        "tests.test_owner_handover_data 全绿：承接图未注册不生效、注册后改指、后写覆盖、形状错误各报码（AC-78）",
    ),
    ("T11", "C-02"): (
        "属主与注册侧的回归",
        "green",
        "tests.test_ownership、tests.test_owner_handover、tests.test_scope_drift_owners、tests.test_drawing_schema 全绿（AC-78）",
    ),
    ("T11", "C-03"): (
        "本图 rev26 复验（重复校验，不追加事件；在临时副本里跑）",
        "green",
        "`{python} -m codist.drawing check drawings/DRW-0002.md --require-checks` 退出 0（handover 条目全部解析）",
    ),
    ("T12", "C-01"): (
        "跑 M6 夹具负例并断言退出 2 与首行拒绝码",
        "green",
        "外层退出 0：内层 `{python} -m codist.drawing check tests/fixtures/relations/milestone-not-ready.md` 退出 2 且 stdout 首行是 `E_MILESTONE_NOT_READY`（M6 已收口走冻结分支，码不变；AC-59/AC-60）",
    ),
    ("T12", "C-02"): (
        "关系层回归（夹具路径与 M1 的 C-05 不变）",
        "green",
        "tests.test_drawing_relations 全绿（AC-59/AC-60）",
    ),
}

# ---------------------------------------------------------------- deliverable index
# (task, id) -> infrastructure {owner, reason}
INFRA: dict[tuple[str, str], dict[str, str]] = {
    ("T01", "D-01"): {"owner": "declarations", "reason": "21 键闭集与版本表的实现归宿"},
    ("T01", "D-02"): {"owner": "declarations", "reason": "版本门控由 declarations 的版本表判定"},
    ("T01", "D-03"): {"owner": "drawing", "reason": "注册口的阶段顺序与延迟导入归 drawing"},
    ("T01", "D-04"): {"owner": "T01", "reason": "码表文档与预登记是本任务的收据"},
    ("T01", "D-05"): {"owner": "T01", "reason": "声明夹具与收据测试由本任务交付"},
    ("T02", "D-01"): {"owner": "ownership", "reason": "六条派生规则与 owner_of 的实现归宿"},
    ("T02", "D-02"): {"owner": "ownership", "reason": "OWNERS 表由 ownership 在 full check 物化"},
    ("T02", "D-03"): {"owner": "scope_drift", "reason": "diff 解析与按序判定的实现归宿"},
    ("T02", "D-04"): {"owner": "T02", "reason": "收据测试集合；单文件归宿见 D-06/D-07"},
    ("T02", "D-05"): {"owner": "T02", "reason": "owners/ 与 scope-drift/ 夹具由本任务交付"},
    ("T03", "D-01"): {"owner": "decision", "reason": "五段记录校验与不可变的实现归宿"},
    ("T03", "D-02"): {"owner": "decision", "reason": "单向状态与重开判定归 decision"},
    ("T03", "D-03"): {"owner": "T03", "reason": "收据测试与缺段夹具；单文件归宿见 D-04"},
    ("T04", "D-01"): {"owner": "checklist", "reason": "注册前八问与字段认领的实现归宿"},
    ("T04", "D-02"): {"owner": "checklist", "reason": "intent 闭集与 prerequisite 谓词归 checklist"},
    ("T04", "D-03"): {"owner": "T04", "reason": "manual.jsonl 是本图创建的实体收据"},
    ("T04", "D-04"): {"owner": "T04", "reason": "收据测试与两份夹具；单文件归宿见 D-05"},
    ("T05", "D-01"): {"owner": "prd_revision", "reason": "版本绑定、失效求交的实现归宿"},
    ("T05", "D-02"): {"owner": "prd_revision", "reason": "里程碑门与引导期例外归 prd_revision"},
    ("T05", "D-03"): {"owner": "prd_revision", "reason": "scan 命令面归 prd_revision"},
    ("T05", "D-04"): {"owner": "T05", "reason": "收据测试与四份夹具；单文件归宿见 D-05"},
    ("T06", "D-01"): {"owner": "doctor", "reason": "doctor 命令与判定项的实现归宿"},
    ("T06", "D-02"): {"owner": "dsh_bridge", "reason": "凭据存在性读取归 dsh_bridge"},
    ("T06", "D-03"): {"owner": "portability", "reason": "可移植性扫描与豁免的实现归宿"},
    ("T06", "D-04"): {"owner": "portability", "reason": "豁免表与文档清理口径归 portability"},
    ("T06", "D-05"): {"owner": "T06", "reason": "夹具与收据测试集合；单文件归宿见 D-06/D-07"},
    ("T07", "D-01"): {"owner": "drawing_relations", "reason": "三条关系判定的实现归宿"},
    ("T07", "D-02"): {"owner": "drawing_relations", "reason": "干跑门禁归 drawing_relations"},
    ("T07", "D-03"): {"owner": "drawing_relations", "reason": "baseline 额外约束归 drawing_relations"},
    ("T07", "D-04"): {"owner": "T07", "reason": "收据测试与六份夹具；单文件归宿见 D-05"},
    ("T08", "D-01"): {"owner": "prd_checks", "reason": "术语表判定归 prd_checks"},
    ("T08", "D-02"): {"owner": "prd_checks", "reason": "闭集名字与规模判定归 prd_checks"},
    ("T08", "D-03"): {"owner": "sources", "reason": "AC 命令可达判定归 sources"},
    ("T08", "D-04"): {"owner": "sources", "reason": "锚点基线的默认加载与重写归 sources"},
    ("T08", "D-05"): {"owner": "T08", "reason": "收据测试与两份夹具；单文件归宿见 D-06/D-07"},
    ("T09", "D-02"): {"owner": "ledger", "reason": "verify 的两个只读子模式归 ledger"},
    ("T09", "D-03"): {"owner": "ledger_core", "reason": "缓存等价判定归 ledger_core 的只读报告"},
    ("T09", "D-04"): {"owner": "T09", "reason": "收据测试与两份夹具；单文件归宿见 D-05/D-06"},
    ("T10", "D-02"): {"owner": "T10", "reason": "收口收据文档由本任务交付"},
    ("T12", "D-02"): {"owner": "T12", "reason": "T12 的施工收据文档"},
}

# Source deliverables whose owner is a module but which need no extra deliverable.
INFRA[("T09", "D-01")] = {"owner": "ledger_core", "reason": "envelope_report 是 ledger_core 的只读符号"}
INFRA[("T10", "D-01")] = {"owner": "T10", "reason": "八入口 e2e 收据由本任务交付"}
INFRA[("T10", "D-03")] = {"owner": "T10", "reason": "AC-65 的干净环境收据由本任务交付"}
INFRA[("T11", "D-01")] = {"owner": "ownership", "reason": "handover 数据派生归 ownership"}
INFRA[("T11", "D-02")] = {"owner": "drawing_schema", "reason": "机器块顶层 handover 的形状归 drawing_schema"}
INFRA[("T11", "D-03")] = {"owner": "T11", "reason": "handover 数据收据测试由本任务交付"}
INFRA[("T12", "D-01")] = {"owner": "T12", "reason": "M6 里程碑负例夹具由本任务改造"}

# New deliverables: (task, id, name, kind, shape, req_refs, owner, reason)
NEW_DELIVERABLES: list[tuple[str, str, str, str, str, list[str], str, str]] = [
    ("T01", "D-06", "tests/test_plan.py", "artifact", "临时根上覆盖 PROGRESS 生成、缺失与过期判定；不写真仓库", ["REQ-21"], "T01", "既有 M1 收据测试，被 T01 C-01 与 T10 C-01 引用"),
    ("T01", "D-07", "tests/test_drawing_codes_have_fix.py", "artifact", "终态码闭集每个码都有 fix 与归属任务", ["REQ-25"], "T01", "既有 M1 收据测试，被 T01 C-07 引用"),
    ("T01", "D-08", "tests/test_drawing_contract.py", "artifact", "产物、确认与 kind 闭集的合同面收据", ["REQ-21"], "T01", "既有 M1 收据测试，被 T01/T04/T07 引用"),
    ("T02", "D-06", "tests/test_ownership.py", "artifact", "六条派生、最长前缀、writes 越权与 OWNERS 冲突", ["REQ-61"], "T02", "既有 M1 收据测试，被 T02 C-01 与 T11 C-02 引用"),
    ("T02", "D-07", "tests/test_scope_drift_owners.py", "artifact", "五类声明与 created/modified 基线判定", ["REQ-61"], "T02", "既有 M1 收据测试，被 T02 C-02 与 T11 C-02 引用"),
    ("T02", "D-08", "tests/test_scope_drift.py", "artifact", "既有越界判定回归", ["REQ-61"], "T02", "既有 M1 收据测试，被 T02 C-06 引用"),
    ("T02", "D-09", "tests/fixtures/scope-drift/import-only.diff", "artifact", "只改 import 行的迁移 diff（正例）", ["REQ-61"], "T02", "既有 M1 夹具，被 T02 C-03 与 T10 C-09 引用"),
    ("T02", "D-10", "tests/fixtures/scope-drift/undeclared.diff", "artifact", "未声明路径的 diff（负例）", ["REQ-61"], "T02", "既有 M1 夹具，被 T02 C-04 引用"),
    ("T03", "D-04", "tests/test_decision_record.py", "artifact", "五段记录、引用与不可变的收据", ["REQ-61"], "T03", "既有 M1 收据测试，被 T03 C-01 与 T10 C-13 引用"),
    ("T04", "D-05", "tests/test_contract_checklist.py", "artifact", "八问、字段认领、谓词闭集与 manual 记录形状", ["REQ-42"], "T04", "既有 M1 收据测试，被 T04 C-01 与 T10 C-13 引用"),
    ("T05", "D-05", "tests/test_prd_revision.py", "artifact", "版本绑定、失效求交、里程碑门与引导期例外", ["REQ-37"], "T05", "既有 M1 收据测试，被 T05 C-01 与 T10 C-14 引用"),
    ("T06", "D-06", "tests/test_doctor.py", "artifact", "离线三态、缺项判定与凭据只报 set/unset", ["REQ-05"], "T06", "既有 M1 收据测试，被 T06 与 T10 引用"),
    ("T06", "D-07", "tests/test_portability.py", "artifact", "绝对路径/盘符/主机名/凭据扫描与豁免计数", ["REQ-05"], "T06", "既有 M1 收据测试，被 T06 与 T10 引用"),
    ("T07", "D-05", "tests/test_drawing_relations.py", "artifact", "三条关系判定、干跑门禁与 baseline 约束", ["REQ-43"], "T07", "既有 M1 收据测试，被 T07/T10/T12 引用"),
    ("T08", "D-06", "tests/test_prd_checks.py", "artifact", "术语、闭集名字与 AC 命令可达", ["REQ-41"], "T08", "既有 M1 收据测试，被 T08 C-04 与 T10 C-15 引用"),
    ("T08", "D-07", "tests/test_sources.py", "artifact", "锚点核对与锚点基线", ["REQ-28"], "T08", "既有 M1 收据测试，被 T08 C-05 与 T10 C-15 引用"),
    ("T09", "D-05", "tests/test_ledger_schema.py", "artifact", "封套字段、type 闭集、hash 复算与 payload 上限", ["REQ-02"], "T09", "既有 M1 收据测试，被 T09 C-01 与 T10 C-15 引用"),
    ("T09", "D-06", "tests/test_ledger_head.py", "artifact", "删/改坏 HEAD 后的缓存等价", ["REQ-01"], "T09", "既有 M1 收据测试，被 T09 C-04 与 T10 C-15 引用"),
    ("T11", "D-04", "tests/test_drawing_schema.py", "artifact", "结构、标识、确认与 kind 闭集", ["REQ-61"], "T11", "既有 M1 收据测试，被 T11 C-02 引用"),
]
