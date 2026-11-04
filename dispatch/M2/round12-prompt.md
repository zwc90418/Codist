# 只读复审任务（round12）：codex round11c 判定的四条 P1-1 是否全部关闭

你在 `F:\codist`（codist 施工链工具仓库）做**只读**复核。不要写任何文件、不要改账本、不要跑会落盘的命令；
只读文件 + 只读命令（`git log/show/diff`、`py -m codist.drawing audit ...`、`py -m codist.drawing check ... --stage list`、
`py -m codist.ledger verify --full`、`py -m codist.closure check --milestone M2`）。`py` 是真实 3.12 解释器，
每个 `py -m codist.*` 前需要 `$env:PYTHONPATH="F:\codist\src"`。

## 背景

上一轮（round11c）的判定是：**P0=0、P1=1、P2=0**，那 1 条 P1 是 codex round10 的 P1-1 残留——
`DRW-0002` 的 EP-11（`{python} -m codist.milestones check`）以 `created_by:"T05"` 声明创建者，
而这条命令的创建者应是 `milestones` 模块的现属主 `DRW-0004` 的 T04。round11c 同时明确说
“`audit` 0 不代表 EP-11 那条人工判定关闭”。

round12 的动作（operator 2026-11-04T20:35 选 A，原话“派吧，彻底收口M2”）：

1. `DRW-0004` rev4（`operator.override` seq 139 / `drawing.validated` seq 140，`drawing_hash=3c63285b…`）
   补 `EP-05 = {python} -m codist.milestones check`（`created_by:"T04"`、`kind:"cli"`、`e2e` 同串、**不新增 wiring**）。
   同版还按注册门禁做了两件机械改动：`@4` → `@5`（首次注册只能 `@5`）、PRD rev16 → rev17
   （新 revision 必须钉最新已注册 PRD）；集成任务 T05 追加只读步骤 C-11 原样跑 EP-05 的 e2e。
2. `DRW-0002` rev24（seq 141/142，`drawing_hash=641481f1…`）把 EP-11 改成
   `ref{drawing_id:"DRW-0004", revision:4, entrypoint:"EP-05", reason:"…"}`，删掉 `created_by`/`invoke`。
3. M2 第 3 次收口：`milestone.closed` seq 143（`evidence_digest=26f17654…`），旧 seq 108/134 保留为历史。

## 请逐条回答（每条给“已关闭 / 未关闭 + 证据位置”）

1. **EP-09**（`DRW-0002`，`{python} -m codist.plan --check`，`ref{DRW-0001,25,EP-04}`）：是否还以本图任务声明创建者？
   引用链最终 `invoke` 是什么？步骤 `T01/C-02`、`T04/C-05`、`T10/C-02` 是否解析到它？
2. **EP-10**（同图，`ref{DRW-0001,25,EP-04}`）：同上；并回答它是否与 `DRW-0001` rev25 EP-04 逐字同签名。
3. **EP-03**（`DRW-0003`，`ref{DRW-0001,25,EP-02}`）：是否还以本图任务声明创建者？`DRW-0003` 的 audit 是否 0？
4. **EP-11**（`DRW-0002`，现为 `ref{DRW-0004,4,EP-05}`）：创建者现在从哪张图读、是哪条任务？
   `DRW-0004` 的 EP-05 是不是**本图创建**的入口（它声明的 `milestones` 模块与 T04 的 `authority_of` 是否成立）？
   `DRW-0002` 里是否还剩任何 `created_by`/`invoke` 与 EP-11 有关的残留？

## 还要回答三个判据问题

5. **`created_by` 语义是否还有代签**：全仓 9 张已注册图里，还有没有“入口 `invoke` 与另一张已注册图的入口
   逐字同签名、但本图既没声明/接收该 CLI 模块、也没有本图 wiring，却仍写成 `created_by`”的情况？
   请自己用 `py -m codist.drawing audit <ID>` 逐张验（`DRW-0001` 的 101 条是历史红线，不要求它变动）。
6. **引用链是否真的跑 `codist.milestones check`**：EP-11 的最终 `invoke`、它的 `e2e.cmd`、`T05/C-08`、
   `T10/C-19`、PRD 的 `AC-30`/`AC-62` 的 `verify.cmd` 是否**逐字**相同？
   有没有把 `check` 换成写账本的 `confirm`、或放宽 `_covers`（`src/codist/drawing_selfproof.py` 的 `_covers` 附近）？
7. **收口与账本**：`py -m codist.closure check --milestone M2` 是否 `ok:true`、`gaps:[]`、`event_digest_matches:true`？
   账本是不是 143 条、seq 108/134 是否原样保留、override 是否只有本轮 2 条（139/141）、
   `DRW-0001` 的 101 条与其他 M2 图是否无回归？`git log --oneline -3` 能看到本轮提交吗？

## 输出格式

先给一行结论：`P0=<n> / P1=<n> / P2=<n>`，并明确写 **P1-1 的四条（EP-09/EP-10/EP-03/EP-11）是否全部关闭**。
然后按上面 7 个编号逐条给“结论 + 证据（文件:行号或命令输出）”。
最后列“仍未处置的 P0/P1”。如果你认为某条没关，必须给出可复现的命令或文件位置。
