drawing_hash: e502b332fa2c39b2353a004cefa4b7bc1327b1cce0bcfc4731a94958ce6f5067
at: 2026-11-29T16:22:58+08:00

## rev2 说明（spec 收窄，逐条处置不变）

rev2 只做一件事：把 `T01/X-03` 的退出确认口径收窄成与真实运行边界一致的表述，并由新增的 `T03` 承接；`T01` 经账本 `task.skipped(superseded, superseded_by=DRW-0047/T03)` 让位，它的 `traces` / `expected` / `done_when.evidence` 逐字未动。

收窄理由：旧措辞要求「超时后无残留 runner 线程」，而 `DRW-0045` 起就冻结的既有用例 `F-02_inproc_hard_timeout_and_close`（`tests/test_review_bridge.py:2935-2954`）要求不看取消信号、阻塞在 `release_to.wait(timeout=10.0)` 的 runner 在 3 秒内让宿主返回 `timed_out`；CPython 无法强杀阻塞线程，两条要求互斥。T01 已落地的实现保留双方意图：可取消路径确认退出后才返回终态，非协作 runner 有界返回并如实披露 `runner_exited=false`、由取消围栏阻断事后发布。新措辞把这个既有语义写成正面要求，不是放宽。

上面 13 条债的处置与先红后绿安排一条不变；`T03` 另收清评审留下的 `F-04`（限额分支依赖 unittest.mock 内部属性）与 `F-06`（锁内证据核验无读取预算）两条 P2。`F-05`（三处报告夹具迁移）按图纸例外由督导登记，不改生产校验、不回退夹具。

# 干跑记录：DRW-0047 rev1（双 fix-only 任务：宿主评审桥 5 条 + 督导面 8 条）

## 为什么出这张图

M9 收口检查里还剩 13 条 P2 债，全部落在两条文件面上：`src/codist/review_channel.py` 的宿主
评审桥 5 条（`D-512b3c0c` F-01…F-05），以及督导面 8 条（`D-3359` F-11/F-12、`D-9b4d` F-01、
`D-96e8` F-02/F-03/F-09、`D-7b71` F-02、`D-0ab6` F-02）。这两组债的写集（`review_channel` 与
`supervisor` / `supervisor_authority` / `supervisor_adhoc` / `next`）都不在 `DRW-0046` 的写集里；
`DRW-0046` 的 `expected` 与任务块已随注册冻结，塞不进去。所以另开 `DRW-0047` 承接这 13 条，
引脚直接沿用 `DRW-0046` 的 (PRD rev47, ARCH rev48)；`arch/impacts` 里这一对的冲击锥已落盘且
`complete`，本图只引用、不新增锥。

本图**只起草**：不注册、不写账本、不改 `drawings/`、不动 `src/` 与 `tests/`、不做任何 Git 写操作。

## 13 条债与处置

| # | 债 | 缺陷 | 处置 |
|---|---|---|---|
| 1 | `D-512b3c0c` F-01 | 同字节重投被静默返回，没有显式拒绝回执 | T01 第 2 步（C-02）：对已处理轮次的同字节重投发布显式拒绝回执，并按请求 sha256 与轮次区分「签名变化的重投」与「缓存丢失后重新发现」 |
| 2 | `D-512b3c0c` F-02 | 注入 runner 的报告缺 rubric 也拿 completed | T01 第 3 步（C-03）：completed 之前用 `review_schema` 校验报告结构（含必填 rubric），缺 rubric 不算成功 |
| 3 | `D-512b3c0c` F-03 | 硬超时/关闭只停等待，不停 inproc runner 线程 | T01 第 4 步（C-04）：超时/关闭向 runner 传取消信号并 join（或等其确认退出）后再返回终态 |
| 4 | `D-512b3c0c` F-04 | 32 MiB 限额等 `git archive` 写完整个临时文件才生效 | T01 第 4 步（C-04）：边收字节边计数，越限立即终止生产者 |
| 5 | `D-512b3c0c` F-05 | 冷恢复回执建议「下轮重投」，而该重投必被 `prior_unconfirmed` 拒 | T01 第 2 步（C-02）：回执改为直接建议 propose，或给出真正可执行的恢复路径 |
| 6 | `D-3359` F-11 | 升级前无 `[op:]` 标签的 journal 不能重放，pending 也不能恢复 | T02 第 2 步（C-07）：已 committed 且 committed_seqs 与账本一致的旧 journal 允许无标签；新记录仍强制；pending 无标签给显式迁移/人工处置路径 |
| 7 | `D-3359` F-12 | 拒绝回执只比 event_type/actor_role/object/at，payload 不参与一致性 | T02 第 2 步（C-07）：denied 分支按写入端规则生成 expected payload 后比完整 payload（含 task.blocked 业务字段） |
| 8 | `D-9b4d` F-01 | 无租约冷接管先 rotate 再断言 existing 非空，会抛 AssertionError 并留部分状态 | T02 第 3 步（C-08）：结构化业务拒绝（或把 rotate 结果赋回 existing 再规划），不用断言兜底 |
| 9 | `D-96e8` F-02 | 冻结期 tick 跳过唤醒包停机，只报 adhoc_frozen | T02 第 4 步（C-09）：frozen 分支返回前复用唤醒包停机判定（有包且无活动 worker 就 request_stop） |
| 10 | `D-96e8` F-03 | 行级审计只限制改前文件，改后文件无界读取 | T02 第 4 步（C-09）：`_check_modified_lines` 改用与 `_read_before_lines` 相同的有界读，越限按 RANGE_ERROR 拒绝 |
| 11 | `D-96e8` F-09 | 权威镜像已提交后工作区投影写失败仍让 CLI 报错 | T02 第 4 步（C-09）：镜像提交后把工作区投影视为非权威，投影失败只记日志不改 CLI 结果 |
| 12 | `D-7b71` F-02 | `replace_wake` 在 `ex == dict(pkt)` 时短路，跳过 `_wake_matches`，可能把旧包认作已投递 | T02 第 3 步（C-08）：去掉短路，先用 `_wake_matches`/包摘要确认归属再登记收据 |
| 13 | `D-0ab6` F-02 | 首派先无界读取/解析工作图纸，上限只在 prepare 生效 | T02 第 4 步（C-09）：`next._read_drawing` 读入前按 `MAX_DRAWING_BYTES` 有界读取再解析 |

