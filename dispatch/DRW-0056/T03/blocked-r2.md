STATUS: blocked

# DRW-0056/T03 施工回执

合同 C-1 至 C-8 全部通过。图纸 C-02 至 C-08 的独立命令全部通过。图纸 C-01 的两次独立命令均退出 1，补齐夹具后，包含 C-01 的完整文档套件实跑 69 项并退出 0。按合同 §4.6 保留独立命令的两次原始输出，等待操作员授权第三次独立复跑。

`propose(continue)`。请督导批准一次 C-01 独立复跑额度，或裁定是否以 C-1 中同一用例的通过结果结算。需要独立复跑时使用 `python -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_four_document_types_execute_then_register`。

## 合同验收

启动器检查未发现 `py`，因此使用 `python -X utf8`。各项原始输出在 `run/t03/`。

| 编号 | 退出码 | 结果 | 输出 |
|---|---:|---|---|
| C-1 | 0 | 文档评审 69 项 OK，新断言加入八个既有方法 | 01-doc.out |
| C-2 | 0 | M6 评审 66 项 OK | 02-m6.out |
| C-3 | 0 | 通道、code 入口、里程碑、定位、确认共 93 项 OK | 03-regression.out |
| C-4 | 0 | M8 正式入口保护 3 项 OK | 04-m8guard.out |
| C-5 | 0 | ARCH 检查通过，保留既有 `W_ARCH_BUDGET_UNCALIBRATED` | 05-arch.out |
| C-6 | 0 | 图纸 full 检查输出 `pass` | 06-drawing.out |
| C-7 | 0 | `git diff --check -- src/codist tests` 通过，Git 输出 CRLF 提示 | 07-diff-check.out |
| C-8 | 0 | 行数满足预算 | 08-budgets.out |

## 图纸命令

命令均按 T03 的 `steps[].run` 原样运行，`{python}` 展开为 `python -X utf8`。C-02 至 C-08 每条末次独立运行均为 1 项 OK。

| 编号 | 退出码 | AC 及验证点 | 输出 |
|---|---:|---|---|
| C-01 | 1、1 | AC-233/c1。四类文档实际收题、回执与共享注册门，含里程碑第二版继承覆盖。修正后完整套件覆盖同一方法 | C-01-attempt-1.out、C-01.out、01-doc.out |
| C-02 | 0 | AC-233/c2。仅探针式答复、退出 0 无答均报 `E_FIELD_MISSING`，失败且不可注册 | C-02.out |
| C-03 | 0 | AC-233/c3。收据实退码 `[7, 0]`，保留首败，评审者指第二组，主报告业务 `exits` 独立 | C-03.out |
| C-04 | 0 | AC-233/c4。启动失败和超时均各留报告，退出码为 null，有具体原因 | C-04.out |
| C-05 | 0 | AC-235/c1。同 worker、作者不明、非只读、自报未绑定、fake 均判失败 | C-05.out |
| C-06 | 0 | AC-235/c2。未受信执行摘要、独立性布尔值改动、执行收据缺失、答卷或候选变化均在真实门得到 stale | C-06.out |
| C-07 | 0 | AC-235/c3。受信时点前后判据、生效后旧报告拒绝、历史字节保留 | C-07.out |
| C-08 | 0 | AC-235/c4。正式路径不存在或已有字节的两种情形，逐次失败报告按请求哈希回读 | C-08.out |

### C-01 两次尝试

1. 第一次已跑过 PRD、ARCH、图纸和里程碑第一版的共享注册门。随后真实 `milestones confirm` 的 PRD 查找命中同目录另一份候选，导致 `E_MS_PRD_MISMATCH`。补齐了对应工作稿。
2. 第二次真实确认通过，里程碑第二版确实进入 delta 执行。T02 的 `to_state` 判据发现 `REQ-02` 和 `AC-02` 缺注册图覆盖，答卷也缺 `drawing_advice`。已有独立 T02 用例给出相同契约。已补注册的 M2 图纸与逐任务建议，完整 C-1 通过。剩余阻塞是独立证据重跑额度。

## 接线与退役

