STATUS: done

## 结论

C-1 至 C-10 全部通过。ARCH CLI 和督导 ARCH 代签共用一个锁内注册入口，调用方传入候选原始字节，入口负责取时、核收据和追加事件。图纸注册、普通升版、`amend --apply` 和督导图纸代签均用锁内时点通过最终注册门。已注册图纸重放沿用原事件的 `at`。

## 外审发现与改动

| 发现 | r1 位置与问题 | r2 实现 |
|---|---|---|
| P0 | `arch_register.py:393,410,470` 和 `supervisor.py:151`。共用提交函数接受调用方时点，由此跳过收据。 | `arch_register.py:386,398,402,407,470`。CLI 持锁调用 `_commit_registration`，函数签名移除 `at`，用同一个时点完成签字回调、夹具开关或收据判定，以及 `arch.registered`。生效后夹具开关返回 `E_REVIEW_RECORD_MISSING`。 |
| P1-1 | `drawing.py:383,492,826,839,880`，`supervisor.py:166`。图纸校验时点与入账时点各自取得。 | `drawing.py:358,413,461,488` 将同一时点传给检查与提交。普通升版在 `drawing.py:816,818,825` 取时、复核并提交。`drawing_rituals.py:172–182` 将锁内时点传给 `amend --apply` 的复核和提交。`drawing_arch_pin.py:467` 按图纸 id、revision、hash 找原事件，两种提交均从原事件取重放时点。督导经 `supervisor.py:161` 和 `supervisor_queue.py:176` 进入 `drawing.check_file`，在 `drawing_arch_pin.py:482` 统一执行收据门。 |
| P1-2 | `supervisor.py:150`。独立调用 `load_text` 时缺 `review_at`，宿主绑定无法解析。 | `supervisor.py:151` 走 ARCH 共用入口。`supervisor_queue.py:145` 用注册时点复核代签授权。签后机器块用于内容校验，`review_record_gate.py:326` 将评审草稿原始字节绑定到同一内容哈希。收据门收到入口的 `review_at`，只核一次。督导用入账时点推进本次阶段读取。 |
| P2 | `report.md:33` 的交付清单漏列未跟踪测试文件。 | `tests/test_document_registration_cutover.py` 已列入下方完整交付清单。保留原 8 个用例并追加 8 个。 |

## 用例与变异

- C-1 持临时账本的写锁并显式传入生效后 `at`，确认共用入口拒绝这个参数。再用同一锁内时点和夹具开关提交无收据的完整 ARCH，断言返回 `E_REVIEW_RECORD_MISSING`、无注册事件、无快照。见 `tests/test_document_registration_cutover.py:191`。
- C-2 用临时根中的 ARCH @2、有效 PRD、已签图纸和干跑记录覆盖 `register`、`amend --reason repair`、`amend --reason scope`。策略生效时点是 `2026-12-01T12:00:00+00:00`。对照根在 `2026-11-30T12:00:00+00:00` 注册成功，在生效后重放并对比原事件和注册表。原根在锁内时钟为 `2026-12-02T12:00:00+00:00` 时，把生效前时刻传给 `--now`。三条命令均以 `E_REVIEW_RECORD_STALE`、退出 2 拒绝，账本未变且候选 JSON 未落盘。另覆盖 `--apply` 拿锁时跨生效点，以及督导图纸代签只过一次收据门。见 `tests/test_document_registration_cutover.py:150,205,247`。
- C-3 在临时根用离线假评审产出正式 ARCH 收据，再写入宿主作者通道与执行摘要绑定。督导用有效授权签字，验证收据门调用一次、门的 `now` 等于 `arch.registered.at`、快照内容哈希与原草稿一致。缺收据对照组返回 `BLOCK_CONFIRM_REQUIRED`，无注册事件和快照。见 `tests/test_document_registration_cutover.py:276,346,349`。
- 修复前，三条图纸反例错误返回 0，有效 ARCH 收据误拒。见 `run/toolfix-b9-r2/pre-fix.out`。
- 变异在独立临时源码副本中逐条改生产代码，并核对实际导入该副本。恢复 ARCH 夹具旁路和三个图纸历史时点旁路，四条拒绝断言均失败。移除 ARCH 代签绑定时点使正例变红，跳过 ARCH 代签门使缺收据反例变红。让 `--apply` 复用锁外时点也使其反例变红。7 条均为 `expected_red=True`，每次只接受预期断言失败。见 `run/toolfix-b9-r2/mutations.py` 和 `mutations.out`。

