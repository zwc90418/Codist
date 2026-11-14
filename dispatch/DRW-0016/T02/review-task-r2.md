# 复审（r2）：DRW-0016/T02 —— r1 的两条 P2 是否修好（只读）

你是同一评审者。r1 在 `dispatch/DRW-0016/T02/codex-r1.md`：**P0 0 / P1 0 / P2 2**。
本轮只修那两条 P2 与 r1 ① 里的一条观察，请核对「修好了没有、有没有引入新问题」。
**只读**：不改文件、不跑测试套件。允许 `git status/diff`、读文件、`Get-FileHash`、只读 `py -c` 一行探针。

## 0 变更范围（与 r1 相比）

- `dispatch/DRW-0016/T02/receipt.md`：**整篇重写**（旧的是 11-08 上一轮的内容）
- `tests/test_audit_fixes.py`：在 c6 末尾**只追加** `reviews/P2-DEBT.json` 的 `validate_p2` + `open_p2` 读回断言（:374-386）
- `dispatch/DRW-0016/T02/run_gates.py`：新增 `rerun` 与 `11idem` 两个模式（只追加日志）
- `dispatch/DRW-0016/T02/run/11-resign-copy.idempotent.out`：新增
- `run/gates.log`：追加了一条 `ANNOTATION`、`11idem` 行、重跑后的 `01`/`05` 行（未编辑任何旧行）
- `dispatch/DRW-0016/T02/review-task-r2.md`、`codex-r2.md`：本文件与你的输出
- `report.md`：按派工合同 §四.5「报告只能在评审产物落盘后写」，**在 r2 得到 0/0/0 之后**才写

## 1 两条 P2 的处置（逐条判：已修 / 未修 / 新问题）

### P2-1｜收据仍旧轮内容；c5 实际因缺 `scope`/reviewer 身份被拒，未证明缺轴导致拒绝

核对新 `receipt.md`：

- §2 是否有**边界**段落，逐字承认「c5 当前被拒的判据是四项事实（`scope`/reviewer 身份），不是三轴字段比对；
  三轴字段级校验属 T08 的 `codist/review@2`，本轮未证明」，并写明「不得把 c5 读成 @2 缺轴已被拒绝」；
- `tests/test_audit_fixes.py:254` 的 docstring 是否同文；
- §4 的证据表数字是否与 `run/gates.log` 的**最后一行**一致（01/05 有重跑，以末行为准）；
- 是否还有把「未证明」写成「已证明」的句子（逐表逐句核对，不要只看边界段）。

### P2-2｜11b 覆盖了 11 的同名输出，11 行的 sha256 无法复核

核对：

- `run/11-resign-copy.idempotent.out` 的 sha256 是否 = `2bca91281ceb675d5178bff4d6039e4310330f6fb242a692d01605daf1e71876`
  （= `gates.log` 第 14 行 `11` 的 sha256）；
- `gates.log` 的 `ANNOTATION` 是否只**追加**、未编辑旧行（`git diff -- gates.log` 应显示整文件为新增，
  或对未跟踪文件用「行数 + 内容」核对；旧 `11` 行是否原样仍在）；
- `run/11-resign-copy.out` 是否仍是**新鲜副本首签**（输出含「已写 confirmation」与「旧签名入账本历史」），
  与 `11b` 行的 sha256 一致；收据 §4 是否以 11b 为准并说清 `11`/`11idem`/`11b` 三者关系。

### r1 ① 的观察｜c6 的 P2 债只验手工 `debt_row`

核对 `tests/test_audit_fixes.py:374-386`：是否用**公开消费者**读回（`review_debt.validate_p2` 判形状 +
`open_p2` 从 `reviews/P2-DEBT.json` 读回未关闭条目），而不是再拼一个只在本测试里成立的形状。

## 2 回归复核（简短，不要重复 r1 的长分析）

1. c5/c6 仍走真实注册门、断言退出码/拒绝码/账本事件；c1…c4 与 `SignIdentity` 未被改弱
   （`git diff -- tests/test_audit_fixes.py` 应只有新增行）。
2. 探针仍断言「无授权 operator → 首条 `E_FIELD_OUT_OF_RANGE` + CLI 退 2」与「带授权来源 → 通过」。
3. C-04 仍**没有**在真实仓库跑：账本 240 条 / `prd.resigned` 10 条 / 夹具 sha256
   `5d8171d7…ae57fe` / `git status` 里 `ledger/`、`tests/fixtures/` 干净。
4. `src/` 仍无改动（`git status --porcelain -- src` 为空）；`receipt.md` 是唯一被替换的旧文件。
5. `run/*.out` 的 sha256 是否与 `gates.log` 末行逐一对得上（01、05 用重跑后的末行）。

## 3 输出格式

- 第一行：`P0: n / P1: n / P2: n`
- 有 finding：`P?｜文件:行｜事实｜修法（一句话）`
- 0/0/0 时再写一行 `APPROVED`，并用 3–5 行说明：两条 P2 各自「已修/未修」、你实际复算了哪些 sha256、
  哪些声明你核过原文。不要改文件、不要跑 `unittest`。
