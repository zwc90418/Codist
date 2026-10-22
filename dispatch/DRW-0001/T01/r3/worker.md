# T01 worker 回执（DRW-0001 rev18）

- 执行器 / 模型：Codex / GPT-6
- 副本根：当前隔离副本根 `.`
- 开始 / 结束：2026-10-22 15:43:24 / 15:58:26 UTC
- 开工前 / 收工后图纸：rev18，hash 均为 `61b0b084dc25dd0788065cc2eb46409f6ae882f4f4759ac5ef2b5c92f42ea74f`
- 开工前 / 收工后 PRD：rev6，hash 均为 `4e3a6f6e9c64eab0a3d27ed87960de18c795ef328627d44f80e00053dffe9c85`
- 结论：**blocked**。C-08 暴露旧基线恢复语义与本任务缺段硬拒绝合同冲突，已停止修改及后续步骤。

## 开工检查

设置 `PYTHONPATH=src` 后：

- `python -V`：退出 0，`Python 3.12.9`。
- `python -m codist.ledger`：退出 0，无输出，原入口可启动。
- `python -m unittest discover -s tests -t .`：退出 0，245 条通过。
- T01 Markdown 机器块与 rev18 JSON 中的任务块一致，身份与提示一致。

## 步骤表

| n | id | 命令 | 期望退出 | 实际退出 | 通过 | 关键输出 / 备注 |
|---|---|---|---:|---:|---|---|
| 1 | C-00 | `python -m unittest discover -s tests -t .` | 0 | 0 | 是 | 245 条通过；新增测试前落下排序基线 |
| 2 | C-01 | `python -m unittest tests.test_ledger_split` | 1 | 1 | 是，预期红 | 13 条；10 failures、10 errors；缺失功能符号，无导入失败 |
| 3 | C-02 | `python -m codist.ledger rotate --force --root tests/fixtures/replay` | 0 | 0 | 是 | 归档段由 0 增至 1；current 由 1135 字节变为空 |
| 4 | C-03 | `python -m unittest tests.test_ledger_split` | 0 | 0 | 是 | 原 13 条全部转绿 |
| 5 | C-04 | `python -m unittest tests.test_watermark` | 0 | 0 | 是 | 5 条通过，覆盖两种水位、超限完整写入及竞争写者 |
| 6 | C-05 | `python -m codist.ledger verify --full --root tests/fixtures/replay` | 0 | 0 | 是 | 无拒绝输出 |
| 7 | C-06 | `python -m codist.ledger verify --full --root tests/fixtures/tampered` | 2 | 2 | 是 | 首行点名 `E_SEGMENT_TAMPERED`、归档段及 seq=2 |
| 8 | C-07 | `python -m unittest tests.test_layers tests.test_ledger_read` | 0 | 0 | 是 | 首轮 11 条；补充边界用例后复跑 13 条通过 |
| 9 | C-08 | `python -m unittest discover -s tests -t .` | 0 | 1 | 否 | 283 条；1 failure、1 error，均指向同一旧基线用例 |
| 10 | C-09 | `python -m codist.ledger` | 3 | 未运行 | 未执行 | 按第 10 节停止 |
| 11 | C-10 | `python -m codist.ledger verify --bogus` | 3 | 未运行 | 未执行 | 按第 10 节停止 |
| 12 | C-11 | `python -m unittest tests.test_baseline_gate` | 0 | 未运行 | 未执行 | 按第 10 节停止 |

C-06 首次工具返回的是 PowerShell 包装进程的 1；以 `exit $LASTEXITCODE` 透传复核，Python 实际退出码为 2。

C-01 traceback 摘录，文件位置转为相对路径：

```text
Traceback (most recent call last):
  File "tests/test_ledger_split.py", line 127, in test_append_after_rotate_links_archive
    store.rotate(root, force=True)
    ^^^^^^^^^^^^
AttributeError: module 'codist.ledger_store' has no attribute 'rotate'

Traceback (most recent call last):
  File "tests/test_ledger_split.py", line 210, in test_chain_verifier_is_pure_and_rejects_bad_link
    self.assertEqual(core.verify_chain(expected), 3)
                     ^^^^^^^^^^^^^^^^^
AttributeError: module 'codist.ledger_core' has no attribute 'verify_chain'
```

C-06 stderr 首行：

```text
E_SEGMENT_TAMPERED: archive/segment-000001.jsonl seq=2: seq=2: prev_hash 不连续
```

## 交付物

