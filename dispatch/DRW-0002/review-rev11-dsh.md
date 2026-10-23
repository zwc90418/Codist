**能派**：注册表门禁把 rev10 的 p1 解掉——rev11 已按 seq 57 登记，门禁只对尚未登记的首次注册要求 `@2`+六项，未来的新 revision 不能复用；剩余 5 条 p2 + 1 条 p3 都是收据/正文口径，可在 T01/T10 施工中先补，不再阻断派工。

机械基线已复核：入口固定 rev11/seq 57；重算 `cf86beab…` 与 confirmation、frozen json sha256 `6d1e45…` 一致；`drawing check` / `--stage list` 0，`plan --check` 0，`prd check` 0（24 warn），`sources check --prd` 0，`drawing check 0001` 0，`ledger verify --full` 0，`milestones check` 0；M1 32/32 REQ、40/41 AC（缺 AC-29）；`milestones propose --prd` 退 2；`.tmp-secret.txt` 不在工作树；六个旧红测试现均退 0；工作树干净。

**我上轮 9 条**：4 条真修对（T08 baseline、三份新文档进 OWNERS（33）、T04 X-02/X-03 绑定、T05/T10 版本与 C-16 编号）；4 条部分（计数：T02 33 对但 T03 仍写 12；正文 C 表：T06/T10 仍写 `doctor --json`；doctor 离线：机器 C 改对但 W-14 e2e 仍在；属主重复：规则①改对但 D-01/测试缺分支）；1 条 gate 方向改对（注册表门禁，`--require-checks` 边界留 p2）。自检脚本只扫机器块，所以“正文无残留”不成立。

| # | severity | 位置 | 现象 | 依据 | 建议修法 |
|---|---|---|---|---|---|
| 1 | p2 | [DRW-0002.md:1219](drawings/DRW-0002.md:1219)、[:1231](drawings/DRW-0002.md:1231)、[:3667](drawings/DRW-0002.md:3667)、[:3783](drawings/DRW-0002.md:3783) | 注册表门禁本身成立：已注册 rev11 重复校验放行，未登记的新首次注册缺检查器退 2。但 `--require-checks` 只在 T10 C-11 里对**已注册 rev11** 跑；D-03 只写“重复校验放行”，D-05 的 test_check_registry 只有两条断言（已登记放行、未登记缺检查器拒），X-03 说“少一项即退 2”却没有对应 C。若 `--require-checks` 只是“重申”注册表门禁，C-11 在缺一个检查器时也会 0，六项全挂上的唯一正面收据就是空的。 | D-03 `:1219`；D-05 `:1231`；T10 X-03 `:3667`；C-11 `:3783`；test_check_registry 断言只有两条 | 规定 `--require-checks` 不看注册表、任何 full 都要求六项；在 test_check_registry 加第三条“已注册 rev11 + 缺一项 → 2 E_CHECK_MISSING”，C-11 保留为正例。 |
| 2 | p2 | [DRW-0002.md:1071](drawings/DRW-0002.md:1071)、[:192](drawings/DRW-0002.md:192)、[:265](drawings/DRW-0002.md:265)、[:197](drawings/DRW-0002.md:197) | doctor 离线化没有覆盖完：EP-03 的 e2e 已是 `tests.test_doctor`（`:807`），T06/T10 的机器步骤也改了（`:2857`/`:3729`），但 W-14 的 wiring 正例仍是 `codist.doctor --json`（期望 0，依赖本机 DSH 凭据）；T06/T10 正文 C 表仍写 `codist.doctor --json`；T06 fail 仍写“环境不达标时没写 skip 记录”，与 `:506`“不存在 env-skips/skip 分支”相反。 | W-14 `:1071`；EP-03 `:807`；T06 C-03 `:192`；T10 C-05 `:265`；T06 步骤 `:2857`；T10 步骤 `:3729`；`:506` | W-14 正例改 `tests.test_doctor` 或带 `--credentials` 的离线夹具；T06/T10 正文 C 表同步；删 skip 记录句。 |
| 3 | p2 | [DRW-0002.md:134](drawings/DRW-0002.md:134) vs [:2012](drawings/DRW-0002.md:2012)、[:2032](drawings/DRW-0002.md:2032) | T03 正文仍写“本图 12 条记录逐条过 check”，机器块和 X-02 是 22 条；自检脚本只数机器块，没扫到这句。 | 机器 T03 D-02 22 条；X-02 22 条；DEC-04/自检 22 | 12→22，删掉手写计数。 |
| 4 | p2 | [DRW-0002.md:1561](drawings/DRW-0002.md:1561) vs [:369](drawings/DRW-0002.md:369)、[:2237](drawings/DRW-0002.md:2237)、[:1593](drawings/DRW-0002.md:1593) | 规则①/DEC-13 已写“没有移交条目且两图都声明同一模块才 E_OWNER_DUPLICATE”，但 D-01 的七步只写“也不在本图 modules 声明…才 E_OWNER_UNKNOWN”，没有 DUPLICATE 分支；X-01 只测 OWNERS 同路径两属主，没有“无移交 + 两图声明”的负例。实现者只读 D-01 会走到本图声明，不会报重复。 | D-01 `:1561`；规则① `:369`；DEC-13 `:2237`；X-01 `:1593`；当前 0001/0002 六模块靠 DEC-01 移交表解析 | 在 D-01 加“无移交且两图声明 → E_OWNER_DUPLICATE”；test_owner_handover 或 test_ownership 加一条无移交双声明负例。 |
| 5 | p2 | [DRW-0002.md:2563](drawings/DRW-0002.md:2563)、[:2601](drawings/DRW-0002.md:2601) | T05 D-04 说“AC-54/AC-30/AC-62 收据”，X-06 又说“AC-30/62 的字面 verify 只证旧门”；但本图没有任何 C 跑 `codist.milestones check`（AC-30/62 的 verify）。C-06 只是 `prd_revision scan --root close-bootstrap`。旧门实测 0，但收据不在本图证据里。 | D-04 `:2563`；X-06 `:2601`；全图 grep 无 `"cmd": "{python} -m codist.milestones check"`；`milestones check` 实测 0 | 给 T05 加一条 `{python} -m codist.milestones check` 期望 0（或明确把旧门交给收口轮，并删“收据”措辞），X-06 只保留 close-bootstrap。 |
| 6 | p3 | [DRW-0002.md:3049](drawings/DRW-0002.md:3049)、[:3052](drawings/DRW-0002.md:3052) | T07 X-04 的 `run` 只指 C-04（baseline-without-mustnot 负例），但 assert 还包含“正例在单元测试里放行”；正例在 C-01 `test_drawing_relations`，不在 run 里。 | X-04 `:3049`/`:3052`；C-04 `:3043`；C-01 `:3020` | 拆成 X-04（负例）与 X-07（正例），或让 run 同时指 C-01/C-04。 |

## 001 / M1：仍然不能 close

0002 rev11 完工 + 001 rev24 只是必要条件：

- **rev24 自身**：`DRW-0001.md:171` 仍钉 rev8；`confirmation.at` 05:40 晚于账本 seq 40 的 05:25:14；必须重钉 rev11、`@2`、真实时刻，注册后 `plan --write`。rev23 的 5 条 p1（forced `:1945/:2474`、C-17/C-18 `:2390/:2399`、b786728 见 issue-inventory:16）仍待 rev24。
- **L0**：0001 scope 仍有 REQ-06（M3，`:179`）且缺 AC-29（`:187-198`）；当前两图 32/32 REQ、40/41 AC。AC-29 必须由 rev24 补进 scope/traces/任务，并修 `milestones propose --prd`（实测退 2）。
- **L1**：0001 有 6 条 `expect_exit=1` 的 evidence（`:1001`/`:1296`/`:1474`/`:1692`/`:1863`/`:2040`），对应测试现均退 0，L1 复跑必红；AC-05 的 `capability.denied` 只有事件类型与能力表（`ledger_core.py:81,95`），全仓无写入点；`dispatch/M1/manual.jsonl` 与 `docs/closure/M1.json` 均不存在（后者是 AC-02/AC-61 的合法 ac_deferred 落点，需督导写）；DEC-22 的 12 条干净副本测试与 `.tmp-secret.txt` 轮换收据也未清。
- **L2**：`EVENT_TYPES` 31 类、无 `milestone.closed`（`ledger_core.py:49-85`）；REQ-56 在 M2，只有 DRW-0003 能写收口事件；DEC-10 只让 0003 在 M1 收口前注册/开工，**不产生事件**。所以 `milestone.closed` 仍是硬依赖，M1 不能由 0002+rev24 正式 close（operator.override 不是正式 closed）。

## 设计风险

- **注册表门禁：可接受**。rev11 seq57 已是注册表事实；新 revision 首次注册才要 `@2`+六项，未来不能复用。边界留 `--require-checks` 的 p2（见 #1）和 W-14 的 p2（见 #2）。
- **跨图符号重叠：可接受**。`authority_of` 只作引用，6 个模块按 DEC-01 移交表解析；但 D-01 缺 DUPLICATE 分支/负例（见 #4）。
- **码表扩容：可接受**。PRD rev11 的 AC-35 已改为“规模由代码常量决定”，T01 D-04 预登记终态码。
- **18 模块 > 15：可接受有期限例外**。DEC-07 有 owner、到期 2026-11-06、capability_ref 与理由；按并集 23 登记，不能声称满足 15。
- **`.tmp-secret.txt`：删除可接受，轮换未完成**。文件不在工作树，operator 轮换收据仍缺，是 M1 收口阻塞条件（DEC-05）。
- **AC-65：方案可接受，未验收**。T10 C-16 是真复跑；W-14 的 doctor 仍依赖本机凭据（见 #2），干净副本 12 条测试不在 AC-65 判据里。

## 如果只能改三处

1. **六项门禁的收据**（#1+#2）：`--require-checks` 改成不依赖注册表的强断言；`test_check_registry` 加“已注册 rev11 + 缺一项 → 2”的第三断言；W-14 的 e2e 改离线测试/凭据夹具，T06/T10 正文 C 表同步，删 skip 记录句。
2. **属主重复分支**（#4）：D-01 补“无移交 + 两图声明 → E_OWNER_DUPLICATE”，并加一条无移交双声明负例；现有 0001/0002 仍按 DEC-01 移交表解析。
3. **正文/收据一次同步**（#3+#5+#6）：T03 12→22；T05 补 `milestones check` 的 C 或明确交给收口轮；T07 X-04 拆成正负两条；删掉正文残留的 12/30/旧 C 命令。

全程只读，未改仓库任何文件。
