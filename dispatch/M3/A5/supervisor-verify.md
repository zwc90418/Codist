# A5 督导复核

- 时间：2026-11-05T04:3x–05:0x（Asia/Shanghai）
- 轮次：A5（`drawing@6` ARCH pin + `check_registration` + OWNERS）
- 施工会话：`session-8f73e188-e17d-4eee-af48-27e62d012f63`

## 复核

| 命令 | 结果 |
|---|---|
| `arch check arch/ARCH-0001.md` | exit 0 |
| `arch register arch/ARCH-0001.md --json` | `already:true`、`event_seq:152`、`arch_hash=42e3bd4f…`（未追加事件） |
| `prd_revision scan` | `pass`，exit 0 |
| 9 张老图 `drawing check --stage list` | 全 exit 0 |
| 9 张老图 `drawing audit` | 全 exit 0 / 0 findings（`@5` 仍按 `@5` 体检） |
| `py -m unittest discover -s tests -t .` | **Ran 1391 tests / OK**，exit 0（110.085s；`dispatch/M3/A5/fullsuite.supervisor.log`） |
| `plan --check` / `ledger verify --full` | 一致 / exit 0；账本仍 152 条 |
| `git status` | 只有 A5 预期文件；**OWNERS.json 无改动**（单图 check 合并修复生效） |

## codex

- 施工会话最终 `P0=0 / P1=0 / P2=0`（`dispatch/M3/A5/codex.md`）。
- round1 P1（缺 `arch_hash` 的事件被洗成单一 hash）与 P2（`write_owners(merge=False)` 误用面）已修；round2 无 P0/P1。

## 关键结论

- `LATEST_SCHEMA=6`；`@6` 必填 `architecture.arch{arch_id,revision,hash}`，注册/`check`/`audit`/`scan` 的 pin 门 fail-closed；`@1–@5` 只读兼容。
- 新码：`E_ARCH_PIN_UNKNOWN` / `E_ARCH_PIN_HASH` / `E_ARCH_STALE` / `E_ARCH_MODULE_UNKNOWN` / `E_ARCH_LAYER_UNKNOWN`，已进 §8.5 与 fix。
- `check_registration` 假 `E_OWNER_DUPLICATE` 与单图 check 压 `OWNERS.json` 两个 A4 问题已关闭。

## 给 B1 / A6b 的提示

- B1 的 M3 三张新图必须 `@6`，`architecture.arch` 写 `{arch_id:"ARCH-0001", revision:3, hash:"42e3bd4fedbabed54f88930ecc1fb9856e445ee4866349c7a27f9e3fa9d3eeab"}`。
- A6b 的 `DRW-0001/0002/0003` 新 revision 也是“首次注册”，必须 `@6` + 同一 pin；模块/层必须在 ARCH rev3 里。
- G-2（`arch check` 未接线 drivers/layers/ADR/棘轮）仍开；不阻断 A5/B1，记在 TODO。
