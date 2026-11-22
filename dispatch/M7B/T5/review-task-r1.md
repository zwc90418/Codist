# M7B T5 独立只读评审任务书（r1）

## 评审范围与强约束
- **纯静态审查**：**不要调用任何 shell/文件工具，不要跑测试套件**；所需全部证据、分类表与核心代码片段已完整内联于下文。
- 本轮**零生产代码改动**（`src/codist/**` 全部 0 diff，未新增产品侧 `remedy_registry`，未放宽任何既有校验，未改 `prd/**` / `arch/**` / `drawings/**` / `ledger/**` / `reviews/**`）。
- 过度工程红线：新发现必须附**可复现输入/反例**才计入 P1；无仓内反例的低概率加固只记 P2 advisory，不计 P1。
- **结尾格式（必须单行输出）**：
  - `P0=n P1=n P2=n P3=n`
  - `CONCLUSION: pass` 或 `CONCLUSION: fail`

## 1. 交付文件与实跑收据
- 新建：`tests/gate_remedies.py`（471 行）、`tests/fixtures/emitted-codes.json`（355 条有序冻结码）、`tests/test_gate_liveness.py`（1520 行）、`tests/test_six_ac_tightening_e2e.py`（537 行）。
- AST 扫描与三分类实时计数（不写死在断言中，全部用集合运算校验）：
  `{"scanned": 407, "state_gates": 28, "state_gates_human_only": 8, "state_gates_executable": 20, "corrupt_env": 24, "edit_candidate": 355}`
- 耗时：`test_gate_liveness` = `24.28s`（< 120s 上限），`test_six_ac_tightening_e2e` = `10.61s`。
- 门禁实跑：
  - `unittest tests.test_gate_liveness tests.test_six_ac_tightening_e2e tests.test_code_capability_trace` → exit 0（21 tests OK）
  - `unittest tests.test_plan_segments` → exit 0（11 tests OK，已修 `gate_remedies.py` 中 `current.jsonl` 注释引用）
  - `codist.arch check arch/ARCH-0001.md` → exit 0
  - `codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27` → exit 0
  - `codist.drawing check --stage list drawings/DRW-0022.md` → exit 0
  - `codist.portability check`（新增 4 文件）→ exit 0（0 处违规）

## 2. F1–F9 跃迁实跑摘要与运行时 `blocked_points`

| 族 | 真实触发的 STATE_GATES 码 | 结束活跃码集 | `operator.override` |
|---|---|---|---:|
| F1 | `(无)` | `[]` | `0` |
| F2 | `E_ALIGNMENT_REQUIRED, E_IMPACT_HOLD, E_IMPACT_MISSING` | `[]` | `0` |
| F3 | `E_IMPACT_CONE_MISMATCH, E_IMPACT_CONE_UNANSWERED` | `[]` | `0` |
| F4 | `E_ALIGNMENT_REQUIRED, E_ARCH_PRD_NOT_LATEST, E_ARCH_STALE, E_IMPACT_HOLD` | `[]` | `0` |
| F5 | `E_REVIEW_RECORD_STALE` | `[]` | `0` |
| F6 | `E_ARCH_CLOCK_READ, E_ARCH_LAYER_IMPORT_OVERDUE, E_ARCH_RATCHET, E_PORT_EXEMPTION_EXPIRED, E_RUN_DEBT_EXPIRED` | `[]` | `0` |
| F7 | `E_ALIGNMENT_REQUIRED, E_IMPACT_HOLD` | `[]` | `0` |
| F8 | `E_ALIGNMENT_REQUIRED, E_ALIGN_RETIRE_REQUIRED, E_MILESTONE_NOT_READY` | `[]` | `0` |
| F9 | `E_DRAWING_NOT_ACTIVE, E_MS_ARCH_HOLD, E_MS_ARCH_STALE, E_PROGRESS_MISSING, E_PROGRESS_STALE` | `[]` | `0` |

运行时生成的 `blocked_points`（全部 20 条非 `human_decision_only` 状态码 100% 触发并清零）：
```json
{
  "E_ALIGNMENT_REQUIRED": [
    "arch_impact.check_hold:dispatch_request",
    "codist.closure check",
    "codist.drawing check"
  ],
  "E_ALIGN_RETIRE_REQUIRED": [
    "codist.closure check"
  ],
  "E_ARCH_CLOCK_READ": [
    "codist.arch check"
  ],
  "E_ARCH_LAYER_IMPORT_OVERDUE": [
    "codist.arch check"
  ],
  "E_ARCH_PRD_NOT_LATEST": [
    "codist.arch check"
  ],
  "E_ARCH_RATCHET": [
    "codist.closure check"
  ],
  "E_ARCH_STALE": [
    "codist.drawing check"
  ],
  "E_DRAWING_NOT_ACTIVE": [
    "activation.require_active"
  ],
  "E_IMPACT_CONE_MISMATCH": [
    "codist.impact_cone check"
  ],
  "E_IMPACT_CONE_UNANSWERED": [
    "codist.impact_cone check"
  ],
  "E_IMPACT_HOLD": [
    "arch_impact.check_hold:dispatch_request",
    "codist.drawing check"
  ],
  "E_IMPACT_MISSING": [
    "codist.impact_cone check"
  ],
  "E_MILESTONE_NOT_READY": [
    "codist.closure check"
  ],
  "E_MS_ARCH_HOLD": [
    "codist.milestones confirm"
  ],
  "E_MS_ARCH_STALE": [
    "codist.milestones confirm"
  ],
  "E_PORT_EXEMPTION_EXPIRED": [
    "codist.portability check"
  ],
  "E_PROGRESS_MISSING": [
    "codist.plan --check"
  ],
  "E_PROGRESS_STALE": [
    "codist.plan --check"
  ],
  "E_REVIEW_RECORD_STALE": [
    "review_checks._check_pins"
  ],
  "E_RUN_DEBT_EXPIRED": [
    "codist.closure check"
  ]
}
```

