# DRW-0016 / T02（rev4）：评审记录可核 + 签名身份绑定——补完最后两个缺口

你是本仓施工 worker。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。
本任务认领 **AC-132 / AC-133**（REQ-108 / REQ-109）。**绝大多数实现早已存在**，本轮只补 D-04 里
明确写着“由施工轮补”的两个测试方法与一条探针，并把 5 条步骤证据跑绿。

## 一、现状（我实测）

| 证据 | 命令 | 现状 |
|---|---|---|
| C-01 | `py -m unittest tests.test_audit_fixes.ReviewRecord` | **绿，但只有 4 个方法**（c1…c4） |
| C-02 | `py -m unittest tests.test_audit_fixes.SignIdentity` | 绿（5 个方法） |
| C-03 | `py -m unittest tests.prd.check_file.negative.probe` | **红**：`tests/prd/` 整棵不存在 |
| C-04 | `py -m codist.prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md` | 见下面「禁忌」 |
| C-05 | `py -m codist.prd check prd/PRD-0001.md --stage list` | 绿（exit 0） |

PRD 里 AC-132 的 c5/c6 是：

- `c5` = `tests.test_audit_fixes.ReviewRecord.test_c5_incomplete_axes_rejected`（缺 type/mode/stage 任一轴的 @1 记录必须拒）
- `c6` = `tests.test_audit_fixes.ReviewRecord.test_c6_pass_with_notes_registrable`（合法 @2、pass-with-notes 必须可注册）

## 二、要做的事

1. **在 `tests/test_audit_fixes.py` 的 `ReviewRecord` 类里补两个方法**，名字逐字为
   `test_c5_incomplete_axes_rejected`、`test_c6_pass_with_notes_registrable`；
   写法照同类 c1…c4（构造记录 → 调 `review_placeholder.require_record` / 注册门 → 断言退出码与副作用），
   不许 skip、不许空断言。语义按 PRD AC-132 原文与 `review_placeholder.require_record` 的现有判据。
2. **新建 `tests/prd/check_file/negative/probe.py`**（连同每层 `__init__.py`），
   让 `py -m unittest tests.prd.check_file.negative.probe` 能解析并 exit 0。
   探针内容：构造一份 **operator 署名但没有授权来源** 的 PRD 夹具，断言 `codist.prd check`
   （或直接调 `prd#check_file`）以 exit 2 拒绝、首行码 `E_FIELD_OUT_OF_RANGE`；再断言
   “带 capability_ref 的正当代签”通过。只读，不写仓库账本。
3. **5 条步骤证据全绿**（C-04 见禁忌），并跑门与全量套件。

## 三、禁忌：C-04 不许在仓库里跑

`py -m codist.prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md` 会
①往**真实账本**追加一条 `prd.resigned`（对象 PRD-0001 rev1），②改写
`tests/fixtures/audit/resign/PRD-0001.md` 的 confirmation。上一轮有人误跑，只能靠恢复账本收场。

所以：**这条命令只在仓库副本里跑**——把仓库复制到 `%TEMP%\t02-copy`（排除 `.git`、`__pycache__`），
在副本根目录按原命令跑（路径相对副本，等价同一命令），把输出与退出码贴进收据，并在报告里注明
“因该命令写入真实账本与夹具，证据取自仓库副本；收口时由督导用隔离执行补齐”。
**不许**在 `F:\codist` 里跑它；不许 `git checkout` 恢复夹具；不许手改 `ledger/`。

## 四、硬规矩

1. 只写：`tests/test_audit_fixes.py`、`tests/prd/`（新）、`dispatch/DRW-0016/T02/`。
2. 不碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`src/`（本轮不需要改实现）。
3. 不 Git（不 add/commit/reset/checkout/clean）。
4. 不伪造证据；`gates.log` 只许命令/工具追加（`out=` + sha256、`ANNOTATION` 不写精确时刻）。
5. 报告只能在评审产物落盘后写：`codex-r*.md` 存在前只写 `blocked.md`；`report.md` 首行 `STATUS: done`。
6. 卡住写 `dispatch/DRW-0016/T02/propose.md`：`propose(repair|fix-only|continue)` + 理由。

## 五、要读的文件

- `drawings/DRW-0016.md` rev4 的 T02（deliverables D-04/D-05、steps、done_when、must_not）。
- `prd/PRD-0001.md` 的 AC-132 / AC-133 原文（cases 的命令逐字）。
- `src/codist/review_placeholder.py`（`require_record`）、`src/codist/prd.py`（`check_file`/`confirm`）、
  `src/codist/prd_registration.py`。
- `tests/test_audit_fixes.py` 的 `ReviewRecord`（c1…c4）与 `SignIdentity`（c1…c5）写法；
  `tests/fixtures/audit/identity/`（越权代签的既有夹具）。

## 六、证据（每条 `> run/NN-*.out 2>&1`，按硬规矩 4 追加 `gates.log`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m unittest tests.test_audit_fixes.ReviewRecord -v            > run/01-review-record.out 2>&1
py -m unittest tests.test_audit_fixes.SignIdentity -v            > run/02-sign-identity.out 2>&1
py -m unittest tests.prd.check_file.negative.probe -v            > run/03-probe.out 2>&1
py -m codist.prd check prd/PRD-0001.md --stage list              > run/04-prd-stage-list.out 2>&1
py -m unittest discover -s tests -t .                            > run/05-unittest-all.out 2>&1
py -m codist.drawing check drawings/DRW-0016.md --stage list     > run/06-drawing16.out 2>&1
py -m codist.prd check prd/PRD-0001.md                           > run/07-prd.out 2>&1
py -m codist.plan --check                                        > run/08-plan.out 2>&1
py -m codist.claims check                                        > run/09-claims.out 2>&1
py -m codist.drawing registry rebuild --check                    > run/10-registry.out 2>&1
```

外加 `run/11-resign-copy.out`：在 `%TEMP%\t02-copy` 副本里跑 C-04 的原始输出与退出码。
口径：01/02/03/04/05/06/07/08/09/10 全 exit 0；11 期望 exit 0（副本里）。

## 七、自评审（必须）

`review-task-r1.md`：让评审者只读审查——①c5/c6 是否真按 AC-132 语义断言（不是把 c1…c4 复制改名）；
②探针是否真构造“有 operator 署名但无授权来源”并断言 `E_FIELD_OUT_OF_RANGE`；
③有没有在真实仓库里跑过 C-04（看 gates.log / run/ 证据）；④有没有改实现或放宽既有断言。
**评审者只读、不跑测试套件。**

```bat
Get-Content dispatch/DRW-0016/T02/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0016/T02/codex-r1.md -
```

P0/P1/P2 修完再复审，直到 0/0/0。

## 八、回执

- `dispatch/DRW-0016/T02/receipt.md`：两个方法 → `file:line` → AC-132 c5/c6 语义；探针断言清单；
  5 条步骤证据 + 副本 C-04 的退出码；全量 `Ran/OK`；没碰的目录；没 Git。
- `dispatch/DRW-0016/T02/report.md`（首行 `STATUS: done`）：结论、证据表、评审计数、已知边界。
- 写完 report 后给督导发：
  `py scripts/send_session.py --session-id session-5e9d7bf4-5488-4182-b7fd-4454d82028e6 --text "DRW-0016/T02 done: dispatch/DRW-0016/T02/report.md"`
