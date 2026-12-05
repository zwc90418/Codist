# DRW-0016 / T07（rev4）：codist.review 唯一入口、type 闭集与能力表

你是本仓施工 worker。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。
本任务认领 **AC-152**（REQ-127）。`src/codist/review.py` 与 `src/codist/review_schema.py`
**都不存在**，`py -m codist.review` 现在直接 `No module named`。

## 一、合同（图里写死）

T07 的 3 条步骤证据：

```
C-01 red   py -m unittest tests.review.main.probe                              expect 1
C-02 green py -m unittest tests.test_m6_review.ReviewEntry                     expect 0
C-03 green py -m codist.review check --type drawing --root tests/fixtures/review/drawing  expect 0
```

AC-152 的四个 case 是 `tests.test_m6_review.ReviewEntry.test_c1` … `test_c4`（方法名就是 `test_c1`，不带后缀）：

- c1 `type=custom` 报不支持且**非零退出**；
- c2 四个合法 type（prd / arch / milestones / drawing）都能进入检查；
- c3 评审过程写入制品被拒（评审只读；只写报告文件）；
- c4 skill 里出现的每个子命令都真实存在（`doctor` 无漂移）。

**DRW-0019 rev4 的消费前置（必须按这个形状交付，否则那边的 T02 会停）**：

- `codist.review run --type <REQ-127 闭集> --artifact <仓库相对 POSIX 路径> --root <树根>`；
- `codist.review tick --root <树根>`；
- `--root` 是配置/账本/报告的唯一读取基（缺省 `"."`）；`--artifact` **不**从 root 解析
  （同一条命令换 root 只换被读的树，不换被评的字节）；
- 命令解析、type 闭集与能力表的权威在本任务（`review#main`）；**通道探针/退避/复用**的判定
  属 `review_channel`（DRW-0019/T02 的交付物，本轮不存在）：本任务用**惰性导入**调用它，
  并把需要的接口写进收据（函数名/签名/返回结构）作为 T02 的消费合同；
  模块或函数缺失时，run/tick **exit 2 并点名缺哪个接口**，不许抛裸 ImportError、不许静默放行。

## 二、交付物（D-01…D-05）

- `src/codist/review.py`（D-01）：七个子命令 `run / check / status / request / tick / argue / waive`；
  `type` 只认 `prd|arch|milestones|drawing`，`custom` 只留字段位、运行时明确报不支持；
  评审者只读（不得改制品或账本，只写报告文件）；`request/tick/argue/waive` 等事件由督导经
  `codist.review` **按同一张能力表（REQ-03）**落账；worker 不直接写账本。
- `src/codist/review_schema.py`（D-02）：type 闭集与子命令能力表的常量/校验；未知 type 与越权写入直接拒。
- `tests/test_m6_review.py`（D-03）：`ReviewEntry.test_c1` … `test_c4` 四条真断言
  （custom 拒绝 / 四 type 进入 / 写制品被拒 / skill 子命令存在）。
- `tests/fixtures/review/`（D-04）：合法与非法 type、只读反例的夹具；**目录已存在**
  （DRW-0019/T01 建了 `p2-debt/`），只新增子目录，不动已有的。
- `dispatch/DRW-0016/T07/receipt.md`（D-05）：逐条命令与退出码、能力表全表、
  对 `review_channel` 的接口合同、只读证据。
- `tests/review/main/probe.py`（red 探针，模块路径 `tests.review.main.probe`，含 `__init__.py`）。

## 三、硬规矩

1. 只写：`src/codist/review.py`、`src/codist/review_schema.py`、`src/codist/__main__.py`（FORWARD）、
   `tests/test_m6_review.py`、`tests/review/`、`tests/fixtures/review/`（只增不改）、
   `docs/capability-baseline.json`（见 §4）、`dispatch/DRW-0016/T07/`。
2. 不碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`skills/`（如 skill 需要改，写进 propose）。
   **不许对真实仓库根跑 `codist.closure check`**。
3. 不 Git；不伪造证据；`gates.log` 只许命令/工具追加（`out=` + sha256、`ANNOTATION` 不写精确时刻）。
4. 不许用 skipTest/空断言；不许让 `custom` 静默通过或落到默认 type；不许让评审写制品或账本。
5. 报告只能在评审产物落盘后写（`report.md` 首行 `STATUS: done`；未完成写 `blocked.md`）。
6. 卡住写 `dispatch/DRW-0016/T07/propose.md`：`propose(repair|fix-only|continue)` + 理由。

