STATUS: done
# M7 两张图的 REQ-144 干跑回执（DRW-0020 / DRW-0021，各 rev1）

- 干跑 worker：只读 runner；三轴 `artifact_kind=drawing` / `stage=已出图未开工` / `runner=只读`；
  `review=not_applicable`（不提交、不进提交门、不写评审记录、不跑 codex）
- 回执 at：`2026-11-16T03:07:20+08:00`（只读执行窗口 `03:02:42`–`03:07:20`，`Asia/Shanghai`）
- 没 Git：全程**未执行任何 git 命令**（不是"跑了没写"，是根本没跑）
- 没碰的目录：`src/`、`tests/`、`docs/`、`drawings/`、`prd/`、`arch/`、`ledger/`、`reviews/`、
  `reqdiscuss/`、`dispatch/` 下除本回执与两份 `dry-run.md` 以外的任何路径。所有 python 命令都带
  `-B`（禁字节码写入），所以连 `__pycache__` 都没新增。

## 1. 两份记录

| 图 | 路径 | 字节数 | `drawing_hash` 前 8 位 | in-file `at` |
|---|---|---|---|---|
| DRW-0020 | `dispatch/DRW-0020/dry-run.md` | 20887 | `89312655` | `2026-11-16T03:06:30+08:00` |
| DRW-0021 | `dispatch/DRW-0021/dry-run.md` | 20834 | `b8846454` | `2026-11-16T03:06:37+08:00` |

两份 hash 都用 `PYTHONPATH=src py -B -c "from codist import drawing_parse, drawing_schema; …"` 从当前文件
复算，全值与机器块 `confirmation.drawing_hash` 逐字相同：
`89312655a8ec83e87ac7ca6f78237b317adc780155d8a91daafcf444c7d0c5dc`、
`b8846454efb00449e4726335b3f610fa7526ece952866c6e0ce6965b84cc10a2`。

## 2. 缺口与处置分布

| 图 | 缺口数 | 已处置 | 顺延到任务 | 需要督导决策 |
|---|---|---|---|---|
| DRW-0020 | 12 | 3（#1、#2、#12） | 7（#3、#5、#7、#8、#9、#10、#11） | 2（#4、#6） |
| DRW-0021 | 12 | 2（#8、#12） | 7（#1、#2、#3、#4、#5、#9、#10） | 3（#6、#7、#11） |

需要督导决策的 5 条，一句话版本：

- DRW-0020 #4：三轴要进 `dispatch.requested`，但 `DispatchSpec` 字段面与 `requested_payload` 没被任何
  交付物 shape 点名——"改 `DispatchSpec` + `requested_payload`"算不算 T02/D-04 的范围？
- DRW-0020 #6：`BLOCK_ROUTE_MISMATCH` 在仓库里**根本不存在**（不在 `flow_model.BLOCKED_CODES` 的
  8 码里，也不在 `KNOWN_REJECT_CODES`），§4.4/§6.1 把它当"已存在的阻塞码"写，与事实不符。
- DRW-0021 #6：七个 M7 新码在 `src/` 里零出现；登记口径（还是降级判据）需定，图中已记 M7 收口债。
- DRW-0021 #7：`doctor --skills` 今天的输出只有 skill 切片统计，**没有模块清单段**；C-08 要求"输出含
  五个模块名"，是扩 `--skills` 还是新增子命令？
- DRW-0021 #11：`docs/WORKER.md` 被两图同时认领且方向相反（DRW-0020 T06 说"新建"，DRW-0021 T06 说
  "更新"），文件今天不存在；并行施工会互相覆盖。

## 3. 预期红/绿分布（按记录表里的步骤行）

| 图 | 步骤行 | 预期红 | 其中 red 意图 | 其中 green 意图但施工前应红 | 现在绿 | 不可判 |
|---|---|---|---|---|---|---|
| DRW-0020 | 22 | 22 | 5 | 17 | 0 | 0 |
| DRW-0021 | 23 | 19 | 6 | 13 | 3 | 1 |

