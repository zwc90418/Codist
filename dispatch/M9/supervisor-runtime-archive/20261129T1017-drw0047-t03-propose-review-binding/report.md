STATUS: done

# DRW-0047/T03 收尾报告

本轮只复核证据并补齐报告。派工 `D-7e93c422f4194c8bb101f6e94cc00bb6`，运行 `fb3ff1ea6a784c12a15aae48fa0ea9ee`。`done` 表示报告已交付，不代表验收。

## 实现复核

- F-04 / X-04、X-07：`src/codist/review_channel.py:798` 统一流式读取 git archive；超过 32 MiB 即终止生产者，仍以 `snapshot_unavailable` 拒绝，不按 mock 内部属性选择路径。转发型替身回归见 `tests/test_review_bridge.py:3704`。
- F-06 / X-08：`src/codist/review_channel.py:944` 对请求锁内的最终证据核验设 32 MiB 累计读取预算；超限以 `system_fault/malformed_report` 收尾，不确认新轮次。累计预算回归见 `tests/test_review_bridge.py:3731`。
- X-03：可杀路径与协作 runner 确认退出；不响应的 in-process runner 有界返回，回执披露 `runner_exited=false` 和原因，取消围栏拦截事后发布。终态见 `src/codist/review_channel.py:1388`，非协作回归见 `tests/test_review_bridge.py:3582`。
- 当前两份源码和 `task.diff` 的 SHA-256 均匹配上一轮 `code-bundle.json`。桥模块复核为 1402 行，上轮起点 1410 行（净减 8，低于 1415 行）；上轮记录 623 条既有断言逐字保留。三处 F-05 夹具例外原样保留。
- 上轮迁移的替身：`test_hardening_isolation_retry_and_error_classification` 的归档成功及无 HEAD 两处改到 `Popen`；`test_r4_f01_f02_f03_f05_f06_hardening` 保留 `rev-parse` 的 `run` 桩、归档改用 `Popen`；Round-9 F-06 的字节上限、文件上限和 `snapshot_unavailable` 三处归档桩改到 `Popen`。两条只读回归跑道未改。

## 门禁

| 门禁 | 意图 | 命令 | 退出码 | 证据 | SHA-256 |
|---|---|---|---:|---|---|
| C-01 | red | `{python} -m unittest tests.test_review_bridge` | 1 | `run/C-01.out` | `b29d317114c66b8222f3cb70fd1ad1b166670e483d8a370207504999576a65c5` |
| C-02 | green | `{python} -m unittest tests.test_review_bridge` | 0 | `run/C-02.out` | `c26dff6645c443f32597f4edfe78865aaa94f700e0d8611a8eb0d487f9a75547` |
| C-03 | green | `{python} -m unittest tests.test_review_bridge` | 0 | `run/C-03.out` | `371c75a1318c905970a1596daec9f5a4c044b2defb5a575c8ae31b4c51bbe6c3` |
| C-04 | green | `{python} -m unittest tests.test_review_channel tests.test_m6_review` | 0 | `run/C-04.out` | `b8992a92af1909dc858680277c063d2251d62542ee51cefef9486f841f6dffbd` |
| C-05 | green | `{python} -m codist.arch check arch/ARCH-0001.md --root . --json` | 0 | `run/C-05.out` | `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2` |

C-01 是实现改动前的原始红证：两条新增用例失败（归档生产者未提前终止、累计预算未拒绝）。C-02、C-03 各 28 项通过，C-04 两条只读跑道共 107 项通过，C-05 `findings: []`，仅有非阻断警告 `W_ARCH_BUDGET_UNCALIBRATED`。退出码与上一轮机器记录一致；未重跑门禁或全套测试。

## 评审与交接

- 上一轮宿主评审第 1 轮回执 `review-result-1.json` 为 `completed`，绑定 `D-76b40da9f6604aadbdda1a5d683cfdd7` / `77315252459549ec88d34860541b2d86`。请求 SHA-256 已复算一致；正式报告路径和声明摘要见 `receipt.md`。
- 据督导核对，上一轮结论 `pass-with-notes`，只有 1 条非阻断 P3：累计预算用例只验证超限终态，覆盖不到「先读完再拒绝」的回归。本会话不能直接读取正式报告，未将督导核对写成本轮独立评审，也未重启评审。
- 据督导核对，上一轮 `BLOCK_WORKER_DENYLIST` 源于扫描遇到不可读的临时目录，并非检测到越权改动。本轮未改实现、测试、原证、账本、图纸、注册确认、评审记录或队列，未做 Git 写入，未启用宿主 Goal 或自循环。
- 自动收据要求正式评审绑定本轮 dispatch/run，上一轮已完成的评审不能由 worker 改绑。`propose(continue)`：请督导决定是否通过获授权的只读方式接收上一轮评审，或授权本轮绑定的宿主评审；不把旧评审冒充本轮发布凭证。
