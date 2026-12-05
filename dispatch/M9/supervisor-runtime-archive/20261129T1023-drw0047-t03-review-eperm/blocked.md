STATUS: blocked

# DRW-0047/T03 评审读权限阻塞

- Dispatch ID: `D-76b40da9f6604aadbdda1a5d683cfdd7`；Run ID: `77315252459549ec88d34860541b2d86`。
- `review-result-1.json` 已匹配 dispatch、run、round 和请求 SHA-256 `dcbbe62071fa3d02e554c3aa00e59c771812f00855a4698638132a13584ecbe7`，状态为 `completed`。回执绑定报告 `reviews/D-76b40da9f6604aadbdda1a5d683cfdd7.json`，声明 SHA-256 `d72a1c3c85a75c8e41c01535d5d587395405ccb0475e62c865f13656931bdd71`。
- 当前 worker 对正式报告及 `review-runs/D-76b40da9f6604aadbdda1a5d683cfdd7/1/candidate.json` 都收到权限拒绝。无法独立核对报告摘要、评审结论或 findings；没有写 `report.md`，没有请求下一轮，也没有判定验收。
- **propose(continue)**：请宿主通过本会话获准读取的只读渠道提供与回执 SHA-256 一致的报告字节（不修改已注册报告或确认）。随后核验摘要、处理实际 findings，再按评审结果报结。

## 实现

- F-04 / X-04、X-07：`src/codist/review_channel.py:798` 统一以 `Popen` 流式收取 git archive。超过 32 MiB 即终止生产者，不再先收完整输出，也不读取 mock 内部属性。越限仍按 `snapshot_unavailable` 拒绝。
- F-06 / X-08：`src/codist/review_channel.py:944` 对最终核验设置 32 MiB 累计读取预算。当前束、轮内束、源码快照、作答、候选与前轮证据共享预算；超限走 `system_fault/malformed_report`，不确认新轮次。额外离线核验覆盖前轮候选越限。
- X-03：未改退出口径。协作 runner 和可杀路径确认退出；非协作 runner 有界返回，披露 `runner_exited=false` 及原因，取消围栏禁止事后发布。AC-208 四项和取消回归均通过。
- 基线 1410 行，现 1402 行（净减 8，低于 1415）；623 条既有断言行逐字、按顺序保留。

## 既有替身迁移

- `test_hardening_isolation_retry_and_error_classification`：归档成功与无 HEAD 的两个替身从 `run` 移到 `Popen`。
- `test_r4_f01_f02_f03_f05_f06_hardening`：固定 OID 用例拆开 `rev-parse` 和 `archive`；前者仍桩 `run`，后者桩 `Popen`。
- Round-9 F-06：字节上限、文件上限、`snapshot_unavailable` 三处归档桩改落 `Popen`。三处 F-05 报告夹具原样保留。

## 门禁

| 门禁 | 意图 | 命令 | 退出码 | 证据 | SHA-256 |
|---|---|---|---:|---|---|
| C-01 | red | `{python} -m unittest tests.test_review_bridge` | 1 | `run/C-01.out` | `b29d317114c66b8222f3cb70fd1ad1b166670e483d8a370207504999576a65c5` |
| C-02 | green | `{python} -m unittest tests.test_review_bridge` | 0 | `run/C-02.out` | `c26dff6645c443f32597f4edfe78865aaa94f700e0d8611a8eb0d487f9a75547` |
| C-03 | green | `{python} -m unittest tests.test_review_bridge` | 0 | `run/C-03.out` | `371c75a1318c905970a1596daec9f5a4c044b2defb5a575c8ae31b4c51bbe6c3` |
| C-04 | green | `{python} -m unittest tests.test_review_channel tests.test_m6_review` | 0 | `run/C-04.out` | `b8992a92af1909dc858680277c063d2251d62542ee51cefef9486f841f6dffbd` |
| C-05 | green | `{python} -m codist.arch check arch/ARCH-0001.md --root . --json` | 0 | `run/C-05.out` | `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2` |

- C-01 在实现修改前恰好两条新测试失败；C-02/C-03 各 28 项通过；C-04 只读跑道 107 项通过。C-05 `findings: []`，仅有非阻断的 `W_ARCH_BUDGET_UNCALIBRATED`。
- 只改两个授权源码/测试文件以及本任务/本轮证据。未改账本、图纸、已注册确认或队列；无 Git 写操作，未启用 Goal 或自循环。

## 本轮评审阻塞：D-dbccef5612404842b869be2051835b0e

- 运行 `b349111092d8483c8eff33c0a6f1dc02`，第 1 轮。宿主回执 `review-result-1.json` 为 `completed`，任务、派工、运行、轮次与请求 SHA-256 均匹配。请求 SHA-256：`21495448426707913d8c59a9d66361e498d90e632986ed22449a187cea56a591`。
- 宿主声明正式报告 `reviews/D-dbccef5612404842b869be2051835b0e.json`，报告 SHA-256：`4d7eb1d15265b7e0ee54cee505c7a46c1e7c8cafc83771700446e69c28e238ce`。正式报告和本轮发布证据的 `candidate.json` 读取均返回 `EPERM`。报告摘要未能独立复算，评审结论与 P0/P1/P2 均未核验。
- `propose(repair)`：请督导为本轮报告提供只读访问，或由宿主投递可验证、绑定上述派工/运行/轮次及报告摘要的结论与 findings，再继续收尾。上一轮的 `pass-with-notes` 与 1 条 P3 只作先验，不替代本轮结论。
- C-01 至 C-05 原证未重跑、未覆盖；逐字节副本及 `run/workers/b349111092d8483c8eff33c0a6f1dc02/gate-results.json` 已核对，退出码依次为 1、0、0、0、0。未改实现、测试、此前的 `report.md` 或 `receipt.md`，未发布 `ready_to_accept`。