六处 AC 收紧端到端实跑结果（AC-08 / 48 / 69 / 70 / 81 / 111）：
`{"six_acs": ["AC-08", "AC-48", "AC-69", "AC-70", "AC-81", "AC-111"], "cone_status": "complete", "cone_first_order_drawings": ["DRW-0001", "DRW-0002", "DRW-0005", "DRW-0014"], "unrelated_drawing": "DRW-0099", "new_drawing_for_ac48": "DRW-0015", "aligned_drawings": ["DRW-0001", "DRW-0002", "DRW-0005", "DRW-0014"], "m1_closed": true, "m2_closed": true, "override_count": 0}`

## 3. 完整 `STATE_GATES`（28 条）与 `CORRUPT_ENV`（24 条）清单

### 3.1 `STATE_GATES`
- `BLOCK_AMEND_BUDGET` (HUMAN, human=True): `{python} -m codist.flow check --ladder` — 图纸修订/重开预算到顶，须操作员人工裁决授权扩额或拆分任务
- `BLOCK_AUTH_REQUIRED` (HUMAN, human=True): `{python} -m codist.flow check --ladder` — 操作越权或缺少操作员授权，须操作员签发授权后再推进
- `BLOCK_CONFIRM_REQUIRED` (HUMAN, human=True): `{python} -m codist.doctor --rules --confirmed --root {root}` — 需求或规则块首次注入尚未获操作员确认，须操作员显式确认
- `BLOCK_LEDGER_UNRECOVERABLE` (HUMAN, human=True): `{python} -m codist.ledger verify --full --root {root}` — 账本自动恢复失败，须操作员介入从备份恢复
- `BLOCK_REQUIREMENT_CONFLICT` (HUMAN, human=True): `{python} -m codist.flow check --ladder` — 两条需求存在互斥冲突，须操作员裁决取舍
- `BLOCK_REVIEW_WAIVER` (HUMAN, human=True): `{python} -m codist.review waive --root {root}` — 评审轮次预算耗尽，须操作员决定豁免或返工
- `BLOCK_SCOPE_CHANGE` (HUMAN, human=True): `{python} -m codist.flow check --ladder` — 修复超出既定范围或需变更需求，须操作员确认范围变更
- `BLOCK_VERDICT_CONFLICT` (HUMAN, human=True): `{python} -m codist.flow check --ladder` — 独立评审与反驳证据对等，须操作员最终裁决
- `E_ALIGNMENT_REQUIRED` (F2, human=False): `{python} -m codist.impact_cone record --root {root} --prd-rev {prd_rev} --arch-rev {arch_rev} --level minor --milestones {milestone} --summary {summary} --rationale {rationale} --decided-by operator --at {at} --defenses {defenses} --write && {python} -m codist.drawing amend --reason align --of {of_rev} {align_drawing} --root {root}` — 待对齐集合非空或 align 目标 AC 未实跑通过，冻结常规 build/fix 派工/修订/收口
- `E_ALIGN_RETIRE_REQUIRED` (F8, human=False): `{python} -m codist.closure check --milestone {milestone} --root {root} --now {now} --json && {python} -m codist.closure confirm --milestone {milestone} --root {root} --now {now} --json` — kind:align 任务的 retires[] 谓词尚未在代码库中满足，完成退役后收口通过
- `E_ARCH_CLOCK_READ` (F6, human=False): `{python} -m codist.arch check {arch_file} --root {root} --json` — arch/clock-allowlist.json 双锚例外因里程碑收口或硬日期已过而逾期，改为注入时钟并清例外后复验
- `E_ARCH_LAYER_IMPORT_OVERDUE` (F6, human=False): `{python} -m codist.arch check {arch_file} --root {root} --json` — arch/layers-allowlist.json 双锚例外因里程碑收口或硬日期已过而逾期，清例外并移除越层导入后复验
- `E_ARCH_PRD_NOT_LATEST` (F4, human=False): `{python} -m codist.arch register {arch_file} --no-placeholder --root {root}` — 已注册 ARCH 订阅的 PRD 切片发生实质变化，须升版并注册新 ARCH
- `E_ARCH_RATCHET` (F6, human=False): `{python} -m codist.closure check --milestone {milestone} --root {root} --now {now} --json` — arch/ratchet.json 双锚例外到期或锚在当前收口里程碑，清例外/降行数后复验
- `E_ARCH_STALE` (F4, human=False): `{python} -m codist.drawing amend --reason align --of {of_rev} {align_drawing} --root {root}` — 上游 ARCH 升版且消费切片实质变化，图纸须升版重钉并完成对齐修订
- `E_DRAWING_NOT_ACTIVE` (F9, human=False): `{python} -m codist.dispatch activate --drawing-id {drawing_id} --revision {drawing_rev} --at {at} --root {root}` — 已注册图纸尚未激活，派工前须经 dispatch activate 落 drawing.activated
- `E_IMPACT_CONE_MISMATCH` (F3, human=False): `{python} -m codist.impact_cone record --root {root} --prd-rev {prd_rev} --arch-rev {arch_rev} --level minor --milestones {milestone} --summary {summary} --rationale {rationale} --decided-by operator --at {at} --defenses {defenses} --write` — impact@2 的 cone.sha256 或 cone.inputs[] 与账本权威清单重算值不符
- `E_IMPACT_CONE_UNANSWERED` (F3, human=False): `{python} -m codist.impact_cone record --root {root} --prd-rev {prd_rev} --arch-rev {arch_rev} --level minor --milestones {milestone} --summary {summary} --rationale {rationale} --decided-by operator --at {at} --defenses {defenses} --write` — impact@2 的 three_defenses.contract_break 漏答 second_order 目标或证据路径缺失
- `E_IMPACT_HOLD` (F2, human=False): `{python} -m codist.impact_cone record --root {root} --prd-rev {prd_rev} --arch-rev {arch_rev} --level minor --milestones {milestone} --summary {summary} --rationale {rationale} --decided-by operator --at {at} --defenses {defenses} --write && {python} -m codist.drawing amend --reason align --of {of_rev} {align_drawing} --root {root}` — 影响面 hold 生效（缺记录、degraded_unknown 或锥内目标待对齐）
- `E_IMPACT_MISSING` (F2, human=False): `{python} -m codist.impact_cone record --root {root} --prd-rev {prd_rev} --arch-rev {arch_rev} --level minor --milestones {milestone} --summary {summary} --rationale {rationale} --decided-by operator --at {at} --defenses {defenses} --write` — 新 (prd_rev, arch_rev) 对缺少 impact@2 影响面记录
- `E_MILESTONE_NOT_READY` (F8, human=False): `{python} -m codist.closure check --milestone {milestone} --root {root} --now {now} --json && {python} -m codist.closure confirm --milestone {milestone} --root {root} --now {now} --json` — 里程碑任务或验收证据尚未就绪，补齐实现与验收证据后收口通过
- `E_MS_ARCH_HOLD` (F9, human=False): `{python} -m codist.impact_cone record --root {root} --prd-rev {prd_rev} --arch-rev {arch_rev} --level minor --milestones {milestone} --summary {summary} --rationale {rationale} --decided-by operator --at {at} --defenses {defenses} --write && {python} -m codist.milestones --root {root} confirm {milestones_file}` — 里程碑确认被当前 (prd, arch) 对影响面 hold 挡住，落合规 impact@2 后重新 confirm
- `E_MS_ARCH_STALE` (F9, human=False): `{python} -m codist.milestones --root {root} confirm {milestones_file}` — ARCH 已升版，重钉里程碑草案 arch pin 后执行 milestones confirm
- `E_PORT_EXEMPTION_EXPIRED` (F6, human=False): `{python} -m codist.portability check --paths-from {paths_from} --root {root} --now {now}` — docs/PORTABILITY-EXEMPTIONS.json 豁免到期，清除或续期后复验可移植性
- `E_PROGRESS_MISSING` (F9, human=False): `{python} -m codist.plan --write --root {root}` — docs/PROGRESS.md 缺失，执行 codist.plan --write 派生落盘
- `E_PROGRESS_STALE` (F9, human=False): `{python} -m codist.plan --write --root {root}` — 账本或计划推进后 docs/PROGRESS.md 过期，执行 codist.plan --write 刷新
- `E_REVIEW_RECORD_STALE` (F5, human=False): `{python} -m codist.review request --root {root} --type arch --artifact {artifact} --at {at} && {python} -m codist.review check --type arch --root {root} --json` — 上游 PRD/ARCH/里程碑发生真实切片变化，既有评审结论作废，须基于最新上游重评
- `E_RUN_DEBT_EXPIRED` (F6, human=False): `{python} -m codist.closure check --milestone {milestone} --root {root} --now {now} --json` — drawings/RUN-DEBT.json 到期，清债并复验里程碑收口

