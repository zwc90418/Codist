# DRW-0016 / T02 收据（rev4）：AC-132 / AC-133（REQ-108 / REQ-109）

> 口径：本收据只记**可复跑的事实**。原始输出在 `run/*.out`，逐条命令/退出码/sha256 在
> `run/gates.log`（由 `run_gates.py` 追加，只追加不改写；同一编号出现多次时以**最后一行**为准）。
> 生成器：`run_gates.py`（`py dispatch/DRW-0016/T02/run_gates.py`）。

## 1 本轮改了什么（写盘范围）

| 路径 | 性质 | 内容 |
|---|---|---|
| `tests/test_audit_fixes.py` | 改（**只加** 154 行） | `ReviewRecord` 类内新增 `_v1_report`（:238）、`test_c5_incomplete_axes_rejected`（:254）、`test_c6_pass_with_notes_registrable`（:294）；c1…c4 与 `SignIdentity` 未改一个字 |
| `tests/prd/` | 新建 | `__init__.py` ×3 + `check_file/negative/probe.py`（136 行，3 个方法） |
| `dispatch/DRW-0016/T02/` | 新建/改 | `run_gates.py`、`run/01…11-*.out`、`run/gates.log`、`review-task-r1.md`、`codex-r1.md`、`review-task-r2.md`、`codex-r2.md`、本收据、`report.md` |

**没碰**：`src/`、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`reqdiscuss/`、`docs/`。
`git status --porcelain -- src prd arch drawings ledger reviews` 为空（见 §7）。**没做任何 Git 操作**
（无 add / commit / reset / checkout / clean）。

## 2 两个方法 → `file:line` → AC-132 语义

PRD 原文：`prd/PRD-0001.md:3065-3101`（c5/c6 的 criterion 与逐 case 命令逐字）。

| case | 方法 `file:line` | 断言了什么（AC-132 语义） | 证据 |
|---|---|---|---|
| c5 | `tests/test_audit_fixes.py:254` | `@1` 报告（历史 `codist/review@1` 形状，契约里没有 type/mode/stage 三轴）**不得放行**：真实 `codist.arch register` 门退 2、`E_REVIEW_RECORD_INCOMPLETE`、**无** `arch.registered`；把三轴逐字补上（`type=arch/mode=baseline/stage=S3`）仍退 2、仍无事件——「只补声明不能把 @1 变成放行依据」 | `run/01-review-record.out`（`Ran 6 … OK`） |
| c6 | `tests/test_audit_fixes.py:294` | 合法 `@2`（三轴 + `input` + `coverage`，未 stale、无 P0/P1）的 `pass-with-notes` **可注册**：注册门退 0、落**一条** `arch.registered`；同一份报告带 open P1 → 退 2、`E_REVIEW_NOT_PASSING`、无事件；P2 finding 落成收口债（`debt_row` 过 `review_debt.ITEM_KEYS`/`STATUSES`，且 `reviews/P2-DEBT.json` 条目过 `validate_p2` 并能被 `open_p2` 读回，:374-386） | 同上 |

两处都走**真实注册门**（`arch_register.register_file` → `review_placeholder.require_record`），
断言退出码/拒绝码/账本事件，不做 mock、不 skip、无空断言；不是 c1…c4 改名。

**边界（必须与结论同读）**：c5 在当前注册门上被拒的**具体判据是四项事实**
（`scope` / reviewer 身份等）不可核，**不是**三轴字段比对。三轴字段级校验
（`@2` 缺轴即拒、`mode`/`stage` 由机器复核）属 T08 的 `codist/review@2` 契约
（`review_schema` / `review_checks`），本轮 `src/` 不动，**未证明**。c5 证明的是
「`@1` 报告不得放行」这条操作判据；不得把它读成「`@2` 缺轴已被实现拒绝」。
（评审 r1 的 P2-1 正是这一点，已按此改写。）

## 3 探针：`tests/prd/check_file/negative/probe.py`

| 方法 `file:line` | 断言 |
|---|---|
| `:86 test_unauthorized_operator_signature_rejected` | 夹具是 `confirmation.by=operator` **且没有** `authorization`；`prd#check_file` 拒绝且**首条**码 = `E_FIELD_OUT_OF_RANGE`、severity=block；真实 CLI `py -m codist.prd check … --stage list` 退 **2**、stdout 第一条 finding 也是该码；临时根逐文件字节快照不变、不建 `ledger/`（只读） |
| `:108 test_delegated_signature_with_authorization_accepted` | 带授权来源的正当代签（`by=agent` + `authorization=operator@<时点或决定号>:<理由>`，本仓对 `capability_ref` 的等价写法）：`check_file` 零 finding、CLI 退 **0**、无 block finding、无身份拒绝码；临时根字节不变 |
| `:132 test_operator_without_authorization_is_the_only_defect` | 同一夹具补上授权来源后即通过 → 拒绝的原因就是「无授权来源」，不是别处连带报错 |

包结构齐：`tests/prd/__init__.py`、`tests/prd/check_file/__init__.py`、
`tests/prd/check_file/negative/__init__.py`，`py -m unittest tests.prd.check_file.negative.probe` 可解析。

## 4 证据（`run/gates.log` 是权威；退出码口径全 0）

