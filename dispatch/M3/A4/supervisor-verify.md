# A4 督导复核（注册后）

- 时间：2026-11-05T03:5x–04:0x（Asia/Shanghai）
- 轮次：A4（ARCH-0001 rev3 + `codist/arch@2`）
- 施工会话：`session-d17e98d2-4ad9-4f1c-91ce-cd2bdf9e778d`

## 注册

- `py -m codist.arch check arch/ARCH-0001.md` → exit 0。
- `py -m codist.arch register arch/ARCH-0001.md --json` → `ok:true`、`revision:3`、
  `arch_hash=42e3bd4fedbabed54f88930ecc1fb9856e445ee4866349c7a27f9e3fa9d3eeab`、
  `event_seq=152`、`already:false`。
- 复跑 `arch register` → `already:true`，不追加事件。
- `arch/ARCH-0001.md` 状态行已改为“已注册，账本 seq 152”。

## 复核

| 命令 | 结果 |
|---|---|
| `arch check` | exit 0；`codist/arch@2`、PRD rev17 pin、72 模块（67 现状 + 5 计划） |
| `ledger verify --full` | exit 0；账本 152 条 |
| `plan --check` | 一致 |
| 9 张图 `audit` | 全 exit 0 / 0 findings |
| `drawing check drawings/DRW-0008.md` | exit 0，`[]` |
| `py -m unittest discover -s tests -t .` | **Ran 1368 tests / OK**，exit 0（93.438s；`dispatch/M3/A4/fullsuite.supervisor.log`） |

## 复核中发现并已处置

- **单图 `drawing check` 会重写全局 `OWNERS.json`**：跑 `drawing check drawings/DRW-0008.md` 后，
  全局 OWNERS 被压成一条 `DRW-0008/T03`（原 33 条丢失）。已从 HEAD 恢复 `OWNERS.json`；
  该工具问题登记为 TODO（owner=supervisor，A5 改 `drawing check` 时处理）。A4 提交不含 OWNERS 改动。
- **G-1**：`arch_register` 只写事件、不写内容快照/索引；A5 的 pin 门必须读 ARCH 正文并对事件 hash。
- **G-2**：`arch check` 未接线 drivers/layers/ADR/棘轮；本轮数据人工可复核，不是机器门。

## 结论

A4 通过督导复核，可提交并进入 A5。