### 3.2 `CORRUPT_ENV`
- `E_ARCH_CLOCK_STRUCTURE`: `{python} -m codist.doctor --root {root}` — src/codist/clock.py 核准字节被篡改或存在同名遮蔽，恢复源码并经 doctor 复核
- `E_ARCH_LAYER_IMPORT_INPUT`: `{python} -m codist.doctor --root {root}` — Python 源码语法损坏或 arch/layers-allowlist.json 不可读
- `E_ARCH_MODULE_UNREADABLE`: `{python} -m codist.doctor --root {root}` — 工作区缺少可读 src/codist Python 模块
- `E_ARCH_PRD_REGISTRY`: `{python} -m codist.prd register prd/PRD-0001.md --root {root}` — prd/REGISTRY.json 缺失或损坏，须重建 PRD 索引
- `E_ARCH_SNAPSHOT_HASH`: `{python} -m codist.arch rebuild --root {root}` — 已注册 ARCH 快照被篡改，恢复原始字节后 arch rebuild
- `E_ARCH_SNAPSHOT_MISSING`: `{python} -m codist.arch rebuild --root {root}` — 已注册 ARCH 的磁盘快照缺失，恢复快照后 arch rebuild
- `E_DOCTOR_MISSING`: `{python} -m codist.doctor --root {root}` — 宿主环境缺少必需解释器、依赖包、布局或凭据
- `E_DRY_RUN_RUNNER_FAILED`: `{python} -m codist.doctor --root {root}` — 干跑隔离运行器异常退出
- `E_DRY_RUN_WROTE_REPO`: `{python} -m codist.doctor --root {root}` — 干跑隔离被破坏并污染仓库工作树
- `E_DSH_AUTH`: `{python} -m codist.doctor --root {root}` — DSH 通道凭据失效或未配置
- `E_DSH_CREATE_REJECTED`: `{python} -m codist.doctor --root {root}` — DSH 通道拒绝新建会话
- `E_DSH_PROMPT_REJECTED`: `{python} -m codist.doctor --root {root}` — DSH 通道拒绝投递提示词
- `E_DSH_UNREACHABLE`: `{python} -m codist.doctor --root {root}` — DSH 通道服务不可达
- `E_HEAD_MISMATCH`: `{python} -m codist.ledger recover --root {root}` — ledger/HEAD.json 与事件链尾不一致，经 ledger recover 重建 HEAD
- `E_INTERNAL`: `{python} -m codist.doctor --root {root}` — 运行期内部故障，须排查宿主环境后重试
- `E_LEDGER_BUSY`: `{python} -m codist.ledger verify --full --root {root}` — 另一写者持有账本锁，待锁释放后重试
- `E_LEDGER_MISSING`: `{python} -m codist.ledger recover --root {root}` — 账本目录或活跃事件段缺失
- `E_LEDGER_SCHEMA`: `{python} -m codist.ledger recover --root {root}` — 账本事件封套格式损坏，归档坏段后恢复
- `E_REGISTRY_ARTIFACT`: `{python} -m codist.drawing registry rebuild --root {root}` — drawings/<id>.rev<n>.json 产物损坏或缺失，恢复产物后重建索引
- `E_REGISTRY_DRIFT`: `{python} -m codist.drawing registry rebuild --root {root}` — drawings/REGISTRY.json 与账本事件漂移，经 drawing registry rebuild 重建
- `E_REGISTRY_MISMATCH`: `{python} -m codist.ledger recover --root {root} && {python} -m codist.drawing registry rebuild --root {root}` — registry、账本事件与磁盘产物三方不一致
- `E_REGISTRY_ORPHAN`: `{python} -m codist.drawing registry rebuild --root {root}` — drawings/REGISTRY.json 存在账本无对应事件的孤儿条目，核查后重建索引
- `E_RUBRIC_FACTS_UNREADABLE`: `{python} -m codist.arch rebuild --root {root}` — 被评审制品或历史注册快照在磁盘损坏不可读
- `E_SEGMENT_TAMPERED`: `{python} -m codist.ledger verify --full --root {root} && {python} -m codist.ledger recover --root {root}` — 账本段被篡改、哈希链断开或 seq 空洞，须恢复原始段并复验

