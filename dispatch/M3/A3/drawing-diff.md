# DRW-0004 rev4 → rev5 候选差异

- 基线：`drawings/DRW-0004.md`（rev4，`codist/drawing@5`，`drawing_hash` 前 8 位 `3c63285b`，已注册）
- 候选：`dispatch/M3/A3/DRW-0004.rev5.candidate.md`（rev5，`codist/drawing@5`，`drawing_hash` 前 8 位 `73fd1522`）
- 本轮**不直接改** `drawings/DRW-0004.md`；本文件只记录候选相对 rev4 的差异，由督导应用。
- `scope`（`REQ-39/73/74/75`、`AC-55/92/93/94`）、`prd`（`PRD-0001` rev17）、`milestone`（M2）、`tasks` 的 `traces`、`must_not`、`forbidden`、`handover` 全部未动。

## 1 顶层

| JSON 指针 | rev4 | rev5 | 理由 |
|---|---|---|---|
| `/revision` | `4` | `5` | 新注册版本；`@5` 不变（A5 才升 `@6`） |
| `/confirmation` | supervisor 代签（rev4 hash） | 删除 | rev5 必须由督导用 A3 的 override 授权重新签；候选不携带旧授权，避免把 rev12 的 `capability_ref` 冒充本轮授权 |

`drawing_hash`（去掉 `confirmation` 后重算）：`73fd15225fc6866f83d6af6f818187a10aafa2d5b4cfa3683906d798b0e911b6` 前 8 位 `73fd1522`。

## 2 EP-01：`--help` 换真实命令

| JSON 指针 | rev4 | rev5 |
|---|---|---|
| `/architecture/entrypoints/0/invoke` | `{python} -m codist.drawing --help` | `{python} -m codist.drawing check --stage list drawings/DRW-0004.md` |
| `/architecture/entrypoints/0/e2e/cmd` | 同上 `--help` | 同上 `check --stage list …` |
| `/architecture/wiring/0/e2e/cmd`（W-01） | 同上 `--help` | 同上 `check --stage list …` |

新命令真跑 `drawing.check_file(stage="list")`：解析机器块 → PRD 对账 → 语义检查，exit 0 才算过；不是 argparse 的 `--help`。`W-01.negative`（`close` 无参数 → 3）保持不变。

## 3 新入口 EP-06 / EP-07 与 W-08 / W-09

新增两条 `kind:"cli"` 入口，`created_by:"T03"`（`drawing` 模块与 `drawing#close_drawing` / `drawing#reopen_drawing` 的属主）：

- `EP-06`：`{python} -m codist.drawing close tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --capability-ref e2e --root tests/fixtures/close-cycle`
- `EP-07`：`{python} -m codist.drawing reopen tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --approved-by operator --capability-ref e2e --scope T01 --root tests/fixtures/close-cycle`

两条 `invoke` 与 `e2e` 逐字相同，`W-08`/`W-09` 分别接到 `drawing#close_drawing` / `drawing#reopen_drawing`，negative 为“缺参数 → 3”。两条入口的 `auth` 从 `"none"` 改成 `"operator"`：它们是 operator/督导授权动作，不是无授权 CLI。e2e 固定指向 `tests/fixtures/close-cycle`，**不会写真实 `ledger/`**；真实收口/重开用同一子命令把 `--root` 换成项目根。角色字符串由账本能力表判（`drawing.closed`→validator、`drawing.reopened`→supervisor），调用者身份认证不在本仓库内（见报告“已知边界”）。

## 4 T03：交付物、步骤、断言

| JSON 指针 | rev4 | rev5 |
|---|---|---|
| `/tasks/1/deliverables/0/shape` | 收口事件、冻结、重开 repair/fix 且需 capability_ref | 追加 `close`/`reopen` 子命令、reason/批准人/范围、写权去向 |
| `/tasks/1/declarations/authority_of` | `drawing#main`、`ledger_core#append`、`drawing_codes#Code` | 追加 `drawing#close_drawing`、`drawing#reopen_drawing`（W-08/W-09 的 to 端点） |
| `/tasks/1/steps/2` | — | 新增 `C-08 = {python} -m unittest tests.test_drawing_close_cli`，exit 0 |
| `/tasks/1/expected/1` | — | 新增 `X-02`（machine，run `C-08`，断言 exit 0） |
| `/tasks/1/done_when/evidence` | `["C-01"]` | 追加 `C-08` |

`T03.traces`（REQ-73/74/39、AC-92/93/55）一字未改；AC-93 的原验收命令 `tests.test_drawing_reopen` 仍在 `C-07`。

## 5 T05：集成 e2e 跟随新入口

| JSON 指针 | rev4 | rev5 |
|---|---|---|
| `/tasks/4/deliverables/0/shape` | 收口→冻结→重开→预算四组 e2e 收据 | 追加 close/reopen CLI 事件一组（五组） |
| `/tasks/4/steps/1/run/cmd`（C-02） | `{python} -m codist.drawing --help` | 与 EP-01 新 `e2e` 相同 |
| `/tasks/4/steps/9` | `C-11`（milestones check） | 保留；新增第 10/11 步 |
| `/tasks/4/steps/10` | — | 新增 `C-12` = EP-06 的 `e2e` |
| `/tasks/4/steps/11` | — | 新增 `C-13` = EP-07 的 `e2e` |
| `/tasks/4/expected` | X-01…X-06 | 追加 X-07（C-12）、X-08（C-13） |
| `/tasks/4/done_when/evidence` | C-01…C-05、C-11 | 追加 C-12、C-13 |

现有 C-01、C-03…C-11 的命令与编号未改；`T05.traces` 未动。集成任务因此覆盖 EP-01/02/03/04/05/06/07 的全部 `e2e`，不会触发 `E_INTEGRATION_NOT_LAST`。

## 6 与 rev4 相同的门

- 候选 `check --stage list --root <仓库根>`：`pass`，exit 0；`audit`：0 findings，exit 0。
- 新增/修改的命令都只用 `{python} -m …` + 仓库相对 POSIX 路径，无盘符、无 `~`、无 `..`。
- 不删 AC/交付物/步骤，不缩 scope，不放宽检查；`E_REOPEN_*` 只在重开事件存在时生效，DRW-0004 本轮没有重开事件。
- 督导应用步骤：把候选整份覆盖成 `drawings/DRW-0004.md` → 补 `confirmation`（`by:"operator"` 或带 A3 `capability_ref` 的 supervisor 代签，`drawing_hash` 用上面的 `73fd1522…`）→ `drawing check --stage list` 复跑 → `drawing check --stage full` 注册。
