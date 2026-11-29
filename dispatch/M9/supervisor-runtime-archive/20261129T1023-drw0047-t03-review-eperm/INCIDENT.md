# 事故记录：评审产物 DACL 让 codex worker 读不到（EPERM）

- 时间：2026-11-29 10:23（T03 第 3 轮，D-dbccef5612404842b869be2051835b0e / b349111092d8483c8eff33c0a6f1dc02）
- 现象：worker 报 `EPERM: operation not permitted, open '...review-runs/D-dbccef.../1/candidate.json'`，
  并且读不到 `reviews/D-dbccef5612404842b869be2051835b0e.json`；两次不同 dispatch 复现。
- 查证：`icacls` 显示这两类文件只有 `SYSTEM:(F)`、`Administrators:(F)`、`OWNER RIGHTS:(F)`，
  是评审子进程在沙箱里写出时生成的受限 DACL（继承被抑制）。对照 `reviews/REVIEW-DEBT.json` 是正常继承 ACL。
  同期的评审报告（D-9982b2ee、D-7affa6f3）也是同一形状——T01 时代 worker 走 agy，能读；本轮 worker 走
  codex sol，被沙箱令牌拒绝。
- 处置：`icacls` 给已存在的报告与 `review-runs` 树补 `cui:(R)`；新报告仍会带受限 DACL，所以在 T03 的
  班前指引里明确「读不到报告不算阻塞，以桥回执字段为凭证，findings 分类留给督导验收时复核」。
- 遗留：这是评审桥与 Windows 沙箱的接口缺陷（评审产物应可被同仓 worker 读取）。修法属于评审桥模块，
  不在当前图纸写集；登记为收口后必修项，收口前不扩散到更多任务。