### 3.3 `EDIT_CANDIDATE`（355 条，冻结于 `tests/fixtures/emitted-codes.json`）
包含其余只改当前提交候选输入即可解除的 `E_*` 校验码、11 条非阻塞 `W_*` 提示码以及无 CLI 的内部服务拒绝码（如 `submit.py` 的 `E_STAGE_SKIP`/`E_SUBMIT_*`），按「真实反例优先、不写假 remedy」原则归入此表。

## 4. 核心代码片段

### 4.1 AST 扫描器（`tests/gate_remedies.py` L1–L55）
```python
"""测试侧全码扫描与状态码解除表（M7B T5 / REQ-155 / AC-181 c5）。

按设计稿 §3 T5 与裁减决定，只放测试侧，不新增产品侧 ``remedy_registry`` 模块。
三分类与 ``tests/fixtures/emitted-codes.json``（``EDIT_CANDIDATE``）共同构成
``src/codist/*.py`` AST 扫描全集的不相交三划分。
"""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path
from typing import Any

from tests.support import ROOT

#: 匹配全仓产出码（宁多勿漏）；排除末尾带 ``_`` 的前缀字面量（如 review_rubric.py:322 的 ``"E_RUBRIC_"``）。
CODE_PATTERN = re.compile(r"^(?:(?:E|W)_[A-Z0-9_]+|BLOCK_[A-Z0-9_]+)\Z")
SRC_DIR = ROOT / "src" / "codist"
EMITTED_CODES_FIXTURE = ROOT / "tests" / "fixtures" / "emitted-codes.json"


def scan_emitted_codes(src_dir: Path | None = None) -> set[str]:
    """用 AST 遍历 ``src/codist/*.py`` 全部字符串常量（唯一权威，不以 KNOWN_REJECT_CODES 为全集）。"""
    base = SRC_DIR if src_dir is None else Path(src_dir)
    found: set[str] = set()
    for path in sorted(base.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and CODE_PATTERN.fullmatch(node.value)
                and not node.value.endswith("_")
            ):
                found.add(node.value)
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
    human_decision_only: bool = False,
```

### 4.2 `_render_remedy` 与 `_prove_transition`（`tests/test_gate_liveness.py`）
```python
def _render_remedy(table: dict[str, dict[str, Any]], code: str, params: dict[str, str]) -> list[list[str]]:
    """直接从分类表渲染真实 CLI argv 序列，确保声明的 remedy 与实跑命令严格一致、无假命令。"""
    return [[tok.format(**params) if ("{" in tok and tok != "{python}") else tok for tok in cmd] for cmd in table[code]["remedy"]]


def _run_cli(argv: list[str], *, cwd: Path | None = None) -> tuple[int, str, str]:
    """以真实子进程执行 ``{python} -m codist.<mod> ...`` CLI。"""
    resolved = [sys.executable if tok == "{python}" else tok for tok in argv]
    proc = subprocess.run(
        resolved,
        cwd=str(cwd or ROOT),
        env=_cli_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=45,
    )
    return proc.returncode, proc.stdout, proc.stderr


def _parse_json_codes(raw: str) -> set[str]:
    text = raw.strip()
...
        encoding="utf-8",
        newline="\n",
    )
    if placeholder_rev is not None:
        support.write_placeholder(
            root, kind="milestones", artifact_id="MILESTONES", revision=placeholder_rev,
            digest=content_hash(milestones.plan_document(draft)),
        )
    return path


def _prove_transition(
    case: unittest.TestCase,
    *,
    family: str,
    root: Path,
    expected_codes: set[str],
    probe: Callable[[], dict[str, set[str]]],
    steps: list[tuple[str, Callable[[], None] | list[str]]],
    blocked_points: dict[str, set[str]],
) -> dict[str, Any]:
    """通用跃迁证明器：断言 (a) 触发全覆盖 (b) CLI 退 0 (c) 活跃集单调不增且终态为空 (d) 零 override。"""
    before_overrides = _override_count(root)
    case.assertEqual(before_overrides, 0, f"{family} 初始账本不应含 operator.override")

    initial_map = probe()
    active = set(initial_map)
    for code, points in initial_map.items():
        blocked_points[code].update(points)

    case.assertTrue(
        expected_codes <= active,
        f"{family} 未真实触发全部声明码：expected={sorted(expected_codes)}, got={sorted(active)}",
    )
    history: list[list[str]] = [sorted(active)]
    executed_cmds: list[dict[str, Any]] = []

    for label, action in steps:
        if isinstance(action, list):
            rc, out, err = _run_cli(action)
            case.assertEqual(
                rc, 0, f"{family} remedy [{label}] exit={rc} != 0\nCMD: {action}\nSTDOUT:\n{out}\nSTDERR:\n{err}"
            )
            executed_cmds.append({"step": label, "argv": action, "exit": rc})
        else:
            action()
            executed_cmds.append({"step": label, "action": "setup_or_state_prep", "exit": 0})
        nxt = set(probe())
        case.assertTrue(
            nxt <= active,
            f"{family} 步骤 [{label}] 后活跃状态码集合增长：before={sorted(active)}, after={sorted(nxt)}",
        )
        active = nxt
```

