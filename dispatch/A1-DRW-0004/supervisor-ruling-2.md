# 督导裁决二（A①-7 / DRW-0004 rev6）— 生产实现的事后授权与两条卫生项

我核了工作区：本轮实际改了 `closure.py`、`closure_model.py`、`dispatch.py`、`drawing.py`、
`ownership.py`、`scope_drift.py` 与 4 个测试文件（合计约 1000 行），这超出原合同第 1 条白名单。
评审 r6 已认可「实现可关闭 / 实现已修正」，所以我不要求回退，但**补授权与条件**。

## 1. 授权范围（仅此清单，清单外一律不许动）

`src/codist/closure.py`、`closure_model.py`、`dispatch.py`、`drawing.py`、`ownership.py`、
`scope_drift.py`；`tests/test_drawing_lifecycle.py`、`test_event_payload_shapes.py`、
`test_expect_code.py`、`test_owner_handover.py`。

条件：

1. **每个改过的生产文件都必须进本图某个任务的 `deliverables`**：`name` = 文件路径、
   `shape` 写清改了什么、`req_refs` 回指真实 REQ（AC-92/93/94 与 REQ-39/73/74/75 里对得上的那条）。
   改了什么就声明什么，**不许声明了却没改，也不许改了却没声明**。
2. 测试只许**加**，不许改弱既有断言、不许删 case、不许改期望值迁就实现。
3. 不新增拒绝码（复用既有 `E_*`）；不改事件闭集与账本语义。

## 2. 两条卫生项（必须处理）

1. **撤掉 `tests/test_owner_handover.py` 里的条件分支 hack**（`if "DRW-0004" not in ...` 那段）：
   那是为了让「未注册的草稿」在套件里过关而改的测试，属于伪造绿灯。恢复原样后，
   注册前套件**本来就该失败**（`test_registered_drawings_stay_clean`、OWNERS/entry-ref/impact 一类）。
   你的证据里**如实列出这些预期失败**并说明「注册后由督导复跑」，不要用改测试来消掉它们。
2. **`docs/PROGRESS.md` 不许你改**（那是 `plan --write` 的产物）。若你的干跑命令写到了它，
   在报告里写明是哪一条命令、把它恢复原内容（照 git HEAD 版本手写回去，不许 git），
   后续干跑一律加 `--root <副本>` 或 `--check`。

## 3. r6 剩下的那一条

F-12 只剩消费者回归证据：补 `scope_drift.check` 上的 archive-only / 损坏账本 / 未完成移交反例，
断言 `E_OWNER_DUPLICATE`（或实际码，按源码为准），并给正常移交对照。补完再跑一轮评审。

## 4. 报告里必须新增的一节

「生产改动清单」：逐文件一行 = 路径 / 改了什么 / 对应 REQ / 由哪条 finding 或 AC 驱动 /
哪条测试或探针证明它。**这一节缺任何一行，我不验收。**

## 5. 不变的禁止项

不注册、不 Git、真仓库不跑 `--stage full`、不碰 `ledger/`、`prd/`、`arch/`、其它图纸、
`reviews/P2-DEBT.json`；评审记录落盘后不再改图纸与干跑记录。