- `src/codist/review.py:783` 的 `run` 分流到 `src/codist/review_record_gate.py:53` 的 `document_run`。它读取候选机器事实、已注册前版与前报宿主绑定，再调用 `doc_review.run_document_review`。
- `src/codist/review_inputs.py:104` 只用原生 Codex 和 AGY 执行生产文档评审。Codex 使用新起的 `exec --ephemeral` 和 `--sandbox read-only`，AGY 使用新起的 `--mode plan --sandbox`。宿主适配器要求实际终态成功、实际退出 0 和与请求绑定的终态摘要。
- `src/codist/review_inputs.py:116` 按本次随机批次和序号生成 `reviews/attempts/<批次>.<序号>.fail.json`，嵌入该次尝试的组、请求哈希、终态、退出码、原因与可取得的答卷摘要。回退成功时，失败报告先发布。T02 通过末个已验证分片的执行证明填写主报告 `reviewer.channel`。
- `src/codist/review.py:888` 继续以独占无覆盖方式发布证据和正式报告。失败路径在进入正式发布前返回非零。正式报告已有不同字节时发布拒绝。
- `src/codist/review.py:953` 的 `_run_report` 已收成 code 专用。删除了文档空覆盖、空发现以及 `pass-with-notes` 的构造支路。文档入口移除 `reuse` 放行阶段。探针和 legacy 配置形状校验仍可诊断通道，入口没有旧文档报告构造开关。

## 注册重放及宿主输入

- `src/codist/review_inputs.py:26` 从已校验账本读取督导角色记录。采用现有 `operator.override` 事件承载两种版本化 scope。第一条 `doc_review_effective@1` 的账本时间是固定生效点，对四类文档生效。 `doc_review_host@1` 绑定候选的 kind、id、rev、sha256 及作者 provider/model。受信执行完成后可追加同一对象绑定的 `exec_sha256`。CLI 的 JSON 输出提供宿主捕获的执行摘要，供督导后续登记。
- `src/codist/review_checks.py:1012` 比较注册调用的时点与生效事件，从候选事实和授权记录重放执行。报告的摘要须匹配独立记录。作者冲突、缺作者、与评审者同 provider/model、缺原生会话终态凭据均拒绝。 `src/codist/doc_receipt_binding.py:172` 在签发读取凭据前核对每个分片的退出、通道和答卷绑定。
- 注册重建候选 scope、上游 pin、原题面、答卷和逐行引用。delta 继承经同一前报归并入口读取已注册版与受信摘要。篡改布尔值、执行文件、答卷或候选字节的离线用例走 `review_record_gate.gate`。
- `src/codist/review_record_gate.py:173` 在 legacy 分支检查生效策略。 `src/codist/prd_registration.py:363` 将生效后的缺报告情形纳入现有拒绝分支，即便 `reviews/` 目录不存在。生效前兼容分支保留，仓库里未追加任何生效事件或宿主绑定。

## 八条用例迁移

| 用例 | 旧判据 | 现判据 | AC |
|---|---|---|---|
| `test_m6_review.ReviewEntry.test_c2` | 桩图加探针成功发布 | 相对根里的桩制品缺机器块，`E_BLOCK_MISSING`，正式文件为空 | AC-233/c2 |
| `test_m6_review.ReviewEntry.test_c3` | 借旧成功路径触发正式发布目录替换 | 在失败尝试落盘时触发受控目录替换，退出非零，正式目录和制品字节受到保护 | AC-235/c4 |
| `test_review_channel.Channel.test_c4_actual_group_recorded` | 从正式报告核探针实际组 | 退出非零，失败报告保留选组、题面和配置摘要，正式报告集合相同 | AC-233/c2、AC-235/c3 |
| `test_review_channel.Channel.test_c4_probe_before_request` | 探针成功就发布 | 首组选择仍可核，退出非零且无新正式报告，账本事件断言保留 | AC-233/c2、AC-235/c3 |
| `test_review_channel.Reuse.test_prd_run_ignores_missing_and_drifted_reuse` | fake 或 fixture 在缺失、漂移声明时仍发布 | 两种配置都留失败报告，断言探针选择与制品字节，`reuse` 诊断的行为单独验证 | AC-235/c1、c3 |
| `test_review_channel.Reuse.test_c3_code_review_via_unified_entry` | code 和 drawing 都发布，再比较探针 | code 保留成功和复用断言，drawing 失败且从失败报告比较同一探针摘要，执行次数保持 1 | AC-233/c2、AC-235/c3 |
| `test_review_model.test_c5_registered_rev1_unchanged_stays_baseline` | 从文档 `_run_report` 读取 rev1 | 从 `candidate_axes` 断言 rev1、declared、baseline | AC-235/c3 |
| `test_m8_review_formal_guard.FormalGuard.test_formal_run_accepts_valid_legacy_and_grouped_prd_agents` | 只探针 transport 在两类配置中发布 | 两类配置都走真实探针选择后失败，无正式报告，原形状判据保留 | AC-233/c2、AC-235/c1、c3 |