## 四、能力表联动（允许的 docs 例外）

新增 `codist.review` 会让 `tests/test_code_capability_trace.py` 失败。允许在
`docs/capability-baseline.json` **追加**条目（模块 + 七个子命令 + 各旗标，`claimed_by=AC-152`、
`owner=supervisor`、`due=M6`），**不许删改既有条目**，同步 `ratchet.total`，并显式更新
`tests/test_code_capability_trace.py` 的 `FROZEN_BASELINE_DIGEST` 与
`tests/test_capability_claim_binding.py` 的计数断言（只改计数）。

## 五、要读的文件

- `drawings/DRW-0016.md` rev4 的 T07（deliverables / must_not / traces）与 §4 的入口表（EP-08 是 review check）。
- `drawings/DRW-0019.md` rev4 的 §4.1「消费前置」与 W-03/W-04/W-05（它们依赖你的 run/tick 形状）。
- `prd/PRD-0001.md` 的 REQ-127 与 AC-152 原文。
- `src/codist/review_placeholder.py`，以及 `prd_schema`/`arch_schema`/`drawing_schema` 的常量风格；
  `src/codist/__main__.py` 的 `FORWARD`；`src/codist/doctor.py` 的 `--skills` 命令核对实现。
- `skills/codist-review/SKILL.md` 与 `skills/codist-router/SKILL.md`（c4 要核对的命令面在那里）。

## 六、证据（每条 `> run/NN-*.out 2>&1`，追加 `gates.log`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m unittest tests.review.main.probe                                        > run/01-red-probe.out 2>&1
py -m unittest tests.test_m6_review.ReviewEntry -v                            > run/02-review-entry.out 2>&1
py -m codist.review check --type drawing --root tests/fixtures/review/drawing  > run/03-check-drawing.out 2>&1
py -m codist.review check --type custom --root tests/fixtures/review/custom     > run/04-check-custom.out 2>&1
py -m codist.review status --root tests/fixtures/review/drawing               > run/05-status.out 2>&1
py -m codist.doctor --skills                                                  > run/06-skills.out 2>&1
py -m codist.drawing check drawings/DRW-0016.md --stage list                   > run/07-drawing16.out 2>&1
py -m codist.drawing check drawings/DRW-0019.md --stage list                   > run/08-drawing19.out 2>&1
py -m codist.prd check prd/PRD-0001.md                                         > run/09-prd.out 2>&1
py -m codist.plan --check                                                     > run/10-plan.out 2>&1
py -m codist.claims check                                                     > run/11-claims.out 2>&1
py -m codist.drawing registry rebuild --check                                 > run/12-registry.out 2>&1
py -m unittest discover -s tests -t .                                         > run/13-unittest-all.out 2>&1
```

口径：01 **exit 1**（红色收据）；04 必须 **非零**（custom 被拒）；其余全 exit 0。

## 七、自评审（必须）

`review-task-r1.md`：让评审者只读审查——①四个 case 是否逐条真判（custom 非零 / 四 type 进入 /
写制品被拒 / skill 命令存在）；②能力表是否真的在一处判定、越权写入是否拒；③run/tick 的形状是否
符合 DRW-0019 §4.1 的消费前置（`--type/--artifact/--root` 语义）；④惰性导入缺接口时是否 exit 2 并点名，
而不是裸 ImportError；⑤有没有让评审写账本/制品；⑥能力表只追加没删改。**评审者只读、不跑测试套件。**

```bat
Get-Content dispatch/DRW-0016/T07/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0016/T07/codex-r1.md -
```

P0/P1/P2 修完再复审，直到 0/0/0。

## 八、回执

- `dispatch/DRW-0016/T07/receipt.md`：能力表全表（子命令 × 允许的角色 × 是否落账 × 落哪种事件）；
  对 `review_channel` 的接口合同（函数名 + 签名 + 返回结构）；只读证据；退出码矩阵。
- `dispatch/DRW-0016/T07/report.md`（首行 `STATUS: done`）：结论、证据表、全量 `Ran/OK`、评审计数、已知边界。
- 写完 report 后给督导发：
  `py scripts/send_session.py --session-id session-5e9d7bf4-5488-4182-b7fd-4454d82028e6 --text "DRW-0016/T07 done: dispatch/DRW-0016/T07/report.md"`
