**P0：0；P1：1；P2：1。不可以注册为 PRD-0001 rev34。**

| 项 | 结论 | 实测证据 | 残留 |
|---|---|---|---|
| 1. 改动面 | PRD 文件只有指定的四处变化。其余 151 条 REQ、全部 178 条 AC 逐字不变。 | 用 `git show HEAD:prd/PRD-0001.md` 取 rev33，与工作树分别解析机器块，按原顺序逐对象、逐字段比较，再用原文 diff 核对。四处为版本记录、`revision` 33→34、REQ-77 第二分句、`confirmation` 的三项值。见 `prd/PRD-0001.md:3`、`:94`、`:1045`、`:4918`。 | 无 |
| 2. 误判 | 新判据消除了共用验收命令造成的误拒，仍可能误拒两条独立义务。 | **实际例**：REQ-52 查闭集名称，REQ-53 查命令可解析性。两者锚点集合相同，AC-68、AC-69 运行同一条 `codist.prd check` 命令。旧第二判据会拒，新第二判据因 AC ID 集合不同而放行。见 `prd/PRD-0001.md:753`、`:766`。 | **P2**：设同一锚点分别要求「禁止依赖环」和「禁止反向依赖」，唯一一条联合 AC 分别断言两项，且只有这两条 REQ 引用它。新文本会拒；两条 REQ 已满足独占限定，因此该限定排除不了误拒。枚举当前 152 条 REQ，没有一对命中新第二判据。见 `prd/PRD-0001.md:1045`。 |
| 3. 可实现性 | 集合相等、非空和反向引用者均可计算。**属于 C5 未实现项**。 | `structural()` 只用归一化 `statement` 作键。把上行反例作为两条输入，实测返回 `[]`。图纸只写「结构重复 block」，TODO 明列分支缺口及 C5 接注册门，未把新分支记成已实现。见 `src/codist/prd_duplicates.py:27`、`drawings/DRW-0007.md:529`、`docs/TODO.md:864`、`docs/TODO.md:900`。 | C5 尚无此分支的执行证据。 |
| 4. 签名身份 | `by=operator`，授权来源与决定原文齐全，两项哈希复算一致。 | `authorization` 含 `operator@2026-11-18T19:05+08:00:REQ-77-clause#prd-rev34`，后接派工合同指定的决定原文。`at` 为 `2026-11-19T06:00:00+08:00`。独立调用 `confirmation_hash` 和 `prd_hash`，结果见表后。见 `dispatch/PRD-0001-rev34/prompt.md:21`、`prd/PRD-0001.md:4918`。 | `digest` 对应 PRD 落盘字段，`prd_hash` 对应收据记录。 |
| 5. AC-96 | 仍自洽。「不同锚点、不同验收的相似 REQ 不被误拒」验证的是**应放行的一侧**。 | 文本相似但归一化后不相等，两条结构重复分支都不命中。运行 `python -m unittest tests.test_duplicate_req`，2 项通过，退出码 `0`。测试夹具只有 ID 和正文，实际覆盖归一化相等与近似告警。见 `prd/PRD-0001.md:2894`、`tests/test_duplicate_req.py:8`。 | 该测试未验证 AC 集合独占，也未验证第 2 项反例。 |
| 6. 范围与基线 | 范围条目、各 REQ 的 `acceptance` 引用、`origin`、`source_refs` 均未改；冻结债务仍在。 | 基线文件相对 HEAD 无 diff，仍钉 rev33。用同一校验器复核，rev33 有 117 条 `E_PRD_CONTRACT_DEBT` 警告；rev34 有 **1 条 `E_PRD_BASELINE_PIN`、117 条 `E_AC_UNVERIFIABLE` 阻断**。两版另有相同的 3 条 `E_AC_UNREACHABLE` 警告。见 `docs/prd-contract-baseline.json:4`、`src/codist/prd.py:505`。 | **P1**：实跑 `python -m codist.prd check prd/PRD-0001.md`，退出码 **2**。注册入口使用同一判定，遇阻断即返回失败。见 `src/codist/prd.py:514`。 |

**rev34 哈希复算**

- `confirmation.digest` = `b0c30973235d30afaf8b2a4fedc54bf45311c8b16f631bc1789e03a561c2260f`，与 `prd/PRD-0001.md:4922` 一致。
- `prd_hash` = `190d9c46f06af080d6db40a018170a1d0bf96065bca8decaa07881e67c62e075`，与 `dispatch/PRD-0001-rev34/report.md:28` 一致。

**最小修复面**

逐项复核 117 条存量债后，按 rev34 的版本和哈希重新冻结 `docs/prd-contract-baseline.json:4`，保留仍成立条目的责任人与期限，再复跑同一条 `prd check`，以退出码 `0` 确认本次 P1 解除。