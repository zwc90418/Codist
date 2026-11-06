# A7 codex 复审（round 2）：上一轮 P1/P2 的修复核验

## 0. 上一轮结论

`codex-round1.md`：**P0=0 / P1=3 / P2=1 / REVISE**。本轮只改这四条对应的问题，
不扩大范围；仍然**只读评审**，不要改文件、不要写账本、不要提交 Git。

## 1. 逐条修复

### P1-1 重建可能在检查后覆盖并发注册 → 已修

- `src/codist/drawing.py::_registry_rebuild`：默认写回现在在**同一把写者锁**
  （`Ledger(root).locked()`）内完成「读事件 → 核产物 → 比对 → 写回」；
  `--check` 保持只读、不抢锁。
- 回归测试（`tests/test_drawing_registry_rebuild.py`）：
  - `test_default_rebuild_holds_the_writer_lock`：spy `Ledger.locked`，默认模式必须调用恰 1 次；
  - `test_check_does_not_take_the_writer_lock`：`--check` 0 次；
  - `test_concurrent_registration_is_not_dropped`：真起子进程持锁，父进程默认
    rebuild 必须退 **4**（`E_LEDGER_BUSY`）且 registry 字节不动。
- 请复核：读—核—写是否真的全在锁内；异常路径是否先释放锁；`--check` 是否仍只读。

### P1-2 重复事件只比 drawing/json 哈希，漏 `prd.hash` → 已修

- `src/codist/drawing_registry.py`：`seen` 记录 `(drawing_hash, json_hash, prd_hash)`；
  同 `(id, rev)` 的后续事件三者任一不同 → `E_REGISTRY_DRIFT`，不写。
- 回归测试：`test_duplicate_event_with_conflicting_prd_hash_is_drift`
  （追加一条同版本、仅 `prd.hash` 不同、封套 hash 重算过的 `drawing.validated`，
  rebuild 必须退 3 且 registry 不动）。
- 请复核：重复分支是否仍然只取第一条、是否仍校验产物；有没有别的“只比两个哈希”
  的漏口（例如 `drawing_hash` 相同但产物字节 `json_hash` 不同已在原分支拒绝）。

### P1-3 payload 输入错误与链损坏无法结构化区分 → 已修

- `src/codist/ledger_core.py`：新增 `PayloadSchemaError(LedgerError)`，
  `error_class = "payload_schema"`，`code` 仍是既有 `E_SEGMENT_TAMPERED`；
  `validate_payload` 对「形状表拒绝」和「深校验拒绝」都抛这个子类型。
- `tests/test_event_payload_shapes.py`：
  - `test_shape_error_is_structurally_classified`：类型 + `error_class`，不解析文案；
  - `test_deep_validation_rejection_is_also_structurally_classified`；
  - `test_append_input_error_and_chain_corruption_are_distinguishable`：
    同一条读面上，`append` 的坏 payload 是 `PayloadSchemaError`；段被改后
    `verified_events` 抛普通 `LedgerError`（`E_SEGMENT_TAMPERED`），`assertNotIsInstance`
    证明两者可结构化区分。
- 请复核：异常子类型是否只在 payload 拒绝时出现；`Ledger._verify_scanned` 的包装
  是否仍把链损坏保留成普通 `LedgerError`；CLI 退出码/首行是否没变。

### P2-1 `--check --json` 的纯字节漂移没有 finding → 已修

- `src/codist/drawing_registry.py::byte_drift_finding`；
- `src/codist/drawing.py::_registry_rebuild`：`same_bytes=False` 且没有逐条
  `E_REGISTRY_DRIFT` 时，把 `byte_drift_finding()` 加进共同 findings；
  文本与 JSON 两个分支都从同一 `report_findings` 输出。
- 回归测试：`test_check_json_reports_byte_only_drift`（只多一个空格 → exit 3，
  JSON 的 `findings` 里必须有 `E_REGISTRY_DRIFT`）。

## 2. 需要重新确认的验收面

```powershell
$env:PYTHONPATH=(Resolve-Path .).Path + '\src'; $env:PYTHONIOENCODING='utf-8'
py -3 -m unittest tests.test_drawing_registry_rebuild tests.test_event_payload_shapes -v
py -3 -m codist.drawing registry rebuild --check          # 0，95 条
py -3 -m codist.drawing registry rebuild                  # 0，已一致
git diff -- drawings/REGISTRY.json                        # 空
py -3 -m codist.ledger verify --full                      # 0，175 条
py -3 -m codist.prd check prd/PRD-0001.md                 # 0
py -3 -m codist.prd check prd/PRD-0001.md --fail-on E_AC_UNREACHABLE  # 3
```

全量测试：见 `dispatch/M4/A7/logs/full-tests-round3.txt`（本轮新增 7 条用例）。

## 3. 输出格式

逐条给 P1-1 / P1-2 / P1-3 / P2-1 的复核结论（CLOSED / STILL OPEN + 证据），
再给新发现（P0/P1/P2，带 `file:line` 与必改项），最后一行
`ACCEPT`（P0=0 且 P1=0）或 `REVISE`。不要复述整个 diff。
