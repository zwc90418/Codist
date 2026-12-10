# DRW-0059/T02 证据收尾轮

本班职责：不改代码，只补本轮门禁证据、请求宿主复审；正式复审通过后，在当前运行目录写 done 报告并正常退出。本轮不是验收；不得改五文件冻结字节，不得修 F-03/F-04 范围事实，不得做多图重开预防性改造。

## 已核事实

- 宿主已按当前 HEAD 重建五文件累计包；本轮正式 @2 通过后，只有结论为 pass 或 pass-with-notes 且无未解决 P0/P1 时，才可写 done。
- 当前五文件冻结 SHA-256：D-04 `fde894504324c4c0e1afce0b2b5f2e73184e251499396341447d61234813e476`；D-05 `0ffdfff1cda3b2c9d498d0141c6c62e5a6e4f310db404b4fdb26654884920358`；接线 A `d002178a41ddfd66dd1463541fbd4a7a721b379945310998f33fc97e3b020413`；接线 B `121135cced58bdd4ba36e0152bae580f70b5060c4b30390f1429536c712a12bd`；D-06 `5f339663a116e7422c7023b0828fc3fe266a5da62ac2a3321dbb95ced44852ab`。
- 最后修复已闭合过滤视图头哈希、双 continue 归属、裁决字段一致性与过滤子序列漂移；轮内 r1 的行为 P1/P3 已继续修复，最终字节由本轮正式 @2 裁决。REQ-161/AC-187/AC-170-c5 明确 declared 不是允许写集，两接线文件属 T02 必要范围。

## 门禁与复审

1. 先跑 C-04、C-05、C-06 与 `tests.test_supervisor_resume tests.test_supervisor_authority` 聚焦套件，保存原始输出；五文件哈希必须与上文一致。
2. 在**当前运行目录**写 `review-request-1.json`，内容绑定本 prompt 的 task、dispatch_id、run_id，round=1、type=code。不要写 dispatch 下的 canonical 请求；宿主已在 worker 启动前签署本派工累计包授权，外部只核验身份并原样转发。
3. 有界等待 canonical `review-result-1.json`，核验 bound_dispatch_id、bound_run_id、round 与 request_sha256，再读正式报告。若报告短暂不可读，可有界重试，不得改结论。若 pass/pass-with-notes 且无未解决 P0/P1：在当前运行目录写 report.md，首行 `STATUS: done`，列门禁证据、累计报告与本轮报告哈希、范围披露，**不要创建 terminal.json，正常以退出码 0 结束**。若 fail、回执不匹配或超时：写 `STATUS: blocked`，并创建 terminal.json，terminal_state 写 propose_pending；不得自行改评审结论。
4. 不写 Git、账本、注册表、图纸、正式评审报告、源码禁止模块或 canonical bundle 与 diff。只写当前运行目录证据、复审信号、report.md、terminal.json。

## 只读引用

- reviews/DRW-0059.T02.cumulative-r2.json
- dispatch/DRW-0059/T02/run/host-cumulative-publish-r2.json
- src/codist/supervisor_resume.py
- src/codist/supervisor_wake.py
- src/codist/supervisor_authority.py
- src/codist/supervisor.py
- tests/test_supervisor_resume.py
- tests/test_supervisor_authority.py
- tests/test_supervisor_wake.py
