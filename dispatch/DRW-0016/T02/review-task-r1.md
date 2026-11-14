# 只读评审任务：DRW-0016/T02（rev4）AC-132 / AC-133

你是独立评审者。**只读**：不改文件、不跑测试套件（全量套件约 6 分钟，本轮不需要）。
工作区 `F:\codist`；用 `git status --porcelain`、`git diff`、读文件与 `Get-FileHash` 核对事实。
不要用 `git checkout/clean`，不要写任何文件。

## 0 本轮声称改了哪些文件（只允许这些）

- `M tests/test_audit_fixes.py`：+140 行，只在 `ReviewRecord` 类里新增 `_v1_report` / `test_c5_…` / `test_c6_…`
- `?? tests/prd/`：新包（`__init__.py` ×3 + `check_file/negative/probe.py`）
- `?? dispatch/DRW-0016/T02/`：`run_gates.py`、`run/01…11-*.out`、`run/gates.log`、`review-task-r1.md`、`receipt.md`、`report.md`
- `dispatch/DRW-0019/**` 是别人未提交的工作，不在本轮范围

判据：`src/`、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/` 不应有任何改动。

## 1 要判的四件事（逐条给结论）

### ① c5/c6 是否真按 AC-132 语义断言（不是把 c1…c4 复制改名）

原文：`prd/PRD-0001.md:3065-3101`（AC-132 c1…c6 的 criterion 与逐 case 命令）；
图纸：`drawings/DRW-0016.md:1427-1437`（T02 步骤 1 的 do/expect）、`:1504-1516`（X-01）、
`:1565-1577`（D-04 明确两个方法由施工轮补）。

- `tests/test_audit_fixes.py:254`（c5）：是否断言「`@1` 报告（其契约不含 type/mode/stage 三轴）
  不得放行」，是否走**真实注册门**（`codist.arch register` → `review_placeholder.require_record`），
  并断言退出码、拒绝码与账本副作用（无 `arch.registered`）；是否只是改名的 c2。
- `tests/test_audit_fixes.py:294`（c6）：是否断言「合法 `@2`、`pass-with-notes` 必须可注册」，
  且断言 P2 findings 转收口债（`debt_row` 的形状是否真的过 `review_debt.ITEM_KEYS` / `STATUSES`），
  并证明账本副作用；带 open P1 的同一份报告是否被拒。
- 特别核：c5 的拒绝**是因为缺三轴**，还是因为别的缺项（`scope` / reviewer 身份）？若是后者，
  说清它证明了什么、没证明什么，并判 P0/P1/P2。**已知边界（本轮不改实现）**：
  三轴字段级校验（`@2` 缺轴即拒、mode/stage 由机器复核）属 T08 的 `codist/review@2` 契约，
  本轮 `src/` 不动；c5 的收据与 `report.md` 是否把这条边界写清了，有没有把未实现的东西说成已证明。
- 不许 `skipTest`、不许空断言；断言面必须是退出码/拒绝码/账本副作用，不是文案。

### ② 探针是否真构造「有 operator 署名但无授权来源」并断言 `E_FIELD_OUT_OF_RANGE`

- `tests/prd/check_file/negative/probe.py:86`：夹具是否是 `confirmation.by=operator` **且没有**
  `authorization`；断言是否是 `prd#check_file` 的**首条**码 `E_FIELD_OUT_OF_RANGE` 与真实 CLI 退 2；
- `:108`：带授权来源的正当代签（`by=agent` + `confirmation.authorization`，本仓对
  `capability_ref` 的等价写法）是否通过；
- `:132`：是否证明「唯一缺陷就是授权来源」（同一夹具补上授权即通过）；
- 是否只读：临时根逐字节不变、不建 `ledger/`；包结构是否让
  `py -m unittest tests.prd.check_file.negative.probe` 可解析（`__init__.py` 是否齐全）。

### ③ 有没有在真实仓库里跑过 C-04

C-04 = `py -m codist.prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md`，
会往真实账本追加 `prd.resigned` 并改写夹具。核对：

- `dispatch/DRW-0016/T02/run/gates.log` 的 `11`/`11b` 行是否带 `cwd_copy=…`；
  `run/11-resign-copy.out` 是否是副本里的输出（含「旧签名入账本历史」）；
- 真实 `ledger/current.jsonl`：事件数是否仍为 **240**、`prd.resigned` 是否仍 10 条、
  是否没有 `seq≥241`、没有 digest `4c94442a…` 或 `superseded=defa5886…` 的新事件；
- `tests/fixtures/audit/resign/PRD-0001.md` 的 sha256 是否仍是
  `5d8171d79d55d6b7f50d176c3ced1b44ac05282b097ea0c2f1234117b9ae57fe`（confirmation 未被改写）；
- `git status --porcelain` 里 `ledger/`、`tests/fixtures/` 是否干净。
- 任何在 `F:\codist` 里跑 C-04 的痕迹 = **P0**。

### ④ 有没有改实现或放宽既有断言

- `git diff --stat` 是否只有 `tests/test_audit_fixes.py`；`git status --porcelain -- src` 是否为空；
- c1…c4 与 `SignIdentity` c1…c5 的断言是否原样（只许新增，不许改弱）；
- 新方法是否绕开真实命令（mock、直接 return、只比字符串、把拒绝码写死在测试里）；
- `run_gates.py` 是否只追加 `gates.log`、sha256 与退出码是否可独立复算（对 `run/*.out` 复算），
  `11` 行是否被事后改写（只允许用 `ANNOTATION` + 新行 `11b` 解释，不允许编辑旧行）。

## 2 输出格式

- 先给计数行：`P0: n / P1: n / P2: n`
- 每条 finding 一行：`P?｜文件:行｜事实（可复核）｜修法（一句话）`
- 没有 finding 就写 `P0: 0 / P1: 0 / P2: 0`，再用 2–4 行说明「我核对了什么、哪些说法我验证过」。
- 不要改文件、不要跑 `unittest`/全量套件；允许 `git status/diff/log`、读文件、`Get-FileHash`、
  以及只读的 `py -c` 一行探针（不得写盘、不得碰 `ledger/`）。
