已完成 M9-PRD41 全部六处修正并升版 [PRD-0001.md](file:///F:/codist/prd/PRD-0001.md) 至 **rev41**，产物已落盘：[report.md](file:///F:/codist/dispatch/M9/PRD41/report.md)、[receipt.md](file:///F:/codist/dispatch/M9/PRD41/receipt.md)、[gates.log](file:///F:/codist/dispatch/M9/PRD41/gates.log)。

### 核心结果

- **规模与长度**：`rev 41 reqs 181 acs 207 max 300`（`REQ-172=300`、`REQ-179=300`，其余 M9 条款 235–299）。
- **零改动核对**：相对 [PRD-0001.rev39.json](file:///F:/codist/prd/PRD-0001.rev39.json)，前 171 条 REQ、前 197 条 AC 及全部 9 个其他顶层字段逐项相等（`True`）。
- **AC ↔ cases 一一对应**：`AC-198…AC-207` 共 **46** 条 case（新增 `AC-198 c6` 与 `AC-205 c5`），`criterion` `cN` 与 `verify.cases[*].id` 100% 匹配（`ALL_BIJECTIVE: True`）。
- **来源覆盖**：`codist.sources check --prd prd/PRD-0001.md` 退出 `0`（`codist：全部章节都有判定`）。
- **M9 条款校验**：`/requirements/171..180` 与 `/acceptance/197..206` **`0` block**（仅 46 条预期 `E_AC_UNREACHABLE` warn）。

### 需督导拍板的一处门禁发现（`propose(fix-only)`）

- **卡在哪个对象的哪条规则**：[PRD-0001.md](file:///F:/codist/prd/PRD-0001.md#L104) 的 `/revision`（`41`）在 `codist.prd check` 中除预期的 `E_CONFIRMATION_STALE`、`E_PRD_BASELINE_PIN`（及连带 109 条存量 `E_AC_UNVERIFIABLE`）外，额外命中 [prd_registration.py](file:///F:/codist/src/codist/prd_registration.py#L514-L520) 的 **`E_REVISION_NOT_MONOTONIC`**（`revision 必须是 40（已知最大版本 39）`），原因是 rev40 经 astra r2 判 `fail` 未在账本/注册表注册。
- **下一步建议**：按合同 worker 不自改版本号，保留 `revision: 41` 交付；建议督导在签名重钉前裁定将机器块 `revision` 回调为 `40`（版本记录注明 r2 修订），随后执行 `codist.prd confirm --resign`、重钉基线并复跑 `codist.prd check`（内存模拟确认除该版本号外内容级 block 为 `0`）。
