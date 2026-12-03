# DRW-0056/T02 · R39 施工合同（收尾：材料预检 + 两处夹具重绑 + 断言修订）

本班职责：把 `tests.test_doc_review_run` 从 4 红清到 **0 红**，然后做一次本轮自评审。
图纸：`DRW-0056` rev4。仓库根：`F:\codist`。

**先读**：`dispatch/DRW-0056/T02/investigation-r37-result.md` 的 #6、#7、#8 三段
与“统一处置建议”第 1、5 条。**按它执行**，不要把设计改大。

## 0. 环境（照抄）

```powershell
cd F:\codist
New-Item -ItemType Directory -Force -Path F:\codist\.tmp | Out-Null
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='src'
E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run
```

不设 `TEMP`/`TMP` 会看到几十个 `PermissionError [WinError 5]` 假错误；
**不要**把这类沙箱拒绝当产品缺陷去修。

## 1. 四项的依赖关系（先看这个，别按顺序硬啃）

```
#7 材料预检（实现）  ─┬─→ #6 的夹具重绑（把旧形状 exec 换成真模板）
                      └─→ #8 的第一段夹具重绑（要真正走到 exec 身份比对）
#6 转绿              ──→ #3 自动转绿（#3 在 1906 行直接调用 #6 的方法体）
```

所以顺序是：先修 #7 的实现 → 再重绑 #6 的夹具 → 再改 #8 的断言与夹具 → 最后跑全量。
**#3 不要单独改**，它调的就是 #6 的方法体；#6 绿了它自然绿。

## 2. #7 `test_document_fact_boundaries`：实现 + 断言都要修

### 2.1 实现（裁定书 #7 第 1、2 条）

1. **两个入口共用同一套材料清单校验**：在执行重放与前驱核验里，**在读取 `.raw` 之前**，
   用可从元数据确定的事实完成核对——宿主绑定、三方身份、`upstream_materials` 清单形状、
   pin ↔ 材料对应关系、路径 → 原文 SHA 映射。
2. **只有摘录、拿不到整件时必须拒**，不能因为“没传字节”就跳过比对；
   空 pin、空清单仍可合法通过。
3. 保留 `_prior_seal → seal_prior_bytes → read_prior_bytes` 这个唯一构造点与读取顺序；
   非法 seal 明确拒绝。
4. 展示元数据（`snap` 之类）只消费核验结果，**不得**反过来决定要不要比对。

### 2.2 断言（裁定书 #7 第 3、4 条，这是授权改测试的地方）

现在这两条是**字符串级 AST 断言**，其中一条是误报：

- 约 6160 行：`if "up_snaps" in ast.unparse(node.test)` —— 命中的是“给已核对引文附展示元数据”的
  表达式，不是“是否跳过比对”的判据。**换成可观察断言**：
  - 非空 pin 却缺受信快照（只给摘录）→ `ok=False` 且 `stale`；
  - 磁盘字节换成等价转义但传旧摘录 → `ok=False` 且 `stale`；
  - 材料清单与身份矛盾 + 缺 `.raw` → 两个入口都必须在 **`.raw` 零读**时拒。
- 约 6163–6164 行：`prior_chain` 那条命中了 `merge_prior_chain` 与 `document_receipt_inputs`
  （后者只是转交参数）。**换成**：“入口只把原链作为参数一次性交给归并器；枚举、索引、内容读取只有归并器能做”。
- **必须保留**：6152 行附近的“`SealedBytes` 唯一构造点”、6170 行附近的“节点缓存只有一个写者”。
- 收紧方向：新增断言只能比原来更严；不许把精确断言换成子集断言。

## 3. #6 `test_delta_prior_replay_requires_historical_facts`：只重绑夹具

上一班的实测结论：该方法的**产品侧已正确**，卡住的是它手造的 exec 缺 `upstream_materials`，
于是被材料预检（#7 的实现）先拦下，走不到它想测的 `/coverage/lines`。

- 按真实 exec 模板重绑：**只改被篡改的字段**（如 `exits`），同步重算 `sha256`、`bytes_len`、
  引用与宿主绑定，使其形状合法、只在该篡改点上不合法。
