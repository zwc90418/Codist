## 结论

**rejected**。启动拒绝的 `399` 仍能签出一笔额度；随后把配置改为合法的 `500`，不必重新批准，这笔额度就能让逐文件增长从红转绿。另有两处独立偏差：无注册锚时，工作副本可冒充历史豁免；有其他阻断项时，`arch check` 可能打印新行限，却报告按旧行限算出的增长结论。以下均为静态走读，未跑测试、未改文件。

## c6 / c7 / 追加门 / B-D / 分层

- **c6：不通过。** 文本和 JSON 都打印新值，历史基线也确实固定按 400 判定，没有重算。问题在逐文件复核：第一遍未传运行时行限；只要同时存在无关阻断，第二遍就直接返回第一遍的 findings。`src/codist/arch.py:91`、`src/codist/arch.py:118`、`src/codist/arch_register.py:220`、`src/codist/arch_ratchet.py:235`。
- **c7：不通过；类型和缺省分支通过。** 负数、字符串、布尔、浮点及低于所算下界的显式整数都会在启动时退出 2，并给出可执行的 `fix`。缺省 400 不比较下界，显式 400 要比较；有注册锚时，有非空 owner 且基线超过 400 的行正确豁免。漏洞是**没有注册锚**时改读工作副本，行的形状正确就能获得同样的豁免。`src/codist/arch_review.py:292`、`src/codist/arch.py:45`、`src/codist/arch_headroom.py:56`、`src/codist/arch.py:109`。
- **追加门：不通过。** 新写的等值检查确实发生在落盘前；但它证明的是“与配置字面值相等”，不是“该值已生效”。回放取批准值与当前值的较小者，只能防止扩大额度，不能使这笔原本不应签出的额度失效。`src/codist/ledger_store.py:45`、`src/codist/ledger_store.py:374`、`src/codist/arch_headroom.py:104`。
- **B-D：通过，限于各自声明的范围。** B 的红转绿只覆盖**新写**：配置 400、提交 401 被拒，账本字节不变；8 笔旧账的检查是兼容性证据，不是追溯等值门。D 的**占位**在追加和回放共用 `first_ratchet_allocation`，严格要求 `allocation.at < expires_at`；等于到期也不占位。这不等于禁止过期记录落盘。`tests/test_m10_ratchet_config.py:160`、`tests/test_m10_ratchet_config.py:207`、`src/codist/ledger_core.py:284`、`src/codist/ledger_store.py:35`、`src/codist/arch_headroom.py:167`。
- **分层：通过。** 新边是 `ledger_store → arch_review`；沿 `arch_review` 的导入没有回到 `ledger_store` 或 `arch_headroom`。`validate_arch_section` 只转发参数，没有第二份配置判据。追加与启动的差异来自传入的下界，不是解析器重复。`src/codist/ledger_store.py:14`、`src/codist/arch_review.py:14`、`src/codist/arch_schema.py:26`、`src/codist/arch_headroom.py:21`。

## 反例（若有，给完整序列）

1. **非法配置签出的额度，调高配置后实际放行。** 取无历史锚、实测 400 行的 `src/codist/example.py`，其他非豁免文件不超过 400；已有匹配、未到期、未撤销的常设授权，里程碑未关闭。① 显式设 `399`，`arch check` 因下界 400 启动拒。② supervisor 正常追加同文件 `from=400,to=405,limit=399`：等值，且常设上限为 `400 + 199 = 599`，事件落盘。现有用例恰好停在这一步。③ 不再追加，改配置为 `500`，文件增至 405 行。④ 启动下界 405 合法；固定 400 判出增长，但回放用 `min(399,500)=399`，上限仍是 599，且实测 405 不超过 `to=405`，于是消去增长 finding。去掉第二步的事件，同一文件仍红。`tests/test_m10_ratchet_config.py:168`、`src/codist/ledger_shapes.py:47`、`src/codist/arch_ratchet.py:247`。
2. **未登记行冒充 grandfather。** 在无注册锚、其余检查正常的早期 ARCH 仓中，令一个源文件实测 450 行，其余文件均不超过 400。① 显式设 `400`，没有豁免时应启动拒。② 只在 `arch/ratchet.json` 加入该路径的 `{"owner":"fixture","lines":450}`，不注册、不追加事件。③ 再检查：启动从工作副本取行并排除该路径；随后仓库棘轮也读同一副本，实测等于基线，不报增长。整个过程没有“已登记”这项事实。`src/codist/arch.py:49`、`src/codist/arch_ratchet.py:277`、`tests/test_m10_ratchet_config.py:46`。
3. **同一文件的增长结论被无关错误改变。** 取历史锚 450、实测 450，合法配置 600，按有效常设授权签 `from=450,to=651,limit=600`，再长到 651。① 普通检查按 600 复核：上限 900，增长通过。② 不改文件、配置或额度，在缺少评审占位的同一输入上改用 `arch check --placeholder`。第一遍按 400 得上限 650，报增长；占位门另报阻断，导致第二遍提前返回。此时输出仍写 `arch.line_limit=600`，却多报了本不成立的增长错误。应保留占位阻断，而不是改变该文件的判定。`tests/test_m10_ratchet_config.py:106`、`src/codist/arch_register.py:85`、`src/codist/arch.py:92`。

## 必须继续修的清单（标：AC-210 文本依据 / 超出文本）

1. **AC-210 文本依据：c1、c2、c7 及“只有有效分配内可增长”。** 保证启动不生效的显式行限不能签出日后可消费的额度；回归覆盖反例 1 的最后一步，而不只检查追加成功。`prd/PRD-0001.md:6280`。**超出文本**的是指定一定要在 `ledger_store` 内重扫基线；AC 约束结果，不指定实现。rev7 明许传 `0`，应先修正图纸裁定，不把遵图施工误判成漏实现。`drawings/DRW-0049.md:969`。
2. **AC-210 文本依据：c7 的“已登记”。** 配置下界只豁免有登记依据的历史行；无锚工作副本不能独自授予豁免。用相同 450 行分别覆盖未登记和已登记两种结果。`prd/PRD-0001.md:6280`。
3. **AC-210 文本依据：c1、c2、c6。** 让逐文件判定直接消费本次生效行限；加一个“有效增长额度与独立阻断并存”的用例，要求整体仍拒、但不误报增长。历史基线的固定 400 判据保留。`prd/PRD-0001.md:6280`。