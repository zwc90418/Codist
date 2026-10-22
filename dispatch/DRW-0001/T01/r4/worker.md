# T01 worker 回执（DRW-0001 rev21）

- 执行器 / 模型：Codex / GPT-6
- 开始 / 结束：2026-10-23 00:52:59 / 01:05:24（UTC+08:00）
- 开工前 / 收工后均为：
  - 图纸：DRW-0001 rev21，`9b893d82ef2d491104d3354ab516af5d0d1b569b0c2321686a3cce7d5b7b85cb`
  - PRD：PRD-0001 rev8，`38f4e15cec7505876f3051e16eae72594a5c0ad18ddfad6a2717b60549aeed9e`
- 结论：completed
- Python：3.12.9；所有命令在仓库根执行，`PYTHONPATH=src`。
- 未运行 Git、联网或安装依赖；禁改路径内容未变。

## 步骤表

| n | id | 命令 | 期望退出 | 实际退出 | 通过 | 关键输出 / 备注 |
|---|---|---|---:|---:|---|---|
| 1 | C-00 | `python -m unittest discover -s tests -t .` | 0 | 0 | 是 | 245 条通过；新测试写入前保存基线 |
| 2 | C-01 | `python -m unittest tests.test_ledger_split` | 1 | 1 | 是 | 14 条预期失败；明确断言功能尚未实现 |
| 3 | C-02 | `python -m codist.ledger rotate --force --root tests/fixtures/replay` | 0 | 0 | 是 | 执行前 current 为 2064 字节、3 条注册事件；执行后新增归档段 |
| 4 | C-03 | `python -m unittest tests.test_ledger_split` | 0 | 0 | 是 | 原先同一份 14 条测试全部通过 |
| 5 | C-04 | `python -m unittest tests.test_watermark` | 0 | 0 | 是 | 4 条通过 |
| 6 | C-05 | `python -m codist.ledger verify --full --root tests/fixtures/replay` | 0 | 0 | 是 | 切段后全量校验通过 |
| 7 | C-06 | `python -m codist.ledger verify --full --root tests/fixtures/tampered` | 2 | 2 | 是 | 首行点名归档段与 seq=2 |
| 8 | C-07 | `python -m unittest tests.test_layers tests.test_ledger_read` | 0 | 0 | 是 | 14 条通过 |
| 9 | C-08 | `python -m unittest discover -s tests -t .` | 0 | 0 | 是 | 286 条通过 |
| 10 | C-09 | `python -m codist.ledger` | 3 | 3 | 是 | `E_USAGE` |
| 11 | C-10 | `python -m codist.ledger verify --bogus` | 3 | 3 | 是 | `E_USAGE` |
| 12 | C-11 | `python -m unittest tests.test_baseline_gate` | 0 | 0 | 是 | 5 条通过；实际运行基线 245 条 |
| 13 | C-12 | `python -m unittest tests.test_prd_register` | 0 | 0 | 是 | 17 条通过；覆盖空账本重建与半账本拒绝 |

C-01 traceback 摘录（文件路径转为仓库相对路径）：

```text
Traceback (most recent call last):
  File "tests/test_ledger_split.py", line 69, in setUp
    self.assertIsNotNone(
AssertionError: unexpectedly None : ledger_store.rotate/events/last/verify 尚未实现

Ran 14 tests in 0.001s
FAILED (failures=14)
```

C-06 stderr 首行：

```text
E_SEGMENT_TAMPERED: archive/segment-000001.jsonl seq=2: 第 2 条事件的 prev_hash 不连续
```

C-06 首次外层 PowerShell 返回 1；随后复跑，读取并透传 `$LASTEXITCODE`，确认 Python 原生退出码为 2。后续非零命令均原样透传原生退出码。

补充接线验证：no-ledger 夹具上的 rotate、verify 均退出 2，输出 `E_LEDGER_MISSING`，未创建账本；`verify --full --bogus` 退出 3，输出 `E_USAGE: unrecognized arguments: --bogus`。

## 交付物

