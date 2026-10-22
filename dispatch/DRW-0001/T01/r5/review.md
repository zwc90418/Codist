**结论：能收。** 三条修复均已实测通过，无 p0/p1 阻断；已知 p2 #4、p3 #6 仍为债务，不阻断。

**三条复核（临时目录实跑）**

| 验项 | 结果 | 依据（文件行 / 命令输出） |
|---|---|---|
| p1 #1 能力登记 | 通过 | [ledger_core.py:96](src/codist/ledger_core.py#L96) 已加 `"system.recovered": frozenset({"validator"})`；探针 `allowed_roles(...) == frozenset({"validator"})` 返回 True；validator append 成功且 `verify=1`；worker/system/supervisor/operator 均抛 `CapabilityError`，`code=E_CAPABILITY`，`events()==[]`；[test_ledger_codes.py:36-60](tests/test_ledger_codes.py#L36-L60) 断言的是真实追加、`last()`、`verify` 计数和拒绝后无事件，不是空断言 |
| p1 #2 全局 `first_seq` | 通过 | [test_ledger_split.py:55-58](tests/test_ledger_split.py#L55-L58) 的 `seed(split=True)` HEAD 为 `first_seq=1`，`verify=3`；[tampered/ledger/HEAD.json:1](tests/fixtures/tampered/ledger/HEAD.json#L1) 已是 `first_seq=1`；探针 rotate→append(seq=4)→rotate 后 HEAD 为 `{first_seq:1, last_seq:4, last_hash:链尾, segment:"archive/segment-000004.jsonl"}`，`verify=4`；旧 `first_seq=3` HEAD 经 `last()` 重建为 1，`verify=3`。[ledger_store.py:271-279](src/codist/ledger_store.py#L271-L279) 取全局首个事件，[ledger_store.py:337-340](src/codist/ledger_store.py#L337-L340) 追加时保留 `first_seq` |
| p2 #3 陈旧 HEAD | 通过 | archive 1–2 + 3–4、current 空、HEAD 指 `segment-000001`：`last()` 返回 seq=4，`append` 得 seq=5 且 `prev_hash` 接链，`verify=5`，全量 seqs `[1,2,3,4,5]` 无重复；不先调 `last()` 直接 `append` 同样得 5。[ledger_store.py:240-244](src/codist/ledger_store.py#L240-L244) 已排除空 current 并核对最后段名；[test_ledger_split.py:161-185](tests/test_ledger_split.py#L161-L185) 覆盖同形场景 |

**剩余问题（维持已知债务，不阻断）**

| 位置 | 现象 | 依据 | 建议 | 级别 |
|---|---|---|---|---|
| [ledger_store.py:69-384](src/codist/ledger_store.py#L69-L384) | `Ledger` 类 21 个方法，超过 `type_members=15`；`file_lines` 恰好 400，未超 | AST 计数 21；[DRW-0001.md:280-283](drawings/DRW-0001.md#L280-L283) | 留 T03 收口 | p2（不阻断） |
| [ledger_core.py:117](src/codist/ledger_core.py#L117)、[ledger.py:36](src/codist/ledger.py#L36-L38) | `LedgerBusy` 沿用 `E_SEGMENT_TAMPERED`，CLI 统一按 `LedgerError` 打印为篡改 | 探针 `LedgerBusy("busy").code == E_SEGMENT_TAMPERED` | 留后续给 busy 可区分出口 | p3（不阻断） |

**真跑退出码**：`discover` 292 OK（0）；指定 7 模块 63 OK；`verify --full replay` 0；`verify --full tampered` 2，首行 `E_SEGMENT_TAMPERED: archive/segment-000001.jsonl seq=2`；`ledger` 3；`verify --bogus` 3；`rotate --force no-ledger` 2 `E_LEDGER_MISSING` 且未创建 `ledger/`。夹具中无 `.lock`/`.tmp` 残留。

REVIEW-END