DRW-0021 现在绿的三行是 `T05/3`、`T06/7`（`codist.closure check --milestone M6 --root
tests/fixtures/review/p2-debt/closed` = 0）与 `T06/9`（`codist.ledger verify --schema --root
tests/fixtures/audit/waived` = 0）；不可判的是 `T06/8`（`codist.doctor --skills` 退出 0，但判据要的
五个模块名在输出里没有落点）。

**两种"红"要分开看**：DRW-0020 的 22 行与 DRW-0021 的 19 行，红的**形态**都不是各步 `expect` 写的
`AssertionError`，而是 `ImportError: Failed to import test module`——因为 `tests/test_worker_contract.py`
与五个探针目录都不存在。也就是说"施工前应红"成立，"红在那条断言上"不成立；施工轮收据必须照抄真实
ImportError，不能写成"断言已验证失败"。

## 4. 真实执行的只读命令清单（42 条，去重；含退出码）

全部前缀 `PYTHONPATH=src py -B`；`{python}` 的真实解释器是 `py` = Python 3.12.9。

**共享诊断（9 条，全 0）**

1. `py --version` → 0
2. `py -B -m codist.drawing --help` → 0
3. `py -B -c "…drawing_schema.drawing_hash 签名…"` → 0
4. `py -B -c "…inspect.getsource(drawing_parse.parse_document)…"` → 0
5. `py -B -c "…parse_document + drawing_hash（两份图纸）…"` → 0
6. `py -B -c "…flow_model.BLOCKED_CODES…"` → 0
7. `py -B -c "…code_registry.KNOWN_REJECT_CODES 成员判定（8 个码）…"` → 0
8. `py -B -c "…inspect.getsource(dispatch.DispatchSpec)…"` → 0
9. `py -B -c "…review_checks.gates 可调用…"` → 0

**DRW-0020 判据（19 条）**

10. `py -B -m codist.worker_config --help` → 1（No module named）
11. `py -B -m codist.worker_receipt --help` → 1
12. `py -B -m codist.worker_runtime --help` → 1
13. `py -B -m unittest tests.worker_config.type_map.probe` → 1
14. `py -B -m unittest tests.worker_runtime.check_axes.probe` → 1
15. `py -B -m unittest tests.worker_runtime.round_budget.probe` → 1
16. `py -B -m unittest tests.worker_receipt.check_receipt.probe` → 1
17. `py -B -m unittest tests.worker_runtime.require_role.probe` → 1
18. `py -B -m unittest tests.test_worker_contract.Types` → 1
19. `py -B -m unittest tests.test_worker_contract.PromptDocs` → 1
20. `py -B -m unittest tests.test_worker_contract.Stage` → 1
21. `py -B -m unittest tests.test_worker_contract.Events` → 1
22. `py -B -m unittest tests.test_worker_contract.Budget` → 1
23. `py -B -m unittest tests.test_worker_contract.Receipt` → 1
24. `py -B -m unittest tests.test_worker_contract.Authority` → 1
25. `py -B -m unittest tests.test_worker_contract.SelfReview` → 1
26. `py -B -m unittest tests.test_worker_contract.Docs` → 1
27. `py -B -m unittest tests.test_worker_contract.Types …PromptDocs …Stage …Budget …Events …Receipt
    …Authority …SelfReview`（C-08 八类同轮）→ 1（8 个 E）
28. `py -B -c "import codist.worker_config"` → 1

**DRW-0021 判据（14 条）**

29. `py -B -m unittest tests.test_worker_contract.Channels` → 1
30. `py -B -m unittest tests.test_worker_contract.Lifecycle` → 1
31. `py -B -m unittest tests.test_worker_contract.Submit` → 1
32. `py -B -m unittest tests.test_worker_contract.Activation` → 1
33. `py -B -m unittest tests.test_worker_contract.DryRun` → 1
34. `py -B -m unittest tests.test_worker_contract.Teaching` → 1
35. `py -B -m unittest tests.test_worker_contract.Regression` → 1
36. `py -B -m unittest tests.activation.require_active.probe`（W-14）→ 1
37. `py -B -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed` → 0
38. `py -B -m codist.doctor --skills` → 0
39. `py -B -m codist.ledger verify --schema --root tests/fixtures/audit/waived` → 0
40. `py -B -m codist.ledger verify --schema --root tests/fixtures/m7/events-bad`（W-11）→ 2，报
    `E_LEDGER_MISSING`（不是 `E_LEDGER_SCHEMA`）
