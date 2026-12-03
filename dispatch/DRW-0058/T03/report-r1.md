STATUS: done

# DRW-0058/T03 交付收据：跨派发 delta 前报选择与连续性校验（REQ-202 / AC-228）

## 1. 改动文件与行号

| 文件 | 变更 | 关键行号 | 说明 |
| --- | --- | --- | --- |
| `src/codist/cross_dispatch_prior.py` | 新建 | L1-L388 | service 层单一权威：只读扫描同任务已验证派发历史与 `reviews/*.json` 正式报告，按 `(dispatch_seq, round)` 确定性裁定最近报告，校验同派发/跨派发轮次连续性、显式更早报告（`E_FIELD_OUT_OF_RANGE`）、跳过中间轮次（`E_REVIEW_RECORD_STALE`）、同轮冲突与候选一致性。 |
| `src/codist/dispatch.py` | 修改 | L26, L754-L756 | 导入 `cross_dispatch_prior` 并暴露薄入口 `select_cross_dispatch_prior`，将 `PriorError` 映射为 `DispatchError`（不改派发事件形状与 `request()`/`once()` 行为）。 |
| `src/codist/submit.py` | 修改 | L11, L698-L700, L721 | 导入 `cross_dispatch_prior`，暴露薄入口 `verify_cross_dispatch_prior` 并在 `accept_code` 代码受理路径薄调用，保持 code 三栏、`exits[]` 与返回语义不变。 |
| `tests/test_m10_cross_dispatch.py` | 新建 | L1-L407 | 离线测试类 `CrossDispatch`：覆盖 C-06/C-07/C-08 与无前报、跨任务/跨图纸隔离、未验证/半截/损坏账本、同轮重复冲突、中间无报告派发及报告字节/sha256 不变断言。 |

未触碰任何禁区路径（`review*.py`、`supervisor_*.py`、`closure*.py`、`gate_pairing*`、`ledger_store.py`、`evidence_waiver.py`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`prd/**`），未 commit，未自发评审。

## 2. 接口签名

- `codist.cross_dispatch_prior`:
  - `class PriorError(ValueError): def __init__(self, code: str, path: str, detail: str) -> None`
  - `def select_prior(root: str | Path, task: str, *, dispatch_id: str | None = None, artifact: str | None = None, prior_review: str | None = None, prior: Mapping[str, Any] | None = None, round_number: int | None = None, events: Sequence[Mapping[str, Any]] | None = None) -> dict[str, Any] | None`
  - `def verify_prior_continuity(root: str | Path, task: str, *, dispatch_id: str, artifact: str | None = None, submission: Mapping[str, Any] | None = None, report: Mapping[str, Any] | None = None, prior_review: str | None = None, prior: Mapping[str, Any] | None = None, events: Sequence[Mapping[str, Any]] | None = None) -> dict[str, Any] | None`
  - 返回绑定摘要（无前报时为 `None`）：`{"path": str, "report_sha256": str, "answer_sha256": str, "dispatch_id": str, "round": int}`。
- `codist.dispatch`:
  - `def select_cross_dispatch_prior(root: str | Path, task: str, **kwargs: Any) -> dict[str, Any] | None`
- `codist.submit`:
  - `def verify_cross_dispatch_prior(root: str | Path, task: str, **kwargs: Any) -> dict[str, Any] | None`
  - `accept_code(...)` 在 `_check_receipt_report` 后调用 `verify_cross_dispatch_prior(root, task, dispatch_id=request["payload"]["dispatch_id"], submission=submission, report=report, events=events, artifact=artifact[0])`。

## 3. 行数统计（实测 / 上限）

按 `len(Path(p).read_text('utf-8').splitlines())` 实测：

| 文件 | 基线 | 实测行数 | 上限 | 净变化 | 结论 |
| --- | ---: | ---: | ---: | ---: | --- |
| `src/codist/cross_dispatch_prior.py` | 0 | 388 | ≤400 | +388 | 达标（最大函数 57 行 ≤150，最大类成员 7 ≤24） |
| `src/codist/dispatch.py` | 791 | 796 | ≤799 | +5（≤+8） | 达标 |
| `src/codist/submit.py` | 719 | 725 | ≤726 | +6（≤+7） | 达标 |
| `tests/test_m10_cross_dispatch.py` | 0 | 407 | — | +407 | 离线测试 |

