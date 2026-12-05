# 补审 A：ARCH rev19 真评审 + 让「补审」成为被门消费的独立记录类别（清 HIST-P2-01）

你是本仓施工 worker。本轮两件事：给已注册的 **ARCH-0001 rev19** 补一次真实的 `codist/review@2`
评审；把「已注册版本的补审记录」变成**有门消费**的记录类别，清掉 `reviews/P2-DEBT.json` 的
`HIST-P2-01`。不 Git，不调 `ask_user_question`（无人值守；卡住写 `blocked.md`）。

## 事实

- `arch/ARCH-0001.rev19.md` 是 rev19 的注册快照（sha256 `d1bcb6e4f2e769c083352cb3a9ab00f349748326d96f4f682df2d72f443b4a2f`，
  90022 字节）。rev18 的评审记录 `reviews/ARCH-0001.rev18.review.json` 绑的正是它的快照
  `arch/ARCH-0001.rev18.md`（sha256 `246fc920…`）——两者同一套绑定口径。
- 账本 `arch.registered` rev19 的 payload 里：`prd{id:"PRD-0001",rev:33,hash:"133accf1…"}`、
  `arch_hash:"9377c816…"`；rev19 相对 rev18 是**pin-only**（只把 PRD pin 从 rev32 换到 rev33，
  组件/模块/ADR 逐字相同）。
- rev19 现在只有占位：`reviews/ARCH-0001.rev19.placeholder.json`，`REVIEW-DEBT` 第 22 条目
  `status: "placeholder"`。
- 注册门 `_check_pins` 只接受「当前最新已注册版本」的 pin，所以**历史版本补审**无法走注册门
  ——这就是 HIST-P2-01；要修成「独立记录类别 + 独立判定」，不是放宽注册门。

## 要做的事

### A. 真评审 ARCH rev19（不许自评）

1. 写评审题面 `dispatch/ARCH-REV19/review-task-r1.md`：被评对象是 `arch/ARCH-0001.rev19.md`，
   上一版是 rev18；要求只读复核（pin-only 是否真的只动 pin、pin 值与 `arch.registered` 一致、
   有没有顺手改组件/模块/ADR、文档与账本是否自洽），并给出 P0–P3 分级。
2. 跑 codex（只读、不跑测试套件）：

   ```bat
   Get-Content dispatch/ARCH-REV19/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/ARCH-REV19/codex-r1.md -
   ```

3. 按 findings 修（若 reviewer 指出 P1/P2：能改文档就改，但**改完必须升 ARCH rev20，
   那是架构大改 → 写 `blocked.md` 停下，不许自作主张升版**）；修完再复审到 0/0/0。
4. 写 `reviews/ARCH-0001.rev19.review.json`（`codist/review@2` 形状）：
   - `type: "arch"`、`mode: "delta"`、`stage` 由 `codist.review check` 机器算出（别手填错的）；
   - `input.artifact = {kind:"arch", id:"ARCH-0001", rev:19, label, path:"arch/ARCH-0001.rev19.md",
     sha256:"d1bcb6e4…", bytes_len:90022}`；
   - `input.pins = [{kind:"prd", id:"PRD-0001", rev:33, hash:"133accf1…"}]`；
   - `coverage`：pin-only 变更的 REQ 面为空是**合法**的（写空的 `req_refs`/`ac_refs`/`tasks`，
     `anchors` 写这次评审实际读过的锚点），并在 `brief` 里写明「pin-only，无新增组件」；
   - `exits[]` 逐条抄真实命令与退出码；`materials` 是 `dispatch/ARCH-REV19/*` 与
     `arch/ARCH-0001.rev18.md`、`arch/ARCH-0001.rev19.md` 的 sha256；
   - `conclusion` 必须是 `pass` 或 `pass-with-notes`。
5. 用 `py -m codist.review check --type arch ...`（按 CLI 真实收缩方式）验证这份记录能过形状与三轴。

