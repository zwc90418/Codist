# FIX-P2A 第 2 轮只读复审

你是同一任务的**只读**复审者。只读本仓文件、不跑测试套件、不修改任何文件；
结论写到 stdout（由 `codex exec -o dispatch/FIX-P2A/codex-r2.md` 落盘）。

## 上一轮结论与已做的修法

`dispatch/FIX-P2A/codex-r1.md` 给出 `P0=0 P1=1 P2=1 P3=1`。本轮逐条修：

- **P1（check 未接 @2）**：`src/codist/review.py` 的 `command_check` 现在
  `_record_findings` + 新增的 `_report_findings`；`*.review.json` 若声明
  `schema=codist/review@2` 走 `review_schema.validate_report`，`*.report.md` 解析
  第二段 `codist/review@2` 围栏后同样逐字段校验。`tests/test_worker_contract.py`
  的 c2 为五类各写一份 `@2` report.md 并断言过；缺 `mode` 的 code report 退 2；
  c5 对 `mode`/`stage`/`coverage`/`pins` 四类缺口各跑一次 `review check`。
- **P2（waive code KeyError）**：`command_waive` 在取 `WAIVE_KINDS` 前明确拒绝
  `type=code`（`E_FIELD_OUT_OF_RANGE`，说明 code 没有可豁免的注册版本）；
  `tests/test_worker_contract.py::CodeTypeBoundary` 有回归。
  `skills/codist-flow/SKILL.md` 的 waive 示例改成四类制品之一，授权串补上
  `operator@<时点或决定号>:<理由>` 的冒号。
- **P3（三轴表）**：`docs/M6-REVIEW-REQUIREMENTS.md` 的 type 行与闭集说明改成五类。

## 需要你复核的

1. P1/P2/P3 是否真的修掉；修法有没有引入新的 P0/P1/P2。
2. `review check` 的新校验是否误伤真实记录：根目录五类 `review check` 现在都应
   exit 0；`*.report.md` 没有 @2 围栏时应跳过而不是报错。
3. AC-152 c1–c5 是否仍是真测试（尤其 c2/c5 覆盖 CLI 的 @2 校验）。
4. 已收口图不追溯的判据与 `--json` 的 `historical` 是否仍成立；三个夹具退出码
   与 `close-bootstrap=0` 是否未改。
5. 证据：`run/01-ac152.out` … `run/06-ledger.out`、`run/03b-scan-real-json.out`、
   `run/gates.log` 的 sha256 是否与文件一致；`run/04-unittest-all.out` 是否只剩
   指定那条 P2 债红；`report.md` 是否仍不存在。
6. 硬规矩：范围、不伪造、不删旧测试、不 Git。

## 输出格式

先给结论行：`P0=<n> P1=<n> P2=<n> P3=<n>`。
每条 finding 写成 `[P0|P1|P2|P3] file:line 一句话` 并给可执行修法；没有就写 0。
P3 只记录、不阻塞。不要跑测试套件。