每条都在任务目录的 `run/` 下有红证与绿证；红证在首次改实现前采集，不复用改后输出。

## 先红后绿

- T01 第 1 步（C-01，`intent=red`）在 `tests/test_review_bridge.py` 只新增 5 条复现用例，红证落
  `dispatch/DRW-0047/T01/run/C-01.out`；T02 第 1 步（C-06，`intent=red`）在四个既有套件里只新增
  8 条复现用例，红证落 `dispatch/DRW-0047/T02/run/C-06.out`。红证命令都是 `-m unittest`，退出码
  非零，失败信息点名各自的 `test_*` 断言。
- 收据格式：报告里每个门禁一行，首列只写门禁编号（C-01…C-12），同一行恰好一个 `run/*.out`、
  一个退出码、一个 sha256；没有第二份文件、没有第二个退出码。
- 绿证分四层：先跑本任务的针对性套件（T01 的 C-02…C-04、T02 的 C-07…C-10），再跑只读回归跑道
  （T02 的 C-11），最后用 `codist.arch check` 收架构与行数（T01 的 C-05、T02 的 C-12）。
- 红步只写用例、不碰实现；实现步只改写集内的模块。任何一步发现实现改动越界，就地回退并按
  propose(repair) 上报，不把绿证洗成通过。

## 行数预算与只读跑道

- `src/codist/review_channel.py` 现在 **1411/1415** 行：T01 净增 ≤4，必须先腾后增；既有判据
  一条不删。
- `src/codist/supervisor.py` 现在 **400/400** 行：T02 净增必须为 0，改法以替换既有分支为主。
- `src/codist/supervisor_authority.py` 现在 **400** 行（上限 400）、`src/codist/supervisor_adhoc.py`
  现在 **399** 行、`src/codist/next.py` 现在 **628/641** 行：都先腾后增，不突破各自棘轮。
- 只跑不改的回归跑道：`tests/test_review_channel.py`、`tests/test_m6_review.py`、
  `tests/test_supervisor_preview.py`、`tests/test_p2_debt_gate.py`、
  `tests/test_supervisor_converge.py`、`tests/test_supervisor_handover.py`。
- 禁改路径：`src/codist/supervisor_wake.py`、`src/codist/supervisor_preview.py`；禁写集与
  `DRW-0046` 相同（`.git/**`、`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、
  `reqdiscuss/**`、`run/supervisor/**`、`dispatch/**/dry-run.md`、`.codist/agents.json`）。

## 我确认没问题的点

- 两个任务都是 `fix-only`，没有新增模块、没有改里程碑、没有动 ADR/层/边/technology；声明的
  五个模块都是 `ARCH-0001` rev48 里既有条目，层与路径照抄 ARCH，不自创。
- 认领的 REQ/AC 都在 PRD rev47 的机器块里真实存在：评审桥 `REQ-182` / `AC-208`，督导面
  `REQ-174`/`AC-200`、`REQ-175`/`AC-201`、`REQ-178`/`AC-204`、`REQ-180`/`AC-206`、`REQ-181`/`AC-207`；
  scope 里的六条 REQ 与六条 AC 都被任务 traces 覆盖。
- 13 条债的复现路径都写成「只调既有公共入口」的用例，红步不 mock 被测判据；每条债的修法都
  来自只读审计给出的最小修法，不扩范围。
- 每个任务的 `done_when.fail` 都是 5 条「看着绿但不算过」的断言；`must_not` 都含禁改路径与
  「不许删既有断言」。
- 本图写面为零：不改 `drawings/`、不写账本、不注册；占位评审与 confirmation 由注册流水线补，
  补完 `--stage full` 才应只剩这两条机械项。