| id | 路径 / 名称 | 状态 | 证据 |
|---|---|---|---|
| D-01 | `ledger_store#events / last` | done | C-03、C-07；跨段读取及结构损坏拒绝 |
| D-02 | `codist.ledger rotate --force` | done | C-02 真实归档；C-03 空段幂等及缺 current 拒绝 |
| D-03 | HEAD 五键格式 | done | C-03；全局首尾、归档指针、旧格式重建及规范字节 |
| D-04 | append 高水位切段 | done | C-04，5 条通过 |
| D-05 | `verify --full` | done | C-05 为 0；C-06 为 2；C-03 覆盖只读拒绝 |
| D-06 | CLI 与调用方迁移 | partial | 分层和 CLI 测试通过；C-08 旧调用语义冲突未解 |
| D-07 | 三类夹具 | done | replay 真实轮转；tampered 拒绝；no-ledger 含 `.gitkeep` |
| D-08 | `tests/test_layers.py` | done | 5 条通过；HEAD 热路径全量扫描次数为 0 |
| D-09 | `tests/test_ledger_read.py` | done | 最终 8 条通过，含 AC-63 |
| D-10 | 码表与配套测试 | done | C-08 中两条码表测试通过 |
| D-11 | split / watermark 测试 | done | C-01、C-03、C-04 |
| D-12 | `tests/baseline-ids.txt` | done | 245 条，排序、唯一，未改名 |
| D-13 | `tests/test_baseline_gate.py` | partial | 比较器负例通过；执行基线时正确检出旧用例失败 |

## 机器断言

| id | 结果 | 证据 |
|---|---|---|
| X-01 | 通过 | C-03：真实归档、HEAD 尾值不变、空段幂等、缺失拒绝 |
| X-02 | 通过 | C-04：90% 前置切段，超 100% 完整写入 |
| X-03 | 通过 | C-06 实际退出 2，首行含指定码 |
| X-04 | 通过 | C-07 最终 13 条通过 |
| X-05 | 未完成 | C-11 未运行；C-08 内嵌基线运行检出失败 |
| X-06 | 指定步骤未执行 | C-03 内相应 CLI 子进程断言已通过；C-09/C-10 未运行 |

## 改动清单（相对副本根）

| 路径 | 新增/修改 | 归属 |
|---|---|---|
| `src/codist/ledger.py` | 修改 | D-06 |
| `src/codist/ledger_codes.py` | 新增 | D-10 |
| `src/codist/ledger_core.py` | 新增 | D-01、D-04、D-05 |
| `src/codist/ledger_store.py` | 新增 | D-01～D-05 |
| `src/codist/drawing.py` | 仅修改 import | D-06 |
| `src/codist/milestones.py` | 仅修改 import | D-06 |
| `src/codist/prd.py` | 仅修改 import | D-06 |
| `src/codist/prd_consistency.py` | 仅修改 import | D-06 |
| `tests/test_drawing_contract.py` | 仅修改 import | D-06 |
| `tests/test_prd_checks.py` | 仅修改 import | D-06 |
| `tests/test_prd_register.py` | 仅修改 import | D-06 |
| `tests/test_ledger.py` | 修改 import、HEAD 断言 | D-06 |
| `tests/test_layers.py` | 新增 | D-08 |
| `tests/test_ledger_read.py` | 新增 | D-09 |
| `tests/test_ledger_codes.py` | 新增 | D-10 |
| `tests/test_ledger_split.py` | 新增 | D-11 |
| `tests/test_watermark.py` | 新增 | D-11 |
| `tests/baseline-ids.txt` | 新增 | D-12 |
| `tests/test_baseline_gate.py` | 新增 | D-13 |
| `tests/fixtures/replay/` | 新增账本、HEAD、归档及运行锁文件 | D-07 |
| `tests/fixtures/tampered/` | 新增 HEAD、current、篡改归档 | D-07 |
| `tests/fixtures/no-ledger/.gitkeep` | 新增 | D-07 |

只读目录及 `AGENTS.md` 的文件哈希未变；未改 `plan_model.py`，未运行 Git、联网或安装依赖。

## 基线

- 全量用例数：C-00 为 245；C-08 为 283。
- `baseline-ids.txt`：245 条；无 rename。
- 基线文件 SHA-256：`5ff5132f9521de3e199e487f9a7a3ad11e46aa1b43dab2d0adeddb0aa7bd6a0a`
- 新增 6 个测试文件，共 38 条：split 13、watermark 5、layers 5、read 8、codes 2、baseline_gate 5。

## 提议

- **`propose(repair)`**：D-01 要求缺段硬拒绝，第 9 节把恢复归 T02；但基线 `tests.test_prd_register.RegisterTest.test_missing_ledger_event_is_rebuilt` 删除 current 后，要求检查返回 `E_REGISTRY_MISMATCH`，随后重新注册并重建流水。该文件当前只许修改 import，C-08 又要求旧基线全部通过。

证据：

```text
tests/test_prd_register.py:186
    self.assertIn("E_REGISTRY_MISMATCH", codes_of(prd.check_file(path, root=root)))

src/codist/prd.py:104
    events = Ledger(root).verified_events()

codist.ledger_core.LedgerError: current.jsonl seq=1: 段缺失
```

建议督导修订合同，显式授权把这一旧恢复用例迁移到缺段硬拒绝语义，保留基线 id，并调整允许改动范围；确认后继续 C-08 至 C-11。

## 未解缺口与风险

- 上述旧基线语义冲突尚未裁定。
- C-08 未通过，C-09～C-11 未执行；当前产物未完成交付验证。

T01 回执结束。