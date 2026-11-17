只读复审 `F:\codist\drawings\DRW-0002.md` rev26（`codist/drawing@7`）。不要跑测试、不要写盘。
上一轮 `dispatch/A1-DRW-0002/codex-r1.md` 提了 P1×4 + P2×1；本轮已改：

1. CLI 负例不再用 shell 管道：新增 `tests/test_negative_cli.py`，每个用例起子进程，精确断言
   `returncode==2` 与**独立 stdout 首行** `E_*`；T02 C-04/C-05、T05 C-03/4/5、T06 C-05、
   T07 C-03/4/5、T12 C-01、T10 C-16 的步骤都改为直接跑该测试的方法（`cmd.split()` 可执行）。
2. W-23/W-24 改为真实链路 `ledger_core#verify_chain`（plan/milestones 都经
   `verified_events` → `verify_chain`），负例用坏链夹具
   `milestones check --root tests/fixtures/audit/stale-prd-ledger-broken`，断言
   `E_SEGMENT_TAMPERED`；T09 的 `authority_of` 补 `ledger_core#verify_chain` 引用。
3. T01 C-04 的降版测试 `tests/test_declaration_at2.py` 已随 @7 事实更新：降版副本清掉
   `do` 字段与指向引用入口的 wiring；`test_source_file_is_untouched` 的当前 schema
   断言改为 `@7`。原测试目标与断言保留。
4. 干跑正在副本里完成（86 步 + `plan --write` 刷新）；完成后会补结果表，再用实际时刻重签。
5. P2：正文负例表已改成指向可执行测试命令、退出码改 0；T07 的 `--stage list` 语义由
   测试内部命令承担。

请逐条核对：上一轮 4 个 P1 + 1 个 P2 是否真闭合；新引入的 `tests/test_negative_cli.py`
是否只是把负例收据做成可执行测试（没有删 case/放宽断言）；`T09 authority_of` 加
`ledger_core#verify_chain` 是否只是引用而非写权；`tests/test_declaration_at2.py` 的两处
改动是否是随 @7 事实更新的当前态断言；W-23/W-24 的调用链与负例是否诚实。再查是否还有
P0–P2。输出首行 `VERDICT: pass|pass-with-notes|changes-requested; P0=n P1=n P2=n P3=n`，
随后按 `文件:行号` 列 finding；没有就写 `P0/P1/P2/P3: none`。
