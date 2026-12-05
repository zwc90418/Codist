# T01 r3 施工合同（DRW-0055 / T01 / revision 1）

r2 评审（`astra.md`）**reject**：非 code 路由、`reuse` 隔离、未删断言、行数达标都 pass；剩 **2 P1 + 1 P2**，两条 P1 都是**可观察的行为变化**，与本图授权"不改既有行为"冲突。

## P1-1｜旧布局：直调兼容，正式运行必须仍拒

现状：`review_channel.py:377` 放行缺项、`:445` 非 code 中性返回，于是"合法 JSON 但缺必填字段（如某通道缺 `timeout_s`）"的旧配置，在**正式** `review run --type prd` 时两个阶段都不再拒绝；基线会在探针后由 `reuse` 严格报 `E_FIELD_MISSING`。

要修：**直调探针保持兼容**（`tests/test_worker_contract.py:2360` 那份省略 `name`/`timeout_s` 的 prd 夹具仍应通过），**正式运行必须拒绝**坏旧配置。判据是评审给的那对对照：**同一份旧配置，直调通过、正式跑拒**。

## P1-2｜平铺配置的 code 收据摘要必须与升级前一致

基线的平铺 `review` 会被广播到**全部类型**，`config_sha256` 对整个映射取摘要；现版只填 `code`，于是同一份平铺配置的 `config_sha256` 变了 → `review_channel.py:392` 再也匹配不到升级前的失败退避记录。

要修：同一份平铺配置在**升级前后命中同一条退避记录**（摘要不变）。注意两者要同时成立：非 code **不得**因此继承到 code 组（组解析与摘要口径可以分离——摘要保持基线口径，解析按类型）。

## P2｜AST 语句数必须回到 1940

`review_channel.py` 行数 1402→1402，但 AST 语句 1940→**1941**（`:373` 少一个 `Assign`，`:377` 多一个 `If` 和一个 `Return`）。合同要求"只准改写既有语句"，把净增的那条消掉。

## 硬约束

| 文件 | 现 | 上限 |
|---|---:|---:|
| `src/codist/review_channel.py` | 1402 | **1402（行与 AST 语句都不许增）** |
| `src/codist/agents_config.py` | 383 | 400 |

**禁写**：`tests/**`（本轮不许再改测试；若某测试确实错，回来 `propose`）、`prd/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`（除 `report-r3.md`）、`supervisor_*.py`、`channel_adapter.py`、`worker.py`、`review.py`、`.codist/agents.json`。不许手造 `reviewers.json`。

基线源码可用 `git show HEAD:src/codist/review_channel.py` / `git show HEAD:src/codist/agents_config.py` 取。

## 必跑证据

- **对照一**：同一份缺 `timeout_s` 的旧配置 → 直调探针通过（既有 worker 用例 182 全绿）＋ 正式 `review run --type prd` 拒绝 `E_FIELD_MISSING`。
- **对照二**：同一份平铺配置 → 升级前后 `config_sha256` 相同，且能命中同一条 `review.failed` 退避记录（写出实测值）。
- `tests.test_workers_contract` 182 全绿（1 skip）、`tests.test_agents_config`＋`test_review_channel`＋`test_review_run_path` 54 全绿、图纸 C-01..C-05。
- AST 语句数 1940（给出计数方法）、行数 1402。
- `drawing check --stage list` exit 0、`arch check` 只允许原有三条棘轮红。

## 回执

`dispatch/DRW-0055/T01/report-r3.md`。结论先行 → 两处改法与两对对照实测 → AST/行数 → 套件 → 未动项。