| # | 命令 | 退出码 | out | sha256（末行） |
|---|---|---|---|---|
| 01 | `py -m unittest tests.test_audit_fixes.ReviewRecord -v` | 0（`Ran 6 … OK`） | `run/01-review-record.out` | `1baf2de2…5858b510` |
| 02 | `py -m unittest tests.test_audit_fixes.SignIdentity -v` | 0（`Ran 5 … OK`） | `run/02-sign-identity.out` | `b9a17af1…77e2c9a2` |
| 03 | `py -m unittest tests.prd.check_file.negative.probe -v` | 0（`Ran 3 … OK`） | `run/03-probe.out` | `420c1faa…bd092fd3` |
| 04 | `py -m codist.prd check prd/PRD-0001.md --stage list` | 0 | `run/04-prd-stage-list.out` | `63fb1528…1c0b6f5` |
| 05 | `py -m unittest discover -s tests -t .` | 0（`Ran 2745 … OK`） | `run/05-unittest-all.out` | `180f290f…16a5c243` |
| 06 | `py -m codist.drawing check drawings/DRW-0016.md --stage list` | 0（`pass`） | `run/06-drawing16.out` | `e0ba8b72…8475403` |
| 07 | `py -m codist.prd check prd/PRD-0001.md` | 0 | `run/07-prd.out` | `63fb1528…1c0b6f5` |
| 08 | `py -m codist.plan --check` | 0 | `run/08-plan.out` | `07c32765…7d03b7` |
| 09 | `py -m codist.claims check` | 0 | `run/09-claims.out` | `e3b0c442…7852b855`（空输出） |
| 10 | `py -m codist.drawing registry rebuild --check` | 0（109 条） | `run/10-registry.out` | `9c429deb…fec495ff` |
| 11b | `py -m codist.prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md`（**副本**） | 0 | `run/11-resign-copy.out` | `f73a9492…982ec2b0` |

C-04 口径：**没有在 `F:\codist` 里跑**。仓库复制到 `%TEMP%\t02-copy`（排除 `.git`、`__pycache__`），
在副本根按原命令跑；副本账本事件 240 → 241（seq=241 `prd.resigned`，rev1，
`confirmed_by=agent`，`superseded.digest=defa5886…`），并改写副本里的夹具。
真实仓库账本仍 240 条、`prd.resigned` 仍 10 条、无 seq≥241、无 `defa5886…`/`4c94442a…` 新事件；
`tests/fixtures/audit/resign/PRD-0001.md` 的 sha256 仍是 `5d8171d7…ae57fe`（未被改写）。
**收口时由督导用隔离执行补齐这条真实入口证据。**

`gates.log` 里 `11` 行是首次重跑时在「已重签过一次」的副本上产生的幂等重放（`已确认（未改动）`），
其输出文件后来被 11b 覆盖；`run/11-resign-copy.idempotent.out`（`11idem` 行，
sha256=`2bca9128…e71876`，与 `11` 行完全相同）是同一副本上同一条命令的逐字节重放，
`11` 行据此仍可复核；C-04 的收据以 **11b** 为准。（评审 r1 的 P2-2，已按此处理。）

## 5 全量套件

`Ran 2745 tests … OK`（施工前基线 2743；+2 = c5/c6；探针 `probe.py` 不在 `discover` 的
`test*.py` 模式内，由 C-03 单独点名跑）。耗时约 370s。

## 6 未证明事项 / 已知边界

1. **三轴字段级校验**：`codist/review@2` 的 `type/mode/stage` 缺失即拒、`mode/stage` 与机器算出值
   比对，属 T08（`review_schema` / `review_checks`）；本轮 `src/` 不动，c5 未覆盖这一层（见 §2 边界）。
2. **C-04 的真实入口**：本收据的 C-04 来自副本（命令会写真实账本与夹具）；真实仓库的入口证据
   由督导在收口时隔离执行补齐。
3. **P2 债的自动写入**：c6 证明「P2 finding 能落成合法收口债条目并被 `open_p2` 读回」；
   注册路径自动写 `reviews/P2-DEBT.json` 的消费者是 T12（W-33），本轮未接线。
4. **`run/` 里的 04/07 输出**含 `E_AC_UNREACHABLE` **warn**（AC-164 等命令的可解析性），
   `--stage list`/full 的退出码仍是 0；这些 warning 与施工前逐字相同，不是本轮引入。

## 7 没碰的目录 / 没 Git

```
$ git status --porcelain -- src prd arch drawings ledger reviews tests/fixtures
（空）
$ git diff --stat
 dispatch/DRW-0016/T02/receipt.md | 204 +++++++++++++++++++--------------------
 tests/test_audit_fixes.py        | 154 +++++++++++++++++++++++++++++
 2 files changed, 256 insertions(+), 102 deletions(-)
```

`receipt.md` 的 diff 是**整篇替换 11-08 旧轮收据**（同一路径）；`tests/test_audit_fixes.py` 是
**纯新增**（154 insertions / 0 deletions）。上面的 `git diff --stat` 是**定稿前快照**，
数字会随本收据自身的后续措辞改动漂移；以当场跑出的 `git diff --stat` 为准
（事实是：只有这两个文件有 diff）。

本轮没有 `git add/commit/reset/checkout/clean`；没有手改 `ledger/`；没有用
`git checkout` 恢复任何夹具。

## 8 自评审

- r1（`codex-r1.md`）：P0 0 / P1 0 / P2 2。
  - P2-1（收据仍旧轮内容、c5 的拒绝原因未写清）→ 重写本收据 §2 的边界，`report.md` 按合同在
    0/0/0 之后写。
  - P2-2（11b 覆盖 11 的输出）→ 新增 `11idem` 逐字节重放 + `ANNOTATION`，`11` 行可复核。
  - 同轮 ① 的观察（c6 的 P2 债只验手工 `debt_row`）→ c6 补 `validate_p2` + `open_p2` 读回。
- r2：见 `codex-r2.md`（0/0/0 后写 `report.md`）。
