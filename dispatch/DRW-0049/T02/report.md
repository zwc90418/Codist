# DRW-0049 / T02 施工回执

## 结论

**`propose(repair)`，不申请验收。** AC-210/c6、c7 和反例 D 有离线通过证据。反例 B 的回放断言通过，但追加等值门未实现，直接追加回归保留为红。实仓 ARCH 检查退出 0、无 block。未写实仓账本、图纸、架构制品、配置或 Git；未发起评审。

反例 B 卡在图纸的「不引入 io→service 静态依赖」与 R2：`ledger_store` 是 IO；`arch_headroom` 和注册基线读取权威 `arch_ratchet` 是 service。前者经 `grant` 已依赖 `ledger_store`，后者直接依赖 `ledger_store`。在 `_approve_ratchet` 内复用现有 resolver 会形成环；延迟导入并不能消除依赖环。要求调用者预装回调也不是所有 `Ledger.append` 的必经门。

建议授权把纯配置校验和已核验基线读取拆到无环边界，保留 `arch_headroom.validate_arch_section` 接口，再由 CLI 与 `_approve_ratchet` 共用 resolver。图纸目前禁止改 `arch_headroom.py`、`arch_ratchet.py`。还需授权更新 T01 的伪造分配夹具：旧用例用正式追加写 `limit=100000` 并要求成功；应改成正式追加被拒，伪造事件由历史夹具回放。

## 改动清单

| 路径 | 实测行数 | 改动 |
|---|---:|---|
| `src/codist/agents_config.py` | 408 / 410 | 放行 `arch` 并验对象；可选关键字回调原样传播异常。 |
| `src/codist/arch.py` | 191 / 400 | 读项目配置、计算非豁免下界、打印生效值或 `fix`，用非缺省行限复核逐文件增长。 |
| `src/codist/ledger_core.py` | 1046 / 1052 | 追加和回放共享的首笔判定只计入授权到期前的分配。 |
| `src/codist/ledger_store.py` | 520 / 534 | 未改；追加门待 repair。 |
| `tests/test_m10_ratchet_config.py` | 202 | CLI 和账本离线用例、八笔实仓分配回放、反例 B 红证据。 |

## c6 / c7 对照

- **c6 输出和用额**：600 在文本和 JSON 都可见；已批的历史锚从 450 增到 651 在 600 下放行，删配置后 400 下报 `E_ARCH_RATCHET_GROWTH`。配置 600 时，400 → 550 无分配仍红，追加有效分配才绿。固定 400 阈值、原基线字节和 `arch_review` 未改。
- **c7 启动拒与下界**：-1、字符串、浮点、布尔、显式 399 低于实测 400 都退出 2，带 `E_CONFIG` 和 `fix`。已登记且有 owner 的历史 450 行锚不抬高下界（实测 651，配置 600 仍可启动）。缺配置输出 400。
- **反例 B 回放**：历史 `from=400, limit=400, to=601` 在配置升至 401 后仍红，诊断 `allowed_to=600`。实仓 seq 1418–1421、1424–1427 的 8 笔均等于生效 400，并在各自记录时刻逐笔回放有效。
- **反例 D**：授权 10:00 到期；seq 2 在 10:01 记入，不占位（恰好 10:00 也不占）；seq 3 按 09:59 有效时点成功追加，回放选 seq 3。10:01 回放不授额。

## 证据

四条原命令均被 Windows 启动器拦住：

```text
py -X utf8 -m unittest tests.test_m10_ratchet_config
No installed Python found!
exit=112
py -X utf8 -m unittest tests.test_m10_ratchet_engine
No installed Python found!
exit=112
py -X utf8 -m unittest tests.test_agents_config tests.test_arch_check
No installed Python found!
exit=112
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
No installed Python found!
exit=112
```

改用本机 Python 3.12.9 可执行文件，设置 `PYTHONPATH=src`、`PYTHONDONTWRITEBYTECODE=1`。以下保留命令输出（省略含机器路径的 traceback 帧）。

```text
-X utf8 -m unittest tests.test_m10_ratchet_config
F.......
======================================================================
FAIL: test_appending_with_limit_different_from_configuration_is_rejected (tests.test_m10_ratchet_config.Config.test_appending_with_limit_different_from_configuration_is_rejected)
----------------------------------------------------------------------
AssertionError: PayloadSchemaError not raised

----------------------------------------------------------------------
Ran 8 tests in 4.244s

FAILED (failures=1)
exit=1

-X utf8 -m unittest tests.test_m10_ratchet_engine
...............................
----------------------------------------------------------------------
Ran 31 tests in 2.050s

OK
exit=0

-X utf8 -m unittest tests.test_agents_config tests.test_arch_check
F..F..E
======================================================================
ERROR: test_arch_check (unittest.loader._FailedTest.test_arch_check)
----------------------------------------------------------------------
ImportError: Failed to import test module: test_arch_check
ModuleNotFoundError: No module named 'tests.test_arch_check'

======================================================================
FAIL: test_config_cli_resolves_current_to_project_root_from_other_cwd (tests.test_agents_config.AgentsConfig.test_config_cli_resolves_current_to_project_root_from_other_cwd)
----------------------------------------------------------------------
AssertionError: Tuples differ: (3, 'E_INTERNAL: /agents.json: cannot write configuration\n') != (0, '')

First differing element 0:
3
0

- (3, 'E_INTERNAL: /agents.json: cannot write configuration\n')
+ (0, '')

======================================================================
FAIL: test_legacy_layout_readonly_unchanged_after_write (tests.test_agents_config.AgentsConfig.test_legacy_layout_readonly_unchanged_after_write)
----------------------------------------------------------------------
AssertionError: 3 != 0

----------------------------------------------------------------------
Ran 7 tests in 0.440s

FAILED (failures=2, errors=1)
exit=1

-X utf8 -m codist.arch check arch/ARCH-0001.md --json
{
  "findings": [],
  "warnings": [
    {
      "code": "W_ARCH_BUDGET_UNCALIBRATED",
      "severity": "warn",
      "path": "/drivers/7/calibrated",
      "message": "预算尚未校准"
    }
  ],
  "arch.line_limit": 400
}
exit=0

-X utf8 -m unittest tests.test_arch_cli_json
.........F
======================================================================
FAIL: test_valid_arch_outputs_two_json_keys (tests.test_arch_cli_json.ArchCliJsonTest.test_valid_arch_outputs_two_json_keys)
----------------------------------------------------------------------
AssertionError: {'findings': [], 'warnings': [], 'arch.line_limit': 400} != {'findings': [], 'warnings': []}
- {'arch.line_limit': 400, 'findings': [], 'warnings': []}
+ {'findings': [], 'warnings': []}

----------------------------------------------------------------------
Ran 10 tests in 4.117s

FAILED (failures=1)
exit=1
```

## 已知项

- `tests.test_arch_check` 施工前就不存在；`tests.test_agents_config` 两项写入测试施工前同一解释器下已报相同错误，不在本任务修复范围。
- 现存 `tests.test_arch_cli_json` 的双键精确断言与 c6 新输出冲突。建议由督导更正第三组证据入口并授权更新该断言。
- 注册器不在写集，CLI 对非缺省行限单独复核增长判定，未改注册路径。若授权扩写集，可通过 `arch_register.check_report` 一路传递行限，去掉第二次棘轮检查。