## 4. 验证命令与结果

| 命令 | 退出码 | 用例数 / 结果 |
| --- | ---: | --- |
| `python -X utf8 -m unittest -v tests.test_m10_cross_dispatch` | 0 | 8/8 OK（含 `test_accept_latest_persisted_same_task_report`、`test_reject_explicit_older_report`、`test_reject_skipped_intermediate_round` 及 5 条边界回归） |
| `python -X utf8 -m unittest tests.test_m10_cross_dispatch.CrossDispatch.test_accept_latest_persisted_same_task_report tests.test_m10_cross_dispatch.CrossDispatch.test_reject_explicit_older_report tests.test_m10_cross_dispatch.CrossDispatch.test_reject_skipped_intermediate_round` | 0 | 3/3 OK（C-06 / C-07 / C-08 精确命名用例） |
| `python -X utf8 -m unittest tests.test_dispatch_events tests.test_submit_review_report` | 0 | 53/53 OK（既有回归全绿） |
| `python -X utf8 -m unittest tests.test_code_bundle tests.test_m10_gate_consistency` | 0 | 10/10 OK（`accept_code` 关联既有回归全绿） |
| `git diff --check -- src/codist/cross_dispatch_prior.py src/codist/dispatch.py src/codist/submit.py tests/test_m10_cross_dispatch.py` | 0 | 无空白/行尾格式问题 |
| `python -X utf8 -m codist.arch check arch/ARCH-0001.md` | 1 | 红项见下节；`cross_dispatch_prior` 仅产出预期施工期告警 `W_ARCH_PLANNED_MATERIALIZED`，无越层/循环依赖报错 |

### `arch check` 红项如实抄录

- **DRW-0058/T04 遗留（非本任务写集，ARCH rev70 待登记）**：
  - `E_ARCH_MODULE_UNMAPPED /modules: src/codist/closure_red_receipt.py 未映射为 existing`
  - `E_ARCH_MODULE_UNMAPPED /modules: src/codist/gate_pairing_core.py 未映射为 existing`
  - `E_ARCH_LAYER_IMPORT_INPUT` ×14（全部指向未归层的 `closure_red_receipt` 与 `gate_pairing_core`）
- **本任务写集相关项（需督导后续补录账本额度与转正）**：
  - `E_ARCH_RATCHET_GROWTH /ratchet/src/codist/dispatch.py: src/codist/dispatch.py 从 791 增到 796，无足额增长审批`（本任务预算为 791→≤799，实测 +5；当前账本仅预分配了 `submit.py` 712→726，未为 `dispatch.py` 写入 `ratchet.allocated`，本任务依规不动 `ledger/` 与 `arch/`）
  - 告警（非红项）：`W_ARCH_PLANNED_MATERIALIZED /modules: src/codist/cross_dispatch_prior.py 已落盘但 ARCH 仍标 planned`

## 5. 未覆盖边界与理由

1. **`codist.review` CLI `--prior-review` 跨派发直接透传**：`src/codist/review*.py` 属于并行图 DRW-0056 写集并在本任务 `forbidden` 列表内，当前未修改 `review.py` / `review_lenses.py` / `review_report.py`；按 `drawings/DRW-0058.md` T03 设计，待 DRW-0056 落盘后由同里程碑后续薄接线任务把 `review.py` CLI 接到 `cross_dispatch_prior.select_prior`。
2. **`supervisor_*.py` 自动派发时自动写入 `cross_dispatch_prior`**：`src/codist/supervisor_*.py` 同样在 `forbidden` 列表内，待并行督导图合入后经 `dispatch.select_cross_dispatch_prior` 薄接入。
3. **非 `code` 类型报告（`prd`/`arch`/`milestones`/`drawing`）**：REQ-202 / AC-228 仅约束代码任务受审束（`dispatch/<DRW>/<T>/code-bundle.json`）的跨派发 delta 前报，非代码报告不在本模块范围内且会被扫描器安全跳过。
