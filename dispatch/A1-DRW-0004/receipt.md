# DRW-0004 rev6 收据（A①-7）

## 对象

| 项 | 值 |
|---|---|
| drawing | `DRW-0004` rev6 / `codist/drawing@7` |
| `drawing_hash` | `888d07746391f342c3ea6bf27433c18c1d8a4ef114247aac3d0f91d6c59c9393` |
| md sha256 | `bf4accdebfb2fa085e105af0b96569ecf9de68cbfff8c762e9bc29c70641c8df` |
| md bytes | 41999 |
| PRD pin | PRD-0001 rev33 / `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` |
| ARCH pin | ARCH-0001 rev19 / `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d` |
| confirmation | supervisor / `2026-11-18T01:33:00+08:00` / `operator@2026-11-18T00:02+08:00:A1-continue-DRW-0004#milestone-override` |

## 5 条 findings

| id | 处置 |
|---|---|
| F-01 P1 | W-02 目标改 `ledger_core#validate_payload`，负例断言 `E_SEGMENT_TAMPERED`；W-01 负例走 `codist.drawing` 真入口 |
| F-02 P1 | `close_drawing` 收口任务受理门 + `dispatch.once` 收口门 + `ownership` 移交门（里程碑收口/任务受理，损坏账本 fail-closed） |
| F-03 P1 | `closure`/`closure_model` 生产 `expect_code` 判定；未声明记 `code_undeclared`；红转绿/ case `ok` 不绕过 |
| F-04 P1 | T05 traces 与收据交付物补 `REQ-39` |
| F-05 P2 | 7 个模块 layer 按 ARCH rev19 改正，layers 补 `service` |

## 证据命令

| # | 命令 | 结果 |
|---|---|---|
| 01 | `py -m codist.drawing check --stage list drawings/DRW-0004.md` | pass，exit 0 |
| 02 | `py -m codist.review check --type drawing --root .` | records=ok，exit 0 |
| 03 | `py -m unittest discover -s tests -t .`（真仓库，督导注册 rev6 后） | 3038 tests，OK，exit 0 |
| 04 | `py -m codist.drawing check --stage full drawings/DRW-0004.md`（`%TEMP%` 副本） | pass，exit 0 |

## 干跑

21 个步骤 + C-02，全部 exit 0；原始输出 `dispatch/A1-DRW-0004/run/dryrun/`。
C-12/C-13 在 `close-cycle` 副本上跑，真夹具未被改写。

## 自评审

8 轮 codex（`gpt-6-astra`、`high`、只读）：
r1 4、r2 5、r3 2、r4 3、r5 3、r6 1、r7 1、r8 **0 / pass**。
记录：`reviews/DRW-0004.rev6.review.json`。

## 边界

- 没注册：本 worker 没有在真仓库跑 `--stage full`；督导已于 2026-11-18 02:00 注册 rev6（seq266）。
- 没 Git：没有 git 写命令。
- 没碰账本：本 worker 未在真 `ledger/current.jsonl` 追加事件（seq266 由督导写入）。
- 例外（已披露）：为真修 F-02/F-03 改了 `src/codist/{drawing,dispatch,ownership,closure,closure_model,scope_drift}.py`
  与 5 个测试文件；新增 `drawings/archive/DRW-0004.rev5.md` 供 rev5 引用链可核；`docs/PROGRESS.md`
  由工具 `plan --write` 刷新。