41. `py -B -m codist.dispatch activate --drawing DRW-0001`（W-06）→ 0（不是期望的 2）
42. `py -B -m codist.dispatch --help` → 0（无输出：`dispatch` 模块没有 CLI）

另有一批**不带退出码语义**的只读文件检查：`Test-Path`（`worker/`、`tests/fixtures/worker`、
`tests/worker_config`、`tests/worker_runtime`、`tests/worker_receipt`、`tests/activation`、
`docs/WORKER.md`、`docs/DISPATCH-TEMPLATE.md`、`tests/fixtures/m7/events-bad`、
`dispatch/DRW-0020/T06/cross-drawing.md`、五个新模块源码、两个夹具目录）、`Get-ChildItem`
（`dispatch/`、`src/codist`、`tests`、`reviews`、`arch/impacts`、`skills`）与 `Select-String` / `grep`
（`dispatch.py` 的 `main`/`__main__`、`doctor.py` 的五模块引用、M7 新码在 `src/` 的命中）。

**未执行的命令（照实写）**：`py -B -m codist.drawing check …`。该命令通过时会写 `drawing.validated`
与图纸派生物（`src/codist/drawing.py:1082-1095`），与"干跑只读"冲突，所以两份记录都**不含**
`drawing check` 的裁决。

## 5. "干跑记录早于注册时间"的自证

- 账本 `ledger/current.jsonl` 共 **247** 行，末条 `seq=247` 是 `DRW-0021` 的 `drawing.validated`
  （封套 `at=2026-11-15T19:02:27.015Z` = `2026-11-16T03:02:27+08:00`）。
- 全仓 `ledger/*.jsonl` 里 `DRW-0020` / `DRW-0021` **只有 `drawing.validated`，没有任何
  `drawing.registered`**（`Select-String` 计数 0；`grep` 两份 id 只命中这两条）。`drawings/REGISTRY.json`
  里也搜不到这两个 id。
- 两份记录的 in-file `at` 是 `2026-11-16T03:06:30+08:00` 与 `2026-11-16T03:06:37+08:00`，**均早于任何
  注册动作**（今天根本没有注册动作；后续注册时可直接用 `drawing.registered` 的封套 `at` 与这两个值比大小）。
- 换一句话说：本记录不是"事后补跑"——它写在注册之前，而注册至今未发生。

## 6. 并发与只读的说明（避免误判成我写了仓库）

干跑期间有另一路在同一工作区持续写文件：`drawings/DRW-0020.md`（03:02:08）、`ledger/current.jsonl` 与
`drawings/REGISTRY.json`（03:02:27，两条 `drawing.validated`）、`reviews/DRW-0020.rev1.review.json`
（03:03:39）、`src/codist/prd_revision.py` 与 `tests/test_prd_first_picture_gate.py`（03:04–03:08 反复改，
并生成各自的 `.pyc`）。这些**不是本 worker 写的**：本 worker 的写权只落在
`dispatch/DRW-0020/dry-run.md`、`dispatch/DRW-0021/dry-run.md`、`dispatch/DRY-RUN/`；所有 python 调用
带 `-B`，本 worker 没有产生任何 `.pyc`；账本行数在干跑前后都是 247。所以"受影响目录的 mtime 变了"
不能当成本干跑写仓库的证据 —— 判据是"本 worker 调用的每条命令都只读"，而它写过的路径只有上面三条。

因此 DRW-0021 §7.3 说的"首图评审门读不了 `@2`"这一条，本干跑**没有复跑**（复跑要走 `drawing check`，
会写账本）；只记录为"图纸自述的上游阻塞、未由本干跑证实或证伪"。同理，两份记录的 `drawing_hash` 是
写记录前两次复算的结果，若注册前图纸再被改版，需重跑干跑并重绑 hash。