- 保留原断言与预期值**一条不少**，尤其 `/coverage/lines` 那条。
- 同方法里相邻的“PRD 缺 rubric”反例同样是手造旧形状 exec，重绑时一并核实它**确实能到达**
  它想测的校验点（不是被更早的门拦下）。这类“因更早的门而被拒所以假绿”的夹具，
  要在报告里点名并说明怎么证明它到了目标点。

## 4. #8 `test_missing_raw_does_not_mask_exec_conflict_or_io_error`：断言修订 + 夹具重绑

裁定书结论：**计划拒读的期望码写错了**，实际行为是对的（阻断、零派发）。

1. 把约 5955 行的期望改成 `E_RUBRIC_FACTS_UNREADABLE`，并**补强**：
   断言 finding 的 `path` 是计划文件、`severity` 为 `block`、原异常类别、派发数为 0。
   保留前两段的 `stale` 断言与 `missing_snapshot=False`。
2. 第一段（约 5922–5926 行）现在因为“rev2 报告只把身份改成 rev1”先被 `mode` 拒绝，
   **根本没测到 exec 身份比对**（假绿）。改用合法 rev1 baseline 报告 + 匹配的 rev1 收据，
   只换入 rev2 的真实 exec 字节、引用和对应宿主 SHA；记录 reader 调用，
   断言：已读 receipt/exec、finding 路径为 `/input/prior/artifact`、`.raw` **零读**、派发 **0**。

## 5. 硬规矩

1. 不动账本、图纸、ARCH、`reviews/`；不 commit；不跑 `codist.arch register`。
2. 不碰 0058/T03 在途文件：`cross_dispatch_prior.py`、`dispatch.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`。
3. 除 §2.2 与 §4 明文授权的两处断言修订外，**不许改任何断言**；改了就逐条列明并给理由。
4. 保留全部负例语义：缺材料、篡改、非 clear、来源替换、I/O 故障一律仍拒，不许变 current 或通过。
5. 每项最多试 2 次；不绿写 `blocked-r39.md`（哪个函数哪条规则、试过什么、下一步）。
6. 不开宿主 Goal / Stop-Hook。

## 6. 收口判据（全绿才算收工）

| 判据 | 要求 |
|---|---|
| `tests.test_doc_review_run` | `Ran 38 tests … OK`（0 失败 0 错误） |
| `tests.test_m6_review` | 66 项 OK |
| 5 组关联回归 | 93 项 OK |
| `git diff --check -- src/codist tests` | exit 0 |

## 7. 本轮自评审（全绿之后做，不许跳过）

```powershell
E:\python\python.exe -X utf8 scripts/review.py --prompt-file dispatch\DRW-0056\T02\review-task-r39.md --out dispatch\DRW-0056\T02\astra-r39.md --model gpt-6.2-astra --effort high
```

- 自评审提示词由你写 `dispatch/DRW-0056/T02/review-task-r39.md`：说明本轮改动范围
  （`git diff` 涉及的文件）、要审的点（材料预检是否会漏检/误杀、断言修订是否变松、
  是否有为过测试而写的特判）、以及“只读、不要跑测试套件”。
- 评审者只读。**P0/P1 必须修到 0**；P2 逐条在报告里说明“已修/不修及理由”。
- 评审结论落盘后**才**写报告（报告不得早于评审）。

## 8. 报告（`dispatch/DRW-0056/T02/report-r39.md`，首行写 `STATUS: done`）

1. 结论一行：38 项是否全绿；自评审 P0/P1/P2 计数。
2. 逐项：#7 实现怎么共用预检、怎么保证 `.raw` 不被提前读；#6/#8 夹具怎么重绑、
   怎么证明“到了目标校验点而不是被更早的门拦住”。
3. 断言修订清单：改了哪几行、原来是字符串 AST 断言现在换成了什么可观察行为、为什么这不变松。
4. 证据：四条判据的命令尾部输出；自评审的输出文件路径与 P0/P1 处理结果。
5. 明确：未改账本/图纸/ARCH/reviews、未 commit、未碰 0058/0059。
