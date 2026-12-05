<!-- preflight: task=DRW-0025/T04 drawing=DRW-0025 stage=build write=src/codist/supervisor_queue.py,src/codist/supervisor.py,tests/test_supervisor_queue.py,src/codist/codes.py,docs/DRAWING-CODES.md,tests/test_gate_decoupling.py,tests/fixtures/emitted-codes.json -->

# 裁定 R2（T04）：错误码增量的算法这样拆，自评审改由督导侧发起

## 1. `E_DEPENDS_CYCLE` 的增量口径（你的判断对了一半，按下面做）

事实：`E_DEPENDS_CYCLE` **早就写在 `docs/DRAWING-CODES.md`**（所以在「全仓并集」里），但直到本轮才进
`codes.OTHER_CODES`（所以在「OTHER_CODES 增量」里）。两者不是同一把尺子，混用就必然差 1。

按这个口径改 **`tests/test_gate_decoupling.py`**，**只动这三处**：

1. `M9_SUPERVISOR_CODES` **恢复成 T01 的 5 个**（把 `E_DEPENDS_CYCLE` 从里面拿掉）；
2. 新增一个显式常量（建议 `M9_PRE_DOCUMENTED_CODES = frozenset({"E_DEPENDS_CYCLE"})`），
   注释写清：「该码在 DRAWING-CODES 里早有，但 codes.OTHER_CODES 本轮才登记；
   它不计入『全仓并集新增』，但要从 OTHER_CODES 的存量比对里扣除」；
3. 第 877 行那种「从 `OTHER_CODES` 扣增量集合再与冻结基线比」的地方，**同时**扣掉
   `M9_PRE_DOCUMENTED_CODES`；第 874 行「全仓并集新增」的求和**不要**加它。

**不许**改任何断言表达式、不许改 `PRE_T1_*` 与其它冻结值、不许动摘要/哈希类断言。

## 2. 阶段委派与队列耗尽两步要真的走通，不能只验分流

`run/00-codes.out` 之外，把 T04 第 4、5 步做完整：

- 第 4 步：**有**范围匹配的阶段委派时，从已注册 PRD 自动推进到施工（断言目标 stage 真的变了，
  不只是「不阻塞」）；**缺**委派时停在 `BLOCK_CONFIRM_REQUIRED`（断言码与状态）。
- 第 5 步：pending 为空且**覆盖**当前里程碑全部 REQ → 断言进 `stage=close` 且**生成 L4 并唤醒收口**；
  **未覆全** → 断言不进 `stage=close`（只是停机待命）。两边都要有，缺一边就是没做完。

## 3. 「2 项配置写入因权限失败」

把这两项的**真实输出**落 `run/01-config-write-perm.out`，并判定是**环境权限**（沙箱里不可写宿主目录）
还是**代码缺陷**。若属环境，在 `report.md` 写明「与本任务无关，原因是 X」；若是缺陷，修。

## 4. 自评审改由督导发起，你不用起 codex

codex worker 里再起 `codex exec` 会被嵌套沙箱拒绝（你已撞到）。所以本轮**跳过自评审**，
`report.md` 里写一行：`自评审：由督导侧独立发起（scripts/review.py，gpt-6.2-astra，read-only）`。
其余收口材料照常：`run/02..07`、`07-targeted.out`、`08-arch-check.out`、`report.md`（`STATUS: done`）。

## 验收

```
py -X utf8 -m unittest tests.test_gate_decoupling tests.test_codes_have_fix tests.test_drawing_codes_have_fix
py -X utf8 -m unittest tests.test_supervisor_queue tests.test_supervisor_loop tests.test_supervisor_budget
py -X utf8 -m codist.arch check arch/ARCH-0001.md
```
三条 `exit=0`（arch check 允许 `W_ARCH_PLANNED_MATERIALIZED`：`supervisor_queue` 还没转正）。