### 4.3 F2 场景族样例（`tests/test_gate_liveness.py`）
```python
            for f in arch_impact.check_hold(root, "dispatch_request", drawing_id="DRW-0001", task="DRW-0001/T01", modules=["alpha"]):
                if f["code"] in STATE_GATES:
                    out[f["code"]].add("arch_impact.check_hold:dispatch_request")
            return out

        res = _prove_transition(
            case, family="F1", root=root, expected_codes=set(),
            probe=probe, steps=[], blocked_points=blocked_points,
        )
        # 额外确认 arch check 给的是非阻塞 W_ARCH_PRD_BEHIND_CLEAN
        rc_a, so_a, _ = _run_cli(["{python}", "-m", "codist.arch", "check", str(root / "arch" / "ARCH-0001.md"), "--root", str(root), "--json"])
        case.assertEqual(rc_a, 0, so_a)
        arch_data = json.loads(so_a)
        case.assertEqual([w["code"] for w in arch_data["warnings"]], ["W_ARCH_PRD_BEHIND_CLEAN"])
        return res


def _run_f2(case: unittest.TestCase, blocked_points: dict[str, set[str]]) -> dict[str, Any]:
    """F2：PRD 改已认领 REQ → 缺 impact@2 → 记录 → 冻结冲突派工 → align 修订 → 解除。"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        new_ac_cmd = "{python} -m unittest tests.test_alpha_v2.AlphaV2.test_new"
        env = align_fx._seed_two_pair_repo(root, new_ac_cmd=new_ac_cmd, accept_d1_t1=False)
        defenses_path = _write_defenses_file(root, env["base_pair"], env["head_pair"])
        align_drw = align_fx._add_task_to_drawing(
            env["d1"], env["p2"], env["pin_a5"],
            task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
            ac_cmd=new_ac_cmd, test_file="tests/test_alpha_v2.py",
            module="alpha", symbol="run_v2",
            retires=[{"kind": "absent_symbol", "path": "src/codist/alpha.py", "symbol": "old_fn"}],
            t1_ac_refs=["AC-04"],
        )
        support.write_placeholder(root, kind="drawing", artifact_id="DRW-0001", revision=2, digest=drawing_hash(align_drw))
        align_path = align_fx._write_candidate(root, align_drw)

        def probe() -> dict[str, set[str]]:
            out: dict[str, set[str]] = defaultdict(set)
            rc_c, so_c, _ = _run_cli([
                "{python}", "-m", "codist.impact_cone", "check",
                "--pair", "PRD-0001.rev2__ARCH-0001.rev5", "--root", str(root), "--json",
            ])
            if rc_c != 0:
                for c in _parse_json_codes(so_c):
                    if c in STATE_GATES:
                        out[c].add("codist.impact_cone check")
            for f in arch_impact.check_hold(
                root, "dispatch_request", drawing_id="DRW-0001", task="DRW-0001/T01", modules=["alpha"],
            ):
                if f["code"] in STATE_GATES:
                    out[f["code"]].add("arch_impact.check_hold:dispatch_request")
            return out

        def verify_unrelated_allowed_and_align_accepted() -> None:
            # 锥外图 DRW-0002 在 complete 态放行
            case.assertEqual(
                arch_impact.check_hold(root, "dispatch_request", drawing_id="DRW-0002", task="DRW-0002/T01", modules=["beta"]),
                [],
            )
            # 督导按正常流程受理 align 任务（非 operator.override）
            align_fx._accept_task(root, "DRW-0001", "T02")

        f2_params = {
            "root": str(root), "prd_rev": "2", "arch_rev": "5", "milestone": "M1",
            "summary": "F2 冲击锥记录", "rationale": "REQ-01 收紧对齐",
            "at": FIXED_AT, "defenses": str(defenses_path),
            "of_rev": "1", "align_drawing": str(align_path),
        }
        remedy_cmds = _render_remedy(STATE_GATES, "E_IMPACT_HOLD", f2_params)
        case.assertEqual(remedy_cmds[0], _render_remedy(STATE_GATES, "E_IMPACT_MISSING", f2_params)[0])
        case.assertEqual(remedy_cmds, _render_remedy(STATE_GATES, "E_ALIGNMENT_REQUIRED", f2_params))
        steps: list[tuple[str, Callable[[], None] | list[str]]] = [
            ("impact_cone record", remedy_cmds[0]),
            ("drawing amend --reason align", remedy_cmds[1]),
            ("accept align task (task.accepted)", verify_unrelated_allowed_and_align_accepted),
        ]
        return _prove_transition(
```

