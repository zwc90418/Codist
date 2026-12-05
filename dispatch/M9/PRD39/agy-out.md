**结论（`STATUS: blocked`）**：已按合同完成 [PRD-0001.md](file:///F:/codist/prd/PRD-0001.md) 的 rev39 写入（升版记录 + `revision: 38 → 39` + `REQ-172…REQ-181` + `AC-198…AC-207`，M1–M8 既有条款零改动，未整块重排）；新增 10 条 REQ / 10 条 AC **零 block**、`codist.sources check --prd prd/PRD-0001.md` 退出码 `0`。但验收命令 `codist.prd check prd/PRD-0001.md` 实测退出码 **`2`**，卡在两条超出 worker 权限/写集的督导专有规则，已按硬规矩落盘 [blocked.md](file:///F:/codist/dispatch/M9/PRD39/blocked.md)（未创建 `report.md`）。

### 阻塞原因（卡在哪个对象的哪条规则）

| 卡点 | 对象 | 规则/校验码 | 说明 |
|---|---|---|---|
| 1 | [PRD-0001.md](file:///F:/codist/prd/PRD-0001.md)（`/confirmation/digest`） | `check_consistency` → `E_CONFIRMATION_STALE`（block ×1） | `prd check` 默认 `--stage full` 核验确认摘要；合同禁止 worker 跑 `codist.prd confirm` 或改动 `confirmation`。 |
| 2 | [prd-contract-baseline.json](file:///F:/codist/docs/prd-contract-baseline.json)（`/prd`） | `prd_contract_baseline.evaluate` → `E_PRD_BASELINE_PIN`（block ×1）+ 连带既有 `E_AC_UNVERIFIABLE`（block ×109） | 现行基线钉死 rev38，升版后 109 条存量债无法降级为 `E_PRD_CONTRACT_DEBT` warn；合同限定只改 `prd/PRD-0001.md`。 |

> 只读内存模拟验证：若按 rev39 摘要更新 `confirmation.digest` 并将基线重钉至 rev39，block 数为 **`0`**（仅余 `E_PRD_CONTRACT_DEBT × 109` + `E_AC_UNREACHABLE × 35` 共 144 条 warn）。

### 关键核对摘要

- **结构与条数**：`rev 39 reqs 181 acs 207`，末 10 条为 `REQ-172…REQ-181`，最长 `statement` = **`300`**（[02-prd-counts.out](file:///F:/codist/dispatch/M9/PRD39/run/02-prd-counts.out)、[03-max-stmt-len.out](file:///F:/codist/dispatch/M9/PRD39/run/03-max-stmt-len.out)）。
- **10 条新 REQ 最终长度**：`REQ-172: 298`、`REQ-173: 294`、`REQ-174: 299`、`REQ-175: 230`、`REQ-176: 290`、`REQ-177: 202`、`REQ-178: 264`、`REQ-179: 234`、`REQ-180: 299`、`REQ-181: 170`（5 条超 300 原稿仅去反引号/空格/修饰词，零删判据；`AC-203`/`AC-207` 补齐 `c3` 标签以满足 `E_AC_CASE_UNBOUND`）。
- **`REQ-08 / REQ-11 / REQ-169` 指回句**：**均未加，因超长**（既有正文分别为 `300` / `294` / `294` 字符，追加任何 `REQ-17x` 指回句即超 300 上限）。
- **门禁结果**：`prd check` 退 `2`（`block=111`, `warn=35`，新 AC 占预期 30 条 `E_AC_UNREACHABLE`）；`sources check --prd` 退 `0`。
- **产物与边界**：仅改动受管文件 [PRD-0001.md](file:///F:/codist/prd/PRD-0001.md)（`+352 / -1`），未写 Git、未跑全量套件、未碰 `src/` / `tests/` / `docs/` / `reqdiscuss/`；产物见 [blocked.md](file:///F:/codist/dispatch/M9/PRD39/blocked.md)、[receipt.md](file:///F:/codist/dispatch/M9/PRD39/receipt.md)、[gates.log](file:///F:/codist/dispatch/M9/PRD39/gates.log)。

### 建议下一步（`propose: continue`，无需重派 worker）

1. 督导执行 `codist.prd confirm prd/PRD-0001.md --resign --by operator --authorized-by "<当次授权串>"`；
2. 督导按签名后的 rev39 `prd_hash` 重冻 [prd-contract-baseline.json](file:///F:/codist/docs/prd-contract-baseline.json)；
3. 督导复跑 `py -X utf8 -m codist.prd check prd/PRD-0001.md` 验 `exit 0`。
