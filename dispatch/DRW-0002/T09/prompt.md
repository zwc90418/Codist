# 派工：DRW-0002 / T09「账本封套与缓存等价」

> 你是施工 worker。工作区 = 本仓库根（Windows，PowerShell 7）。只做这一件事：按已注册合同完成 **T09**，逐条交回收据。
> 合同：`drawings/DRW-0002.md` rev15（`drawing_hash = 3e0cc28c…`，账本 seq 61），钉 PRD-0001 rev11（现行 PRD 是 **rev12**，只加了术语表；本任务与术语无关）。
> 前置：T01–T08 已收口，**814 tests OK / 0 skip**；账本 **63 条事件**（seq 63 = PRD rev12）。

## 0. 环境

- `{python}` = `py -3.12`；`PYTHONPATH=<仓库根>/src`；`PYTHONIOENCODING=utf-8`。
- 只本地提交、**永不 push**；小步提交（信息带 C 编号）。不重启 DSH、不建会话、不联网。
- 自审基线 = 开工时 `git rev-parse HEAD`。

## 1. 你在造什么

| id | 交付物 | 关键要求 |
|---|---|---|
| D-01 | `ledger_core.envelope_report(events)` | **纯函数**：只用事件列表，不碰文件系统、不读 HEAD。逐个事件核对 11 字段封套（`ENVELOPE_KEYS`）在场、`type` 在 31 类闭集、`hash` 可从 `prev_hash` 复算、payload ≤ 4 KiB；返回 `{field_count, type_count, event_count}`。错误码 `E_LEDGER_SCHEMA` / `E_PAYLOAD_TOO_LARGE` |
| D-02 | `codist.ledger verify --schema` / `--payload-limit` | 两个**只读**子模式：成功打印字段数、闭集规模与事件数；失败退出 2 且 stderr 首行 `{code}: {detail}`；不写事件、不重建、不读 HEAD 当判据 |
| D-03 | 缓存等价收据 | 删掉或改坏真实 `ledger/HEAD.json` 后，读面结果与全量回放**逐字相同**、事件数不变、**不追加 `system.recovered`**（AC-02 的机器半） |
| D-04 | `tests/test_ledger_schema.py`、`tests/test_ledger_head.py` 与两份夹具 | 四种坏输入各拒：字段缺失、未知 type、hash 不复算、超限 payload；夹具 `tests/fixtures/ledger-payload/oversize/`、`tests/fixtures/ledger-payload/bad-envelope/` |

## 2. 步骤（合同原文，命令不要改）

| C | 命令 | 期望 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_ledger_schema` | 0 |
| C-02 | `{python} -m codist.ledger verify --schema` | 0（真账本：11 字段 / 31 类 / 63 事件） |
| C-03 | `{python} -m codist.ledger verify --payload-limit` | 0 |
| C-04 | `{python} -m unittest tests.test_ledger_head` | 0 |
| C-05 | `{python} -m codist.ledger verify --full` | 0（既有语义不变） |

## 3. 写权限

- `authority_of` → `ledger#main`（`src/codist/ledger.py`）、`ledger_core#envelope_report`（`src/codist/ledger_core.py`）。
- `created` → `tests/test_ledger_schema.py`、`tests/test_ledger_head.py`、`tests/fixtures/ledger-payload/oversize/`、`tests/fixtures/ledger-payload/bad-envelope/`。
- **禁止**：`ledger_store.py`（属 T01）、`docs/**`、`prd/**`、`drawings/**`、`reqdiscuss/**`、`dispatch/DRW-0002/dry-run.md`、别人的模块与测试。
- 若 D-03 暴露 `ledger_store` 的读面会追加 `system.recovered` 或别的行为缺陷 → 写 `dispatch/DRW-0002/T09/proposal-<n>.md` 停下，**不要改 ledger_store**。

## 4. 硬约束

1. **纯函数边界**：`envelope_report` 不打开文件、不读 `HEAD.json`、不依赖 cwd；`verify --schema` 用全量事件（不是 HEAD 快）判。
2. **只读**：三种 `verify` 都不许写事件、不许重建 HEAD、不许改任何文件。
3. **不改既有语义**：`verify --full` 的退出码与输出保持不变；`ledger_store.verify` 仍负责链校验。
4. **payload 上限 4 KiB**：按规范化 JSON 的 UTF-8 字节数（与 `validate_payload` 同口径），边界值 4096 通过、4097 拒。
5. **不新增事件类型**，不改 11 字段封套。

## 5. 测试要求

- `test_ledger_schema.py`：四种坏输入（缺字段 / 未知 type / hash 不复算 / payload 超限）各一条，断言码与首行；正向一条；`envelope_report` 纯函数一条（不传 root）。
- `test_ledger_head.py`：在临时副本里（不是真仓库）删 HEAD → 读面与全量逐字相同、事件数不变、无新增事件；把 HEAD 改坏（last_seq 或 last_hash 不符）→ 同样；两条都断言**没有** `system.recovered`。真仓库只跑只读断言（C-05）。
- 全量：`{python} -m unittest discover -s tests -t .`，报修前（814）/修后条数。

## 6. 自审（写进收据）

```powershell
$base = git rev-parse HEAD
git worktree add <仓库根>-t09-base $base
git diff $base HEAD > <仓库根>-t09-base\t09.diff
cd <仓库根>-t09-base
{python} -m codist.scope_drift check --diff t09.diff --drawing drawings/DRW-0002.md --task T09 --root .
git worktree remove <仓库根>-t09-base --force
```

期望 0 条；越界先停下报告。

## 7. 收据

`dispatch/DRW-0002/T09/receipt.md`：结论、C-01…C-05 表（命令/退出码/首行）、修前修后条数、改动文件与行数、**封套与 31 类闭集的口径复述**、**缓存等价的两态证据**（怎么删/怎么改坏、比较用什么）、`scope_drift` 自审、风险与债务、最后一行 `T09 回执结束。`

## 8. 停下来的条件

需要改 `ledger_store.py`；需要新错误码；需要改封套或事件闭集；D-03 无法在不改 store 的前提下证明 → 写 proposal 停下。
