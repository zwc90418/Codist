# DRW-0049 / T02 第二轮施工回执

## 结论

**`propose(repair)`，不申请验收。** 纯解析、CLI 接线、精确 JSON 断言、历史伪造夹具和实仓旧额度回放已验证。`Ledger.append` 的等值门未接，反例 B 的正式追加用例仍红；未跳过或弱化该用例。

## 阻塞与下一步

- **薄委派**：裁定要求改 `arch_headroom.validate_arch_section`，但图纸 rev6 §变更说明仅新增三处写集，当前派工又明确禁止改 `arch_headroom.py`。该文件未动，服务侧旧实现暂保留，不能宣称已收成单一判据。
- **追加门**：`_approve_ratchet` 已有核验后的事件前缀，但显式行限的 `non_exempt_max` 必须从已注册快照钉住的基线及实测源码算出。基线注册锚选择、快照与基线核验仍由 `arch_ratchet.load_registered_anchor` / `_fixed_baseline` 持有；它依赖 `Ledger`，反向导入会成环。`ratchet_inputs` 目前只提供文件读取、路径限制与哈希原语，不能替代注册核验。没有用下界 0、未核验的工作区基线、复制判据或延迟导入绕过。
- **请裁定**：授权 `arch_headroom.py` 仅做薄委派，并开放 `arch_ratchet.py` / `ratchet_inputs.py` 把已注册基线核验及下界输入提取到 IO 共享入口，接收已核验事件，不依赖 `Ledger`。随后让 CLI 和追加路径共享该入口，追加端在任何落盘前比较两个值并复跑反例 B。

## 改动与证据

- `arch_review.resolve_line_limit` 纯函数保留既有语义：缺省 400，显式值必须是非布尔整数且不低于 `max(1, non_exempt_max)`；非法段和非法值抛带 `fix` 的错误。CLI 用该函数，仍按原口径取基线下界。
- JSON 夹具精确比较整对象，含 `arch.line_limit: 400`。`limit=100000` 的伪造记录改从临时账本的历史事件夹具注入；回放拒绝和 600/800 上限断言不变。
- 实仓 `Ledger.verified_events()` 验证 seq 1418–1421、1424–1427 八笔均为 400，等于当前生效值；在各自记录时刻逐笔回放通过。独立解析 `ledger/current.jsonl` 复算同样的八笔，另有十一笔旧格式不含 `limit`。
- 实仓 rev55 锚下，直接枚举未入基线的源码复算下界为 408（`agents_config.py`）。仅替换读取的配置路径到临时文件，显式启用合法行限 408，再逐笔回放八笔均有效，未改实仓配置。缺省仍为 400；显式写 400 会低于 408，不把两种情形混为一谈。上述证明是读取与回放，不代表未实现的追加门已开启。
- 实测行数 / 上限：`agents_config` 408/410，`arch` 191/400，`arch_review` 342/400，`ledger_store` 520/534，`ledger_core` 1046/1052。`git diff --check` 通过。

入口 `py` 返回 `No installed Python found!`；以下以同一 Python 3.12.9 可执行文件代替，参数仍为 `-X utf8`，设置 `PYTHONPATH=src`、`PYTHONDONTWRITEBYTECODE=1`。

| 命令（略去解释器及 `-X utf8`） | 结果 |
|---|---|
| `-m unittest tests.test_m10_ratchet_config` | 8 过、1 失败；`test_appending_with_limit_different_from_configuration_is_rejected` 未抛 `PayloadSchemaError`，改前同样失败 |
| `-m unittest tests.test_m10_ratchet_engine` | 31 过 |
| `-m unittest tests.test_arch_cli_json` | 10 过 |
| `-m unittest tests.test_event_payload_shapes tests.test_arch_schema_versions tests.test_ledger_core_closure` | 46 过 |
| `-m unittest tests.test_m10_grant tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor` | 54 过 |
| `-m codist.arch check arch/ARCH-0001.md --json` | 退出 0；生效 400、无 block，1 条预算未校准 warning |
| `-m unittest tests.test_m10_ratchet_config.Config.test_real_pre_switch_approvals_keep_their_effective_limit` | 1 过；如上，直接读并核验实仓账本 |

## 既存失败

改动前后单独运行 `-m unittest tests.test_agents_config`，均是同样两条失败（共 6 条），**既存、非本任务引入**：

- `test_config_cli_resolves_current_to_project_root_from_other_cwd`：配置写入退出 3，返回 `E_INTERNAL: /agents.json: cannot write configuration`。
- `test_legacy_layout_readonly_unchanged_after_write`：配置写入退出 3，断言预期 0。

两次同工作区、同解释器、同环境执行；未使用 stash 或改写 Git，且本轮未改 `agents_config.py` 或这组测试。本轮未写实仓账本、ARCH、PRD、图纸、评审或项目配置，未启动评审或宿主 Goal。
