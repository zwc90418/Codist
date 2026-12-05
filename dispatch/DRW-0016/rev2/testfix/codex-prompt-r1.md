# 只读评审：T-FIX（DRW-0016 rev2 后三条测试预期更新）

仓库：`<repo>`。你是只读评审者。**不要运行测试套件**（会挂死），可以读文件、看 `git diff`、做静态推理。

## 背景

`DRW-0016` rev2 已注册（`@7`，pin PRD rev30 / ARCH rev16，ledger seq230），M5B 的授权豁免
`dispatch/M5B/waivers/DRW-0016-stale.md` 随之消解。四条测试原先写死了旧状态，本轮只更新预期：

- `tests/test_contract_e2e.py::EightEntrypointsE2ETest::test_each_entrypoint_exits_zero`（EP-02）
- `tests/test_contract_e2e.py::EightEntrypointsE2ETest::test_first_line_matches_entrypoint`
- `tests/test_m5b_checks.py::Legacy::test_latest_registered_drawings_are_not_backscanned`
- `tests/test_prd_revision.py::ReadOnlyTest::test_scan_does_not_touch_the_repository_copy`

另在 `dispatch/M5B/waivers/DRW-0016-stale.md` 末尾追加一行 resolved 记录。

## 请重点回答

1. 每条测试改动是否只是「跟着事实更新预期」？有没有顺手放宽判据、删断言、或改成无条件通过？
   特别看：
   - EP-02 从 exit 2 / 点名报码改成 exit 0 / 首行 pass；
   - `Legacy` 里 `version >= 7` 的 `continue` 是否只跳过 @7 图，同时仍证明 @7 之前的最新图不被回溯；
   - `checked == set(latest)` 与 `checked - at7` 两条断言是否还保有原来的证明力。
2. `test_prd_revision.py` 在副本里造的 stale 是否真的能触发 scan 的 `E_PRD_HASH_MISMATCH`？
   实现事实：`_stale_findings` 按 `prd.rev` 与最新已注册版本求交，不读 `prd.hash`。实测只改
   `DRW-0018` 的 `prd.hash` 时 scan exit 0；只改 `DRW-0017` 的 `prd.hash` 时只报 `E_ARCH_STALE`。
   所以测试把 `DRW-0018` 的 pin 回退到 rev28（rev28→rev30 的变更命中其 scope `/REQ-124…126`）
   并把 `prd.hash` 写成 `0…0`。请判断：这是否仍算「副本里自造 stale」、是否违反任务里
   「只改副本、不碰真仓库」的边界、断言是否足以证明 scan 报了目标码。
3. `before == after` 这条只读断言有没有被削弱？快照是在副本造 stale 之后取的，是否仍能证明
   scan 前后副本逐字不变？

## 约束

- 只评本轮改动；不要提“顺便重构全仓”这类范围外建议。
- 按 P0/P1/P2/P3 给结论；P0/P1/P2 必须给出可执行的修改点。
- 输出到 `dispatch/DRW-0016/rev2/testfix/codex-r1.md`。