### 4.4 汇总断言与 `GateLiveness`（`tests/test_gate_liveness.py`）
```python
    }


def run_liveness_report(case: unittest.TestCase) -> dict[str, Any]:
    """执行完整全码扫描、三分类核验与 F1–F9 跃迁证明，返回可复核结构化报告。"""
    scanned = scan_emitted_codes()
    state_set = set(STATE_GATES)
    corrupt_set = set(CORRUPT_ENV)
    edit_list = load_edit_candidate()
    edit_set = set(edit_list)

    # 1) AST 全码扫描不以 KNOWN_REJECT_CODES 为全集
    case.assertIn("E_ARCH_PRD_NOT_LATEST", scanned)
    case.assertNotIn("E_ARCH_PRD_NOT_LATEST", code_registry.KNOWN_REJECT_CODES)
    case.assertTrue(any(c.startswith("BLOCK_") for c in scanned))

    # 2) 三分类严格互斥且并集等于 AST 扫描全集（纯集合运算，不写死数字）
    case.assertEqual(edit_list, sorted(edit_set), f"{EMITTED_CODES_FIXTURE.name} 必须严格排序且无重复")
    case.assertTrue(state_set.isdisjoint(corrupt_set), f"STATE_GATES 与 CORRUPT_ENV 重叠：{sorted(state_set & corrupt_set)}")
    case.assertTrue(state_set.isdisjoint(edit_set), f"STATE_GATES 与 EDIT_CANDIDATE 重叠：{sorted(state_set & edit_set)}")
    case.assertTrue(corrupt_set.isdisjoint(edit_set), f"CORRUPT_ENV 与 EDIT_CANDIDATE 重叠：{sorted(corrupt_set & edit_set)}")
    union = state_set | corrupt_set | edit_set
    case.assertEqual(
        scanned,
        union,
        f"未分类码：{sorted(scanned - union)}；多余码：{sorted(union - scanned)}",
    )

    # 校验分类表条目形状
    for code, meta in STATE_GATES.items():
        case.assertIsInstance(meta.get("scenario"), str)
        case.assertTrue(meta["scenario"].strip(), code)
        case.assertIsInstance(meta.get("human_decision_only"), bool, code)
        if code.startswith("BLOCK_"):
            case.assertTrue(meta["human_decision_only"], f"{code} 必须标 human_decision_only=True")
        remedy = meta.get("remedy")
        case.assertIsInstance(remedy, list, code)
        case.assertTrue(remedy and all(isinstance(cmd, list) and cmd for cmd in remedy), code)
    for code, meta in CORRUPT_ENV.items():
        remedy = meta.get("remedy")
        case.assertIsInstance(remedy, list, code)
        case.assertTrue(remedy and all(isinstance(cmd, list) and cmd for cmd in remedy), code)

    # 3) F1–F9 可执行跃迁证明
    blocked_points: dict[str, set[str]] = defaultdict(set)
    families = [
        _run_f1(case, blocked_points),
        _run_f2(case, blocked_points),
        _run_f3(case, blocked_points),
        _run_f4(case, blocked_points),
        _run_f5(case, blocked_points),
        _run_f6(case, blocked_points),
        _run_f7(case, blocked_points),
        _run_f8(case, blocked_points),
        _run_f9(case, blocked_points),
    ]

    # 4) 覆盖断言：每个非 human_decision_only 的 STATE_GATES 码至少被其声明的场景族真实触发并有运行生成的 blocked_points
    by_family = {f["family"]: set(f["triggered"]) for f in families}
    expected_exec = {c for c, m in STATE_GATES.items() if not m["human_decision_only"]}
    triggered_exec = set(blocked_points) & expected_exec
    case.assertEqual(
        triggered_exec,
        expected_exec,
        f"以下非 human_decision_only 状态码未被任何场景族真实触发：{sorted(expected_exec - triggered_exec)}",
    )
    for code in sorted(expected_exec):
        case.assertTrue(blocked_points[code], f"{code} 缺少运行时记录的 blocked_points")
        declared_fam = STATE_GATES[code]["scenario"]
        case.assertIn(
            code,
            by_family.get(declared_fam, set()),
            f"{code} 声明归属场景族 {declared_fam}，但该族未真实触发它（实际：{sorted(by_family.get(declared_fam, set()))}）",
        )

    return {
        "counts": {
            "scanned": len(scanned),
            "state_gates": len(state_set),
            "state_gates_human_only": sum(1 for m in STATE_GATES.values() if m["human_decision_only"]),
            "state_gates_executable": len(expected_exec),
            "corrupt_env": len(corrupt_set),
            "edit_candidate": len(edit_set),
        },
        "blocked_points": {k: sorted(v) for k, v in sorted(blocked_points.items())},
        "families": families,
    }


class GateLiveness(unittest.TestCase):
    """AC-181/c5：全码 AST 扫描、三分类冻结与 F1–F9 零 override 跃迁证明。"""

    def test_c5(self) -> None:
        report = run_liveness_report(self)
        self.assertEqual(sum(f["override_count"] for f in report["families"]), 0)

    def test_scanner_catches_unclassified_fake_code(self) -> None:
        """终验抽检回归：临时注入未分类 finding('E_FAKE', ...) 或条件表达式码必被扫描捕获且破坏三分类。"""
        with tempfile.TemporaryDirectory() as tmp:
            fake_src = Path(tmp) / "fake_mod.py"
            fake_src.write_text(
                'def probe(flag):\n'
                '    c = "E_FAKE_COND" if flag else "W_FAKE_WARN"\n'
                '    return finding("E_FAKE", "/x", c), "BLOCK_FAKE_CAP", "E_RUBRIC_"\n',
                encoding="utf-8",
                newline="\n",
            )
            scanned = scan_emitted_codes(Path(tmp))
            self.assertEqual(scanned, {"E_FAKE", "E_FAKE_COND", "W_FAKE_WARN", "BLOCK_FAKE_CAP"})
            classified = set(STATE_GATES) | set(CORRUPT_ENV) | set(load_edit_candidate())
            self.assertTrue(scanned - classified, "注入未分类码必须与三分类并集产生非空差集")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
```

