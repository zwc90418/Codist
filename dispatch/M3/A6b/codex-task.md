# codex 只读评审 round 2：A6b 三图（已注册后的最终状态）

你是独立评审者。仓库根就是 `-C` 指定的目录；所有路径相对它。**只读**：不修改文件、不写账本、
不写 Git，也不要执行 `drawing check --stage full`（会写账本）；`--stage list` 也不要跑，用阅读判断。

## 本轮与 round 1 的差别（必读）

round 1（`dispatch/M3/A6b/codex.round1.md`）判了 1 条 P0：评审期间工作区出现了
`drawings/**`、`ledger/current.jsonl`、`dispatch/DRW-0001/T03/receipt.md` 的写入，与当时报告里
“未写 drawings/ledger”的表述冲突。round 2（`codex.round2.md`）在报告更新后仍判 1 条 P0：
`docs/PROGRESS.md` 与 5 个 `tests/*.py` 的督导改动没有出现在报告 §5。**该 P0 已修**：
`report.md` §0/§5/§6 现在逐项列出 `docs/PROGRESS.md`、5 个 tests、`close-cycle` fixture 的
owner 与时间（督导 05:57–06:06 的重收口/`@6` 测试适配/测试副作用），并明确“A6b/** 与
dry-run 之外的一切都不是施工会话写的”。

事实：**督导在 round 1 评审进行期间（2026-11-05T05:50+08:00）完成了三图注册**：

- seq153 `operator.override` + seq154 `drawing.validated`：DRW-0001 rev28，
  `drawing_hash=a7f24df236422f44681ee3cf36de80c044b091be14fde2acd9165dd14e26bc90`；
- seq155 override + seq157 validated：DRW-0002 rev25，
  `drawing_hash=db8a0d294ded62e996a98678dfdea53eca9530d3396932897a479db70aabb8c1`；
- seq156 override + seq158 validated：DRW-0003 rev16，
  `drawing_hash=f8293f35c46babb89d05530201188b20c197233dfc0d68d91f1f5fcfbf023234`。

注册由 `supervisor` 用 `operator@2026-11-05T02:40+08:00:authorize-M3-A6b#delegated-sign` 签，
不是施工会话写的；施工会话禁写 Git/账本，也不回滚督导的注册。`report.md` 已按事实重写
（§0、§2.1、§5 给出归因与 seq/hash 对照）。round 1 的 P0 是**评审时点的环境归因问题**，
不是候选内容缺陷；请按当前最终状态复核它是否已消解。

## 对象

- `dispatch/M3/A6b/DRW-0001.rev28.candidate.md`（对应 `drawings/DRW-0001.md` rev28）
- `dispatch/M3/A6b/DRW-0002.rev25.candidate.md`（对应 `drawings/DRW-0002.md` rev25）
- `dispatch/M3/A6b/DRW-0003.rev16.candidate.md`（对应 `drawings/DRW-0003.md` rev16）
- `dispatch/M3/A6b/report.md`、`dispatch/M3/A6b/T03-receipt-rev28.md`、三份 `dry-run.md` 的新增段

必看：三份候选与三份注册图、`drawings/REGISTRY.json`、`ledger/current.jsonl` 的 seq152–158、
`src/codist/drawing_arch_pin.py`、`drawing_schema.py`、`declarations.py`、`drawing_task.py`、
`drawing_relations.py`（dry-run 门）、`docs/DRAWING-CODES.md` §8.5、`arch/ARCH-0001.md`。

## 重点

1. **候选 = 注册块**：三份候选的机器块与 `drawings/DRW-000X.md` 的机器块去掉 `confirmation`
   后是否逐字段相同；`drawing_hash` 是否等于报告里的值；注册 `confirmation.by/drawing_hash`
   是否覆盖当前块；注册后 `check --stage list` 是否应 pass（报告 §2.1 的结论是否成立）。
2. **`@6`/pin**：三图 schema、`arch{ARCH-0001,3,42e3bd4f…}`、模块/层集合；0001 的
   `_ledger_recover` 修法（id、`path_prefix`、W-10/W-25、T02 `authority_of`、D-17 shape）；
   有没有漏改或改错语义。
3. **ref**：0002 EP-09/EP-10 → `{DRW-0001,28,EP-04}`、0003 EP-03 → `{DRW-0001,28,EP-02}`、
   0002 EP-11 → `{DRW-0004,5,EP-05}`；目标入口在对应已注册版本里是否存在、签名是否一致；
   EP-11 升 rev5 的理由是否成立；引用图无循环。
4. **T03**：D-05 覆盖 rev24/26/27/28、没有删原交付物；X-10 的 `run` 真实存在且真绑断言；
   `T03-receipt-rev28.md` 是否足以并入；report §1.3 对“14 条本来就全绑 run、TODO 已过时”的
   说明是否与文件一致。
5. **不缩范围**：对照机器块 diff，scope / tasks / steps / wiring / forbidden / 交付物 / AC /
   traces 有没有删或缩；新增 prose 段有没有夹带语义改动。
6. **报告归因**：`report.md` §0/§2.1/§5 对“本会话没写 drawings/ledger、督导已注册”的归因是否
   与 `git status`、账本 seq、`confirmation` 一致；`tests/fixtures/close-cycle/ledger/*` 被报告
   标为“非本会话、owner=supervisor、待恢复”，是否属实且不冒充候选证据。
7. **注册产物一致性**：`drawings/DRW-000X.revN.json`、`drawings/REGISTRY.json`、账本事件三者
   与注册图是否一致（只读核对，不跑 full）。

## 输出

- 第一行 `P0=n / P1=n / P2=n`。
- 逐条 `[P0/P1/P2] 文件:行 问题 → 建议`（同一类可合并）。
- 最后明确写“未发现未处置 P0/P1”或列出阻断项。
- 不要复述背景，不要修改文件，不要要求 worker 回滚督导的注册。
