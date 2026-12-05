# 督导对 DRW-0019 rev4 的独立审图（2026-11-14 09:20）

**结论：通过，可进施工。** 验收依据是我自己的复跑，不是 worker 自述。
审的是"这张图能不能作为施工与验收的合同"，不是"它的实现是否已存在"。

## 1 我复核的机械事实（全部实测）

| 项 | 实测 |
|---|---|
| 注册 | 账本 seq240，`drawing.validated` rev4 / reason=repair，`drawing_hash 6ad86773…` |
| 图纸门 | `drawing check`（stage list 与 full）pass；`drawing audit` **0 findings** |
| registry | 109 条，`registry rebuild --check` exit 0 |
| 入口 | 16 → **7**；`invoke` / `e2e.cmd` 里 `-m unittest` = **0** |
| 负例 | 16 → **8**；`negative.cmd` 里 `-m unittest` = **0**；全部 exit 2；5 种已登记码 |
| covers | `W-01…W-08` 八条边 **全覆盖** |
| 步骤 | 27 步（8 red / 19 green）；red 仍是真测试、`expect_exit=1`；被引用的 `EP-01…EP-07` 无悬空 |
| case 认领 | `AC-27/c1…c4`、`AC-28/c1…c4` 八个 case id 都被步骤 `expect` 点名（AC-73 是 command 型，无 case） |
| scope | 12 AC / 8 REQ、milestone M6、T01–T03、traces 逐字段未动 |
| 其它门 | `prd check` exit 0（0 block）、`plan --check`、`claims`、`review_debt 22`、全量 **2604 tests OK** |
| 签名 | `confirmation.by=supervisor` + `capability_ref` 指向 grant；`drawing_hash` 与 registry/账本/`DRW-0019.rev4.json` 四处相等 |
| 占位 | `reviews/DRW-0019.rev4.placeholder.json` 形状合法（REQ-100） |

## 2 判断（为什么"通过"）

1. **入口跟着 `verify.kind` 走**：4 条 command AC 挂各自 PRD 原文命令；3 条 cases AC 挂
   `codist.review run/tick`（REQ-127 闭集）；**file / manual 的 5 条 AC 不挂 CLI**——
   这是最该改的一条，改对了：人工判据没有被伪装成可执行。
2. **负例可证伪**：8 条负例都是真 CLI、各自绑码、码能区分相邻边（不是 16 条挤 1–2 个码）。
3. **没有发明产品面**：命令出处逐条写了（AC 原文 / REQ-127 闭集 / 已实现子命令），
   `review run/tick` 的旗标还写死了对 DRW-0016/T07 的**消费前置**，并声明本图不改 `review.py`。
4. **没有偷改合同**：scope/milestone/任务 id/traces 一条没动，走 `amend --repair --of 3`。
5. **诚实边界**：人工 AC 记录、未登记码、T07 前置、M8 代码评审半边，都写进图与报告，没有冒充。

## 3 我留下的两条约束（不改图，写进派工）

1. **`codist.closure check` 是"会执行命令"的入口**：图里只允许 `--root <夹具根>`。
   对真实仓库根跑它会执行 PRD 证据命令（本轮 worker 就误跑过一次、触发 `prd.resigned`，
   已把账本恢复到"seq239 + 一条 seq240"，`git diff ledger/current.jsonl` 只有 1 行新增、
   `ledger verify --full` exit 0，可核）。**施工轮禁止对真实根跑 closure check**，
   收口时由督导单独执行并留证据。
2. **T02 依赖 DRW-0016/T07 的 `review run/tick`**：DRW-0019/T02 必须排在 T07 之后；
   若 T07 的命令面不接受 `--root`/`--artifact`，停下来 repair T07，不许本图绕。

## 4 审图者认为施工轮必须补的"活证据"

rev4 的 8 条负例现在是"声明"，施工轮要**逐条真跑**并把 `exit` 与 `stderr` 首行码贴进收据：
EP-01/02 与 W-01/02 属 T01，EP-03/04 与 W-03/04/05 属 T02，EP-05/06/07 与 W-06/07/08 属 T03。
只有真跑过，才算把"测试当入口"这个旧病治掉。