| id | 路径 / 名称 | 状态 | 证据 |
|---|---|---|---|
| D-01 | `ledger_store.events / last` | done | 跨段读取、链尾读取、结构拒绝与无账本零事件测试通过 |
| D-02 | `codist.ledger rotate --force` | done | C-02 真切段；C-03 验证空段幂等、缺段拒绝 |
| D-03 | `HEAD.json` | done | 五键、规范字节、链尾段引用、旧格式重建测试通过 |
| D-04 | `Ledger.append` 水位判定 | done | 字节与条数水线分别验证；超 100% 事件完整保留 |
| D-05 | `verify --full` | done | C-05 通过；C-06 带段名与 seq 拒绝 |
| D-06 | CLI 与消费者迁移 | done | C-07、C-08 通过；import_only 文件非 import AST 未变 |
| D-07 | 三类夹具 | done | replay、tampered、no-ledger 齐全；夹具锁文件为零 |
| D-08 | `tests/test_layers.py` | done | 7 条通过；HEAD 命中时全量读取计数为零 |
| D-09 | `tests/test_ledger_read.py` | done | 7 条通过；真实 PRD 消费者切段前后字节一致 |
| D-10 | `ledger_codes.py`、对应测试 | done | 四码闭集与 fix 验证；`E_USAGE` 不在码表 |
| D-11 | split、watermark 测试 | done | 14 条先红后绿；4 条水线测试通过 |
| D-12 | `tests/baseline-ids.txt` | done | 245 个排序后的唯一 ID；未登记改名 |
| D-13 | `tests/test_baseline_gate.py` | done | 实跑 245 条；删行、缺 ID、未登记改名均触发失败 |
| D-14 | PRD 结构损坏出口 | done | 原空账本用例 ID 保留；新增半账本首行码与退出 2 断言 |

## 机器断言

| id | 结果 | 证据 |
|---|---|---|
| X-01 | 通过 | 归档字节与链尾值保留；空段重复切段不变；缺账本、缺 current 均拒绝 |
| X-02 | 通过 | 两种 90% 阈值分别验证；归档不再增长；超限事件未截断 |
| X-03 | 通过 | C-06 原生退出 2，首行为 `E_SEGMENT_TAMPERED` |
| X-04 | 通过 | 分层检查通过；缺段、重名、seq 空洞均带码拒绝 |
| X-05 | 通过 | C-11 通过；比较器负例自测通过 |
| X-06 | 通过 | C-09、C-10 退出 3；校验拒绝退出 2 |
| X-07 | 通过 | 半账本拒绝、空账本重建、全量回归与基线门禁全部通过 |

## 改动清单（相对仓库根）

| 路径 | 新增/修改 | 归属 |
|---|---|---|
| `src/codist/ledger.py` | 修改 | D-02、D-05、D-06 |
| `src/codist/ledger_store.py` | 新增 | D-01～D-05 |
| `src/codist/ledger_core.py` | 新增 | D-04、D-05、D-06 |
| `src/codist/ledger_codes.py` | 新增 | D-10 |
| `src/codist/prd.py` | 修改 | D-06、D-14 |
| `src/codist/drawing.py` | 修改 import | D-06 |
| `src/codist/milestones.py` | 修改 import | D-06 |
| `src/codist/prd_consistency.py` | 修改 import | D-06 |
| `tests/test_ledger.py` | 修改 import、HEAD 断言 | D-06 |
| `tests/test_prd_checks.py` | 修改 import | D-06 |
| `tests/test_prd_register.py` | 修改 | D-06、D-14 |
| `tests/test_drawing_contract.py` | 修改 import | D-06 |
| `tests/test_ledger_split.py` | 新增 | D-11 |
| `tests/test_watermark.py` | 新增 | D-11 |
| `tests/test_layers.py` | 新增 | D-08 |
| `tests/test_ledger_read.py` | 新增 | D-09 |
| `tests/test_ledger_codes.py` | 新增 | D-10 |
| `tests/test_baseline_gate.py` | 新增 | D-13 |
| `tests/baseline-ids.txt` | 新增 | D-12 |
| `tests/fixtures/replay/ledger/current.jsonl` | 新增 | D-07 |
| `tests/fixtures/replay/ledger/HEAD.json` | 新增 | D-07 |
| `tests/fixtures/replay/ledger/archive/segment-000001.jsonl` | 新增 | D-07 |
| `tests/fixtures/tampered/ledger/current.jsonl` | 新增 | D-07 |
| `tests/fixtures/tampered/ledger/HEAD.json` | 新增 | D-07 |
| `tests/fixtures/tampered/ledger/archive/segment-000001.jsonl` | 新增 | D-07 |
| `tests/fixtures/no-ledger/.gitkeep` | 新增 | D-07 |

## 基线

- 全量用例数（C-00 / C-08）：245 / 286。
- `baseline-ids.txt` 条数：245。
- 新增测试文件：6 个，共 40 条用例。
- 既有 `test_prd_register.py` 新增半账本用例 1 条；总计新增 41 条。
- 基线门禁内部另运行原有 245 条，未计入上述新增数。

## 提议

无。

## 未解缺口与风险

无。临时核对文件及夹具 `.lock` 已清理。

T01 回执结束。