## 结论

**rejected**。第 1、3 条已关。第 2 条只关住了启动时的配置下界：无注册锚时，最终增长检查仍可能把工作副本当成历史基线，使没有 `ratchet.allocated` 的增长通过。本轮仅静态走读，未跑测试、未改文件。

## 三条偏差

- **1：已关。** 非豁免文件实测 400、显式配置 399 时，启动和追加都调用 `effective_line_limit`；它把实测下界 400 交给同一个解析器，399 被拒。追加将拒绝转为 `E_LEDGER_SCHEMA`，发生在切段、写事件和更新 HEAD 之前。先合法调高、签出分配、再调回是合理路径：调回值若已不合法，启动先拒；若合法，回放取批准值与当前值的较小者，不能保留较高额度。见 `src/codist/arch.py:47`、`src/codist/ratchet_inputs.py:289`、`src/codist/arch_review.py:301`、`src/codist/ledger_store.py:40`、`src/codist/ledger_store.py:237`、`src/codist/arch_headroom.py:114`。
- **2：未关。** 有锚时，事件钉住的正文快照、机器块、marker 指向的基线快照，以及工作副本的 SHA 均有核验；单改工作副本或快照不能通过。无锚时，**配置下界**也确实用空集。但后续 `check_repository` 在 `marker is None` 时重新读取 `arch/ratchet.json` 作为**增长基线**，绕过了这个限制。见 `src/codist/ratchet_inputs.py:197`、`src/codist/ratchet_inputs.py:204`、`src/codist/ratchet_inputs.py:215`、`src/codist/arch_ratchet.py:277`。
- **3：已关。** 首遍 `check_report` 已处于运行时行限上下文；逐文件回放使用该值，占位门只 `extend` 自己的 findings。对锚 450、配置 600、有效分配到 651 的例子，实测 451 或 651 时只有占位阻断；实测 652 超过分配终点，真实增长阻断与占位阻断并存。见 `src/codist/arch.py:54`、`src/codist/arch_headroom.py:156`、`src/codist/arch_ratchet.py:250`、`src/codist/arch_register.py:85`。对应断言在 `tests/test_m10_ratchet_config.py:172`。

## 顺带两条

- **ledger_store 缩减：安全。** 段扫描、验链和 HEAD 读取抽到 `VerifiedLedgerReader`，写端通过继承复用。越权仍先留痕；合法追加仍在锁内读取已验证历史、审批，再切段、写事件、更新 HEAD。见 `src/codist/ratchet_inputs.py:93`、`src/codist/ledger_store.py:72`、`src/codist/ledger_store.py:207`、`src/codist/ledger_store.py:219`、`src/codist/ledger_store.py:237`。
- **ratchet_inputs：行限是单一入口，基线判定存在第二权威。** 配置 JSON 没有两套解析器：实际依赖方向是 `agents_config` 导入共享解析函数，而不是反过来；行限语义仍归 `arch_review.resolve_line_limit`。分叉在于“哪些行算已登记基线”：启动与增长检查各自选择输入，无锚时给出不同答案。见 `src/codist/agents_config.py:18`、`src/codist/ratchet_inputs.py:271`、`src/codist/ratchet_inputs.py:292`、`src/codist/arch_ratchet.py:277`。

## 反例（若有）

取现有夹具的早期 ARCH：无注册锚、无分配，源文件从 400 增至 450 行，**保持缺省配置**。没有工作副本条目时，固定 400 棘轮应报 `E_ARCH_RATCHET_NEW`。现在只给 `arch/ratchet.json` 加入该路径的 `{"owner":"x","lines":450}`，其余输入不变：

1. 缺省 400 按 c7 合法，启动不比较显式配置下界。见 `src/codist/arch_review.py:298`。
2. 增长检查读入未登记的 450，把路径列为已有基线；实测 `450 == 450`，既不报未登记超限，也不报基线增长，无须经过额度回放。见 `src/codist/arch_ratchet.py:277`、`src/codist/arch_ratchet.py:232`、`src/codist/arch_review.py:340`。

现有负例显式配置了 400，因此在 `E_CONFIG` 就结束，没有走到这条分支。见 `tests/test_m10_ratchet_config.py:137`。

## 必须继续修的清单

- **AC-210 文本依据：** c7 只豁免**已登记**历史基线，并明确缺省 400 仍有效；同条末句禁止存量无有效分配增长。让最终增长检查在无注册锚时也使用空基线，并补一条对照回归：缺省配置、无锚、无分配时，只改工作副本不得使 400→450 的增长由红转绿。**不要**通过拒绝缺省 400 来绕开反例。依据：`prd/PRD-0001.md:6280`。
- **超出文本：** 不要求把配置解析函数搬回 `agents_config`；模块位置不是本次拒收理由。