# 独立复审：DRW-0021/T05 里程碑教学门

只读复审。不跑测试套件、不写 Git、不改文件。按 P0/P1/P2 列问题；无阻塞写 `REVIEW: pass`。

## 对象

- 图纸：`drawings/DRW-0021.md` §5「教学门（T05）」、§6、§7
- 需求：REQ-152、AC-177（c1–c4）
- 实现：`src/codist/teaching.py`、`src/codist/closure.py` 的 `_collect`
- 测试：`tests/test_worker_contract.py` 的 `Teaching`；`dispatch/DRW-0021/T05/receipt.md`、`run/`

## 重点

1. **缺增量**：M7+ 缺 `docs/teaching/<M>.json` 或 `increments` 空（且非 zero_hits）→ 收口拒绝；`closure_gaps` 有 gap。
2. **真实行**：`doc` 必须存在，`lines`/`changed_lines` 必须落在文档真实行号内；越界/不存在拒绝。
3. **复跑**：`baseline=true` 首次可无 previous；`baseline=false` 缺 `previous_run`/`previous_hits` 拒绝；零踩坑要写 `zero_hits` 与 `reviewed_lines`。
4. **教学债**：owner/due/status 必填；收口时只允许 closed/waived；与 P2 债同形状，不自动降级。
5. **M6 及更早**：`closure check --milestone M6` 不被教学门影响，仍 0。
6. **集成**：教学 gap 只进 `findings`/`gaps`，不改 `entries`/`evidence_digest`/账本；M7 夹具通过/拒绝路径真实。
7. 是否把教学门做成第二套 P2 债表或让 worker 自判。

## 输出

P0/P1/P2 + 行号 + 判据；最后一行 `REVIEW: pass` 或 `REVIEW: block`。