### 4.5 六处 AC 收紧实证关键段（`tests/test_six_ac_tightening_e2e.py`）
```python
            "AC-70": "真正空账本（无历史事件）任一入口一律 E_LEDGER_MISSING，不得报 E_SEGMENT_TAMPERED",
            "AC-81": "语义等价但写法不同的命令必须声明并过解析门与运行器白名单、账本记录替换、收口列条数",
            "AC-111": "每个技术选型必须写复用判定（标准库/开源/框架/自研）与理由，缺即拒",
        }
        p2 = copy.deepcopy(base["p1"])
        p2["revision"] = 2
        for ac in p2["acceptance"]:
            aid = ac["ac_id"]
            if aid in tight_criteria:
                ac["criterion"] = tight_criteria[aid]
                ac["verify"] = {"kind": "command", "cmd": tight_cmds[aid], "expect_exit": 0}
        h2 = align_fx._register_prd(root, p2)
        pin_p2 = {"id": "PRD-0001", "rev": 2, "hash": h2}

        a2 = copy.deepcopy(base["a1"])
        a2["revision"] = 5
        a2["prd"] = pin_p2
        inst_a2 = support.append_arch(root, a2)
        pin_a2 = {"arch_id": "ARCH-0001", "revision": 5, "hash": inst_a2["digest"]}
        bp = {"prd_id": "PRD-0001", "prd_rev": 1, "arch_id": "ARCH-0001", "arch_rev": 4}
        hp = {"prd_id": "PRD-0001", "prd_rev": 2, "arch_id": "ARCH-0001", "arch_rev": 5}

        # 2) 未落 impact@2 前，四点位返回 E_IMPACT_HOLD（W-24 负例）
        pre_hold = arch_impact.check_hold(
            root, "dispatch_request", drawing_id="DRW-0001", task="DRW-0001/T01", modules=["mod_ledger"],
        )
        case.assertIn("E_IMPACT_HOLD", [f["code"] for f in pre_hold])

        # 3) 真实 CLI 落合规 impact@2，验证冲击锥精准覆盖 6 条 AC 与 4 张老图、不波及 DRW-0099
        rec = _record_v2_cli(root, bp, hp, milestones_arg="M1,M2")
        cone = rec["cone"]
        case.assertEqual(cone["status"], "complete")
        case.assertEqual(set(cone["first_order"]["acs"]), set(SIX_ACS))
        case.assertEqual(cone["first_order"]["drawings"], ["DRW-0001", "DRW-0002", "DRW-0005", "DRW-0014"])
        case.assertNotIn("DRW-0099", cone["first_order"]["drawings"])
        case.assertNotIn("DRW-0099", cone["second_order"]["drawings"])
        rc_ic1, so_ic1, se_ic1 = _run_cli([
            "{python}", "-m", "codist.impact_cone", "check", "--pair", "PRD-0001.rev2__ARCH-0001.rev5", "--root", str(root),
        ])
        case.assertEqual(rc_ic1, 0, f"{so_ic1}\n{se_ic1}")

        # 4) 已收口老图不追溯：DRW-0099 切片等价且派工/校验均绿；四张历史老图 rev1 自检仍绿；但锥内老图常规派工被冻结
        verdict_99 = slice_digest.verify_upstream_pin("prd", base["p1"], p2, slice_digest.drawing_prd_subscription(base["d99"]))
        case.assertTrue(verdict_99.equivalent, f"无关已收口图 DRW-0099 应切片等价：{verdict_99}")
        rc_scan, so_scan, se_scan = _run_cli(["{python}", "-m", "codist.prd_revision", "scan", "--root", str(root), "--json"])
        scan_data = json.loads(so_scan) if so_scan.strip() else {}
        case.assertNotIn("DRW-0099", scan_data.get("stale_drawings") or [], f"已收口无关图 DRW-0099 不应判 stale：{so_scan}\n{se_scan}")
        case.assertEqual(
            arch_impact.check_hold(root, "dispatch_request", drawing_id="DRW-0099", task="DRW-0099/T01", modules=["mod_unrelated"]),
            [],
        )
        for old_did in ("DRW-0001", "DRW-0002", "DRW-0005", "DRW-0014", "DRW-0099"):
            rc_old, so_old, se_old = _run_cli([
                "{python}", "-m", "codist.drawing", "check", "--stage", "list",
                str(root / "drawings" / f"{old_did}.md"), "--root", str(root),
            ])
            case.assertEqual(rc_old, 0, f"已收口老图 {old_did} 不应被 PRD rev2 追溯打红:\n{so_old}\n{se_old}")
        blocked_d1 = arch_impact.check_hold(
            root, "dispatch_request", drawing_id="DRW-0001", task="DRW-0001/T01", modules=["mod_ledger"],
        )
        case.assertIn("E_ALIGNMENT_REQUIRED", [f["code"] for f in blocked_d1])

        # 5) 四张老图走 drawing amend --reason align（注册时新测试尚未落盘，默认严格门不需 --no-strict）
        #    DRW-0002 同时认领 AC-08 与 AC-69；其余三张各自认领对应 AC
        align_specs = [
            (base["d1"], "DRW-0001", ["REQ-54"], ["AC-70"], tight_cmds["AC-70"], "tests/test_tight_ac70.py", "mod_ledger", "run_v2",
             [{"kind": "absent_symbol", "path": "src/codist/mod_ledger.py", "symbol": "legacy_empty_ledger_rebuild"}], ["AC-71"]),
            (base["d2"], "DRW-0002", ["REQ-05", "REQ-53"], ["AC-08", "AC-69"], tight_cmds["AC-08"], "tests/test_tight_ac08.py", "mod_doctor", "run_v2",
             [
                 {"kind": "absent_symbol", "path": "src/codist/mod_doctor.py", "symbol": "legacy_require_layout"},
# ...
            "import unittest\nfrom codist import mod_ledger\n"
            "class TightAC70(unittest.TestCase):\n"
            "    def test_empty_ledger_missing(self):\n"
            "        code = mod_ledger.check_empty_ledger(False)\n"
            "        self.assertEqual(code, 'E_LEDGER_MISSING')\n"
            "        self.assertNotEqual(code, 'E_SEGMENT_TAMPERED')\n",
        )
        _write_test(
            root, "test_tight_ac81.py",
            "import unittest\nfrom codist import mod_trace\n"
            "class TightAC81(unittest.TestCase):\n"
            "    def test_command_substitution_declared(self):\n"
            "        self.assertEqual(mod_trace.check_subst(False, 'unittest'), 'unexecuted')\n"
            "        self.assertEqual(mod_trace.check_subst(True, 'pytest'), 'rejected')\n"
            "        self.assertEqual(mod_trace.check_subst(True, 'unittest'), 'recorded')\n",
        )
        _write_test(
            root, "test_tight_ac111.py",
            "import unittest\nfrom codist import mod_archsel\n"
            "class TightAC111(unittest.TestCase):\n"
            "    def test_reuse_verdict_required(self):\n"
            "        self.assertTrue(mod_archsel.validate_selection({'reuse': 'stdlib', 'reason': '内置足够'}))\n"
            "        self.assertFalse(mod_archsel.validate_selection({'reuse': 'unknown', 'reason': '坏闭集'}))\n"
            "        self.assertFalse(mod_archsel.validate_selection({'reuse': 'oss', 'reason': ''}))\n",
        )

        # 8) 验证对齐集合已清零、impact@2 哈希在改源码+注册新图+修订四图后仍 0、M1 与 M2 收口全绿、零 override
        events = Ledger(root).verified_events()
        latest_docs = {}
        pinned_docs = {}
        for did in ("DRW-0001", "DRW-0002", "DRW-0005", "DRW-0014"):
            latest_docs[did] = json.loads((root / "drawings" / f"{did}.rev2.json").read_text(encoding="utf-8"))
            pinned_docs[did] = json.loads((root / "drawings" / f"{did}.rev1.json").read_text(encoding="utf-8"))
        pend = alignment.pending(cone, events, latest_docs, pinned_drawings=pinned_docs)
        case.assertTrue(alignment.is_cleared(cone, pend), f"待对齐集合未清零：{pend}")

        rc_ic2, so_ic2, se_ic2 = _run_cli([
            "{python}", "-m", "codist.impact_cone", "check", "--pair", "PRD-0001.rev2__ARCH-0001.rev5", "--root", str(root),
        ])
        case.assertEqual(rc_ic2, 0, f"施工改源码+注册新图后 impact_cone check 应仍为 0:\n{so_ic2}\n{se_ic2}")

        for ms in ("M1", "M2"):
            rc_chk, so_chk, se_chk = _run_cli([
                "{python}", "-m", "codist.closure", "check", "--milestone", ms, "--root", str(root), "--now", FIXED_AT, "--json",
            ])
            case.assertEqual(rc_chk, 0, f"{ms} closure check failed ({rc_chk}):\n{so_chk}\n{se_chk}")
            chk_data = json.loads(so_chk)
            case.assertTrue(chk_data["ok"])
            case.assertEqual(chk_data["gaps"], [])
            rc_cf, so_cf, se_cf = _run_cli([
                "{python}", "-m", "codist.closure", "confirm", "--milestone", ms, "--root", str(root), "--now", FIXED_AT, "--json",
            ])
            case.assertEqual(rc_cf, 0, f"{ms} closure confirm failed ({rc_cf}):\n{so_cf}\n{se_cf}")
            cf_data = json.loads(so_cf)
            case.assertTrue(cf_data["ok"] and cf_data["closed"])

        overrides = _override_count(root)
        case.assertEqual(overrides, 0)
        return {
            "six_acs": list(SIX_ACS),
            "cone_status": cone["status"],
            "cone_first_order_drawings": cone["first_order"]["drawings"],
            "unrelated_drawing": "DRW-0099",
            "new_drawing_for_ac48": "DRW-0015",
            "aligned_drawings": pend["aligned_drawings"],
            "m1_closed": True,
            "m2_closed": True,
            "override_count": overrides,
        }


class SixAcTighteningE2E(unittest.TestCase):
    """AC-181/c6：六处 AC 收紧（AC-08/48/69/70/81/111）在隔离根完成闭环实证。"""

    def test_c6(self) -> None:
        result = run_six_ac_e2e(self)
        self.assertEqual(result["six_acs"], list(SIX_ACS))
        self.assertEqual(result["override_count"], 0)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
```

## 5. 评审核对项
1. AST 全码扫描是否覆盖 `src/codist/*.py` 全部字符串常量（含条件表达式与 `finding()` 实参），排除尾下划线前缀（`review_rubric.py:322` 的 `"E_RUBRIC_"`）是否合理无漏码？
2. 三分类是否互斥、并集等于扫描全集、语义合理、无假 remedy？
3. 跃迁证明是否真实执行 `_render_remedy` 渲染出的 CLI 并验证单调不增、终态为空、零 `operator.override`？
4. 六处 AC 收紧（AC-08/48/69/70/81/111）是否覆盖升版收紧 → 已收口老图不追溯 → `align`/`retires[]`（及 AC-48 新图）→ `closure confirm` 全绿？