## 写集与行数

图纸声明内为 `review.py`、`review_checks.py`、`test_doc_review_run.py`、`test_m6_review.py`、`test_m8_review_formal_guard.py`、`test_review_channel.py`、`test_review_model.py`。

| 声明外路径 | 原因 |
|---|---|
| `src/codist/review_inputs.py` | 读取受信账本事实和已注册前报，连接原生执行策略，构造逐次失败记录 |
| `src/codist/review_record_gate.py` | 文档执行编排，以及四类共享门的 legacy 生效边界 |
| `src/codist/doc_receipt_binding.py` | 在 T02 读取凭据签发点核对原生请求绑定终态 |
| `src/codist/prd_registration.py` | 生效后补齐 PRD 直签缺评审的拒绝路径 |
| `run/t03/*.out` | 合同验收输出，Git 忽略 |
| `dispatch/DRW-0056/T03/blocked-r2.md` | 本轮施工与证据限额回执 |

| 模块 | 基线 | 实测 | 净增 | 上限 |
|---|---:|---:|---:|---:|
| `review.py` | 2090 | 2089 | −1 | 2105 |
| `review_checks.py` | 1805 | 1817 | +12 | 1817 |

未跑真实通道验收。未提交、未暂存、未运行 `arch register`，账本、注册表、图纸、正式报告、ARCH、PRD 与配置禁写集未改。未运行外部独立评审。工作区开工时已存在的 `dispatch/DRW-0056/T03/codex-r2.md` 未编辑，未把它作为评审结论引用。

## 原始 Git 输出和输出摘要


git status --porcelain（写本回执前）

```
 M src/codist/doc_receipt_binding.py
 M src/codist/prd_registration.py
 M src/codist/review.py
 M src/codist/review_checks.py
 M src/codist/review_inputs.py
 M src/codist/review_record_gate.py
 M tests/test_doc_review_run.py
 M tests/test_m6_review.py
 M tests/test_m8_review_formal_guard.py
 M tests/test_review_channel.py
 M tests/test_review_model.py
?? dispatch/DRW-0056/T03/codex-r2.md
```

git diff --stat

```
 src/codist/doc_receipt_binding.py    |   7 +-
 src/codist/prd_registration.py       |   2 +-
 src/codist/review.py                 | 107 +++++++------
 src/codist/review_checks.py          |  36 +++--
 src/codist/review_inputs.py          | 120 +++++++++++++-
 src/codist/review_record_gate.py     |  41 ++++-
 tests/test_doc_review_run.py         | 297 ++++++++++++++++++++++++++++++++++-
 tests/test_m6_review.py              |  16 +-
 tests/test_m8_review_formal_guard.py |   9 +-
 tests/test_review_channel.py         |  45 +++---
 tests/test_review_model.py           |  24 +--
 11 files changed, 581 insertions(+), 123 deletions(-)
```

run/t03 的 SHA-256

