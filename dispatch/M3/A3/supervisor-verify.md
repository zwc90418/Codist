# A3 督导复核（应用 + 注册后）

- 时间：2026-11-05T02:4x–03:0x（Asia/Shanghai）
- 轮次：A3（DRW-0004 rev5：REQ-74 + close/reopen + `--help`）
- 施工会话：`session-6279f6dc-fa22-4536-8611-e48c0f77cf03`

## 应用与注册

- 候选 `dispatch/M3/A3/DRW-0004.rev5.candidate.md` → `drawings/DRW-0004.md`。
- 候选标题“rev5 候选”改回 `DRW-0004 图生命周期`，所以实际 `drawing_hash` 由候选的 `73fd1522…`
  变为 **`713236ae6d2e7eac21ae4180b8c7a9e38692cf51b907e907b69789a074c6dadb`**（`confirmation` 已按此值签）。
- `operator.override` **seq 150**（scope `{drawing_id:"DRW-0004", revision:5}`）。
- `drawing check --stage full --require-checks` → `pass`，写 `drawings/DRW-0004.rev5.json`、`REGISTRY`，
  `drawing.validated` **seq 151**。
- 加了 `drawings/archive/DRW-0004.rev4.md`（从 `HEAD` 的 rev4 正文原字节复制）：否则 `DRW-0002`
  的 `ref{DRW-0004,4,EP-05}` 在 rev5 注册后拿不到原图 schema/wiring，会报
  `E_ENTRY_REF_RESOLUTION`（A3 codex 未覆盖到的真实回归，已修）。

## 复核

| 命令 | 结果 |
|---|---|
| `drawing check --stage list drawings/DRW-0004.md` | exit 0，`pass` |
| `drawing check --stage full --require-checks`（幂等复跑） | exit 0，`pass`，不追加事件 |
| `drawing audit DRW-0004` | 0 findings |
| 9 张图 `audit` / `--stage list` | 全 exit 0 / 0 findings |
| `drawing check drawings/DRW-0002.md` | exit 0（rev4 archive 修复后） |
| `py -m unittest discover -s tests -t .` | **Ran 1354 tests / OK**，exit 0（110.404s；`dispatch/M3/A3/fullsuite.supervisor.log`） |
| `ledger verify --full` / `plan --check` | exit 0 / 一致 |
| `closure check --milestone M2` | `ok:true`、`gaps:[]`、`event_digest_matches:false`（新增 3 条任务证据，A6b 重收口；不是缺口） |

## 边界与已知 P2

- `git status` 只有 A3 预期文件；无 `prd/**`、`reqdiscuss/**` 改动。
- codex（施工会话）最终 **P0=0 / P1=0 / P2=1**：`tests/fixtures/close-cycle` 是**一次性** e2e 模板，
  C-12/C-13 重复跑满 3 次重开会撞 REQ-39 预算。督导已把它重置到只剩 `drawing.validated` 的初始态，
  M2 closure 的 C-12/C-13 因此通过；**A6b 重收口前必须再重置一次**，否则会假报 `E_MILESTONE_NOT_READY`。
  这是登记在案的 P2（owner=supervisor），不阻断 A3；若要彻底修，需 rev6 把 C-12/C-13 改成临时副本，
  留到 A6b 或 M3 后评估。
- CLI 调用者认证仍属 M5；A3 只做到“候选 `auth:"operator"` + 回收必须账本 `operator.override`”。

## 结论

A3 通过督导复核，可提交并进入 A4。