### B. 让补审记录被门消费（清 HIST-P2-01）

- 在 `codist.review_debt` 的 `check`/`validate` 里加**补审判定**：
  - 对 `REVIEW-DEBT` 每个条目，若存在 `reviews/<id>.rev<rev>.review.json` 且是 `@2` 记录：
    必须满足 ① `artifact.sha256` == 该 `(id,rev)` 注册快照字节的 sha256（快照路径按现有约定：
    `arch/<id>.rev<n>.md`、`prd/<id>.rev<n>.json`、`drawings/<id>.rev<n>.json`）；② `pins`
    == 该 `(id,rev)` **注册事件**里的上游 pin（不是最新 pin）；③ `coverage` 覆盖该版本注册事件的
    scope（arch 用 `component_count`/组件并集、drawing 用 `task_ids`+traces；pin-only 版本 scope
    为空且 `req_refs` 为空 = 合法）；④ `conclusion ∈ {pass, pass-with-notes}`。
    不满足 → `E_REVIEW_DEBT_UNCONSUMED`（block，不是 warning）。
  - 若没有 `@2` 记录：条目 `reason` 里必须至少有一个**真实存在**的证据路径（`reviews/…` 或
    `dispatch/…`），否则同样 `E_REVIEW_DEBT_UNCONSUMED`。
  - `status:"placeholder"` 的条目必须指向一份合法 placeholder 文档；`status:"reviewed"` 的条目
    指向 placeholder 视为不成立。
- 测试：`tests/test_review_debt_retro.py`（或既有 review_debt 测试模块）覆盖
  ①字节不符 ②pin 用了最新而不是注册时 ③coverage 空但 scope 非空 ④pin-only 空 scope 放行
  ⑤结论 fail 拒 ⑥prose 条目证据路径不存在拒。
- 跑 `py -m codist.review_debt check --root .`：允许中途暴露既有条目的证据路径问题，**如实报告**，
  不许为了让命令变绿而放宽判定；能修的（死路径、少写路径）可以只改 `reviews/REVIEW-DEBT.json`
  的 `reason` 文案让它指向真实文件，逐条在报告里列出来。

## 硬规矩

1. **只在范围内工作**：可写 `dispatch/ARCH-REV19/`、`reviews/ARCH-0001.rev19.review.json`、
   `src/codist/review_debt.py`、`tests/test_review_debt*.py`、`reviews/REVIEW-DEBT.json`（只改
   `reason` 路径文案与最后把第 22 条改成 `reviewed`，**不许删条目**）。不碰 `ledger/`、`prd/`、
   `drawings/`、`arch/`；不 Git。
2. **不伪造证据**；不把没跑的命令写成已跑；不手改账本。
3. **架构大改就停**：reviewer 若要求改 ARCH 内容 → 写 `blocked.md`（需要 ARCH rev20，属架构变更）。
4. **报告只能在评审落盘后写**；`gates.log` 只许工具追加。
5. **不自己关 P2 债**（除第 22 条按上面授权改 status）；其余由督导关。

## 证据

```bat
set PYTHONPATH=src
py -m codist.review check --type arch --root .            > run/01-review-check.out 2>&1
py -m codist.review_debt check --root .                   > run/02-debt-check.out 2>&1
py -m unittest tests.test_review_debt_retro -v            > run/03-retro-tests.out 2>&1
py -m unittest discover -s tests -t .                     > run/04-unittest-all.out 2>&1
py -m codist.ledger verify --full                         > run/05-ledger.out 2>&1
```

## 自评审

`dispatch/ARCH-REV19/review-task-r2.md`（对你自己写的记录与判定逻辑做一次只读复核）→
`codex-r2.md`；修到 0/0/0。

## 回执

`report.md`（`STATUS: done`）+ `receipt.md`：记录字段与快照哈希、`review_debt check` 前后差异、
每条被改的 debt 条目的理由、测试计数、评审计数、没碰的目录与「没 Git」。