```
01-doc-attempt-1.out c21d8a27c9056b921c327c65d0dd1c03ed2ef5bf9a397bf87d257352a4cbd282
01-doc.out 89a37ce256e9f983503c9e477d080176f85b1bbd59e85c58e93c998033996137
02-m6-attempt-1.out e257acb2e2e32a40b9637854c26756d2c1ca420134641978fbd61e1a1a6dcc8e
02-m6.out 0692b53ffe3a642a12eee3e5e38c720c4e48681b7a8dabd8cb4cfcbf47c3acb7
03-regression-attempt-1.out a450fb62883c9a0b0780776c9c51b8cc33887787b2043ba9421d764dc964c3be
03-regression.out 8d3b0408ee6fc6c77b963888881b8fc6e1acecf6e48d19a081c6aea078a8cdd6
04-m8guard-attempt-1.out 6dcc252a760cb6d2557ff6a6df9629074c7927c4fc4fa693523f6db5045430d2
04-m8guard.out 4e03226ee98dfad44ced05a97822fbbd1615322eb05412ad94733253648a2088
05-arch-attempt-1.out 98ad2c601f9ca8b7d55a5e612e2d063668a3a9977de2c83661f5c1df2b0e5a74
05-arch.out 98ad2c601f9ca8b7d55a5e612e2d063668a3a9977de2c83661f5c1df2b0e5a74
06-drawing-attempt-1.out e0ba8b72f361b6f4f71dc78a0b7a570475bdd44e176caad604ba134208475403
06-drawing.out e0ba8b72f361b6f4f71dc78a0b7a570475bdd44e176caad604ba134208475403
07-diff-check-attempt-1.out 45692ec1b3f29f22a0728bdf46fb35b009611b673f6224b24a4630748a238bda
07-diff-check.out 45692ec1b3f29f22a0728bdf46fb35b009611b673f6224b24a4630748a238bda
08-budgets-attempt-1.out d725e5cb11d16853e6120363aaddaf664e55f888b5bbb6097cab9dd15d78dadd
08-budgets.out d725e5cb11d16853e6120363aaddaf664e55f888b5bbb6097cab9dd15d78dadd
C-01-attempt-1.out 8d93deb0a6c2336e4a84c5232d0d025a816777134f9b90391e5fbc1165b24d7d
C-01.out be2dba57dfd675684d2c7314c1e3d551902f7bbdc5cec9139df0cf1e3a15bbf0
C-02-attempt-1.out fcbdb35a11e4f998d21dc29a018b275197854c0fc82c5c918678374c726e5b07
C-02.out 04b6f0686416c8e2bd01652449eb91deec883fd7852e6e2080d92a794b9ef786
C-03-attempt-1.out 0fe13daeca62948a0901b84250b37f55f700627496a782ba063c1fe8ef44c72a
C-03.out d2246682fd6476d9c107c81b6c800c4ed8b664b59870b0911841d1054ec021a9
C-04-attempt-1.out 406fdb1d8f4dd584a7bf040cffde5114a7d84b76d3694b4edee0b729e6628460
C-04.out 2d5253b9f1fe618e75556e247055dda72f251e608b2d6c142c08af2f5ebe823e
C-05-attempt-1.out 87ac2ccf8c7bd1cd5ec5758533becea112cc02b9e486f1d7a05d5c4b747416b4
C-05.out 14b1c37b838b28ae842faa15deb6867a687aeb6f638460ee9ee4b83eb9e80f84
C-06-attempt-1.out 45d8aa107525d02b3b0245f58f69d7d6673edccfc5e96705453f1fcf2ae779e7
C-06.out 0fe13daeca62948a0901b84250b37f55f700627496a782ba063c1fe8ef44c72a
C-07-attempt-1.out 8f59a5169847b8638cdeb5caa060ede7cf6dba671abb420323df472944c91590
C-07.out 45d8aa107525d02b3b0245f58f69d7d6673edccfc5e96705453f1fcf2ae779e7
C-08-attempt-1.out e3201c59a113649cb611f38c686b1e23899fa2c04efe8a631139fe28a37e0acb
C-08.out 5083428390943edb59e3ac851ba9fcf53ec6e79bb6d0bdfa9ddd1e2615a9574b
initial-migration.out 0f22e2fdb1ba084f29087902f9a2eb466994af111204fe799fc8909f1ff6e9e3
```
