STATUS: blocked

# DRW-0030/T03 施工阻断报告：`propose(repair)`（Dispatch `D-95ea550a93ce4a7992ce41e259e5589b` / Run `10b9fa8c6ffb42e48d79103b86caab40`）

## 1. 结论

- **提案类型**：`propose(repair)`（已写 `run/workers/10b9fa8c6ffb42e48d79103b86caab40/terminal.json`，`terminal_state = "propose_pending"`）。
- **本轮改动**：**零改动**源码、测试、基线与任何禁写文件；未改账本、未改图纸、未发评审、未写 Git。
- **核心原因**：上一轮（`D-1a28bfa3351b46f59b5d2355d80d5c41`）报出的 3 条硬阻断中，**仅「工作树 44 个未提交脏文件」一条已清理**（`ba822814`）；其余 **2 条契约/上游硬阻断仍未解决**，按硬规矩 worker 不得越权造未声明模块或跳过已注册契约强跑。

---

## 2. 阻塞明细（卡在哪个对象的哪条规则）

| # | 对象 | 卡住的规则 | 本轮现场复核事实 |
|---|---|---|---|
| 1 | `DRW-0030/T03` ↔ `DRW-0030/T01` | `prerequisite: ["task_accepted(T01)"]`、`depends_on: ["T01", "DRW-0025/T05"]`、`D-01/D-02/EP-05 consumes: supervisor_lease#LeaseStore, supervisor#SupervisorLeaseGuard`、`steps[1]/[2]` 租约校验、`declarations.created` 写集边界 | 账本中 `DRW-0030` 尚无任何 `task.accepted` 事件（`T01` 未做）；`src/codist/supervisor_lease.py` **不存在**；`src/codist/supervisor.py`（398/400 行）内**无 `SupervisorLeaseGuard`**；`tests/test_supervisor_handover.py` **不存在**（guidance §1.4 要求的交接/租约回归用例亦无从运行）。worker 既不能跳过图纸硬要求的租约鉴权，也不能越出 `T03.declarations.created` 私造 `T01` 模块与符号。 |
| 2 | `drawings/DRW-0030.md`（rev2） | `codist.next --preflight` 的 `upstream_pin` 门禁与 `review_checks._check_pins` 的 `E_REVIEW_RECORD_STALE`（AC-154/c2） | `DRW-0030` rev2 钉住 `PRD-0001 rev 40` 与 `ARCH-0001 rev 42`，而账本当前已注册 `PRD-0001 rev 43` 与 `ARCH-0001 rev 47`：① `py -X utf8 -m codist.next --preflight --json` 报 3 条 `upstream_pin` 阻断（`ARCH`、`PRD`、`里程碑→PRD`）；② `review_checks._check_pins` 实测 `ARCH-0001 rev42 → rev47` **切片不等价**（`slice_changed`，`changed=('target_state',)`），直接报阻断项 `E_REVIEW_RECORD_STALE`。`drawings/**` 在禁写集内，worker 无法升图。 |

---

## 3. 可执行的下一步（请督导/操作员裁定）

1. **先升版 `DRW-0030` 至 `rev3`**（走完三步清单：`drawing amend` → 候选稿搬正本 `drawings/DRW-0030.md` → 以当前时刻补 `drawing.activated` 与 `task.activated`）：
   - 将上游 pin 对齐现行已注册事实：`PRD-0001 rev 43`（`72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181`）与 `ARCH-0001 rev 47`（`68f57278cd69a580ef2f7a9e4f8d4ee08c92566a74f4848c07a6b7f2cc5dbd34`），消除 `E_REVIEW_RECORD_STALE` 与 `upstream_pin` 阻断。
2. **解开 `T01 → T03` 依赖（二选一）**：
   - **方案 A1（推荐）**：先激活并验收 `DRW-0030/T01`（落 `src/codist/supervisor_lease.py`、`SupervisorLeaseGuard` 与 `tests/test_supervisor_handover.py`），再派 `T03`。
   - **方案 A2（若坚持插队先做 `T03`）**：在 `DRW-0030` rev3 中正式解除 `T03` 对 `T01` 的前置依赖（移除 `prerequisite` 中的 `task_accepted(T01)`、`depends_on` 中的 `T01`、`D-01/D-02/EP-05` 的 `supervisor_lease#LeaseStore` / `supervisor#SupervisorLeaseGuard` 强消费与 `steps[1]/[2]` 硬租约校验，改留可注入守卫协议并由 `T01`/`T04` 补接线），然后再重派 `T03`。