## 验收证据

命令使用 `python -X utf8`，该环境没有 `py` 启动器。下列日志均在 `run/toolfix-b9-r2/`，SHA-256 见同目录 `sha256.txt`。

| 判据 | 实跑结果 | 证据 |
|---|---|---|
| C-1 | 锁内 ARCH 无收据拒绝，无事件与快照。 | `c01-c03.out` |
| C-2 | 三条历史 `--now` 反例均拒。 | `c01-c03.out` |
| C-3 | 代签收据正反例通过。切点模块共 16 tests，exit 0。 | `c01-c03.out` |
| C-4 | 派工所列 7 模块，104 tests，exit 0。 | `c04.out` |
| C-5 | 派工所列 4 模块，203 tests，exit 0。 | `c05.out` |
| C-6 | `arch check arch/ARCH-0001.md --root .` exit 0，报既有预算未校准告警。`drawing check drawings/DRW-0056.md --stage full --root .` exit 0，`pass`。 | `c06-arch.out`、`c06-drawing.out` |
| C-7 | `-m codist.doctor --preflight supervisor`，仓外 TEMP/TMP，exit 0。 | `c07.out` |
| C-8 | `git diff --check -- src/codist tests`，exit 0。 | `c08.out` |
| C-9 | 全部满足行数上限。 | `c09.out` |
| C-10 | 7 条预期红测，变异脚本 exit 0。 | `mutations.out` |

| 文件 | r1 | r2 | 上限 |
|---|---:|---:|---:|
| `drawing.py` | 1676 | 1651 | 1676 |
| `arch_register.py` | 488 | 483 | 489 |
| `prd.py` | 804 | 804 | 816 |
| `supervisor.py` | 400 | 400 | 400 |
| `review_record_gate.py` | 396 | 395 | 400 |
| `review_inputs.py` | 382 | 382 | 400 |
| `supervisor_queue.py` | 367 | 388 | 400 |

## 完整交付清单

- 本轮生产代码共八个文件。`src/codist/arch_register.py`、`review_record_gate.py`、`drawing.py`、`drawing_arch_pin.py`、`drawing_checks.py`、`drawing_rituals.py`、`supervisor.py`、`supervisor_queue.py`。
- r1 已有且随本次交付的其余改动。`src/codist/arch.py`、`codes.py`、`doctor.py`、`prd.py`、`review_inputs.py`，以及 `tests/fixtures/emitted-codes.json`、`tests/test_arch_register.py`、`tests/test_prd_register_review_gate.py`。
- 新文件 `tests/test_document_registration_cutover.py` 当前未跟踪，须随上述文件交付。施工报告为本文件，原始证据与变异脚本在 `run/toolfix-b9-r2/`。

## 未做项与补充验证

- 补充回归中，`amend --apply` 中断恢复、幂等注册和督导队列共 15 tests 通过。见 `apply-smoke.out`。
- 补充探测发现既有失败。将图纸三个生产模块替换为修改前版本后，waiver 断言和三个 align 收口用例仍以同样断言失败，见 `extra-original-drawing.out`。复现 r1 ARCH CLI 注册接缝时，ratchet 代表用例仍出现夹具警告断言和锁前校验同步断言冲突，见 `extra-arch-r1.out`。这些补充用例留待各自的修复项，本轮派工套件通过。
- 外审复跑与 Git 提交留给督导。注册测试与变异均在临时根和临时账本中进行。受保护路径状态和 Git 暂存区为空，HEAD 与开工时一致，见 `guard.out`。
