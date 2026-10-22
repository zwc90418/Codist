## 结论

**能收**（无 p0/p1）。D-01 主路径、D-02 能力与幂等、D-03 只读断言、EP-03/W-06/W-07/W-10 均按合同跑通；下表 p2×1、p3×2 不阻断。

| 位置 | 现象 | 依据 | 建议 | 级别 |
|---|---|---|---|---|
| `src/codist/_ledger_recover.py:76-83` / `src/codist/ledger_store.py:199-206` | HEAD 的 `first_seq`/`last_seq` 小于 1 时，`_read_head` 先按“非法 HEAD”返回 `{}`，`recover` 走 ③ 重建并退出 0，没有走 ④“小于链首 → 2”。另外 `HEAD.segment` 为规范名但文件不存在时，代码仍按 ⑤/⑥ 比 seq/hash；非法格式的 segment 才走 ③，两条边界口径不一致 | 临时 6 事件账本改 `HEAD.first_seq=0`、`last_seq=0`、`last_seq=-1` → `recover` rc=0；改 `last_seq=7`、`first=7,last=8` → rc=2。`tests/test_ledger_recover.py:85` 的 `first_seq=7` 是形状非法，并未覆盖 ④ 的“<链首” | 明确 ③/④ 边界：建议在图纸写明 `seq<1` 归 ③；若 ④ 优先，先按原始 HEAD 判范围再信任 `_read_head`，并补 `first_seq=0`/`last_seq=0` 与“HEAD.segment 缺失 + hash 不一致”测试 | p2 |
| `src/codist/_ledger_recover.py:1-102` / `drawings/DRW-0001.md:184-262` | 新文件不在 `architecture.modules`；`ledger_store.py:399-400` 只是 wrapper，实际恢复逻辑、`allowed_roles` 调用都在新文件 | `git status`：`?? src/codist/_ledger_recover.py`；`drawings/DRW-0001.md:83` 规则①明确“新增文件……不在这里拦”；模块清单只有 11 条，而 `src/codist` 有 31 个 `.py`，本就不是穷举清单 | 本轮按 T05 规则①可接受；建议把该私有 helper 登记到 `ledger_store` 的 responsibility/模块清单，或让规则②覆盖 `ledger_store` 前缀，避免未来修改它时无法归属 | p3 |
| `src/codist/ledger_store.py:386-397` | 为压回 400 行删了 4 处函数间空行，功能 diff 混入纯格式改动 | `git diff --stat` 4+/4-；diff 该段删除 4 个空行；文件仍 400 行 | 恢复 PEP8 两空行，另找 3 行空间；至少把格式改动与 recover 分支分开 | p3 |

## 自跑

`recover --root tests/fixtures/replay` 在 replay 的临时副本上跑（同参数，避免只读评审向工作区写 `.lock`）；其余 fixture 命令在真实夹具上跑，`git status -- tests/fixtures` 仍为空。

| 命令 | 实测 |
|---|---|
| `python -m unittest discover -s tests -t .` | `Ran 323 tests ... OK`，退出 0 |
| `python -m unittest tests.test_ledger_recover` | `Ran 30 tests ... OK`，退出 0 |
| `recover --root <replay 副本>` | 退出 0；事件 3→3；全部文件字节不变；第二次仍 0 |
| `recover --root tests/fixtures/no-ledger` | 退出 2，首行 `E_LEDGER_MISSING`；未建 `ledger/` |
| `verify --full --root tests/fixtures/replay` | 退出 0 |
| `verify --full --root tests/fixtures/tampered` | 退出 2，首行 `E_SEGMENT_TAMPERED: archive/segment-000001.jsonl seq=2 ...` |
| 无参数 / `verify --bogus` | 3 / 3，首行 `E_USAGE` |
| 临时构造：删 HEAD、HEAD 落后、坏 hash、删首/中/尾段、改 payload、缺 current、缺 current+坏 hash | 删 HEAD 0 且事件不变；落后 0 只重建；坏 hash 首次 +1、二次 +0；删段/改 payload 均 2 且拒绝路径字节不变；缺 current 0 且补空 current；缺 current+坏 hash 首次 +1、二次 +0 |

通过项：`recover` 未被任何消费者调用（只在 `ledger.py`/`ledger_store.py`/新 helper/测试中出现）；半账本不经过读面拒绝；payload 恰好三键、actor 恰好 validator；`ledger.py` 只加 recover 分支，`ledger_core.py`/`verify` 无 diff，`ledger_store.py` 仍 400 行；T01 已知债务 p2 #4、p3 #6 未重复计入。

REVIEW-END
