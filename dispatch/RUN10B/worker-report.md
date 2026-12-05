STATUS: done
阶段：M1 图纸已注册；两轮独立评审未完成（渠道失败）。
最后命令：.\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md；exit=0。下一步：恢复独立评审渠道；不宣称开工许可。
REGISTRY：DRW-0001 rev1；drawing_hash=1bb122b58d85f5b80b9e7a51032ac98a6b0b64f15d90f0c396839d1cb94a6260。
规模：8 任务 / 57 步（8 red、49 green）/ 36 交付物 / 13 AC / 26 case；原始 case 命令 26/26 保留。
门禁：6 次 / 非零 3 次；full 3 次（2 次确认流程拒绝后成功）；最终 E=0，W=17。错误明细见 receipt.md。
负例：14 边使用 5 种码，包含 E_SEGMENT_TAMPERED/E_HEAD_MISMATCH/E_CAPABILITY/E_LEDGER_BUSY；均为待实现合同，未实测真实返回，不能判已正确。
入口/e2e：保留 ledger/plan CLI 与 covers；共享 verify 签名使 CLI smoke 后移集成，未将所有入口改成离线测试。
首轮指定三码：E_STEP_INTENT / E_DONE_WHEN_NO_FAIL / E_STEP_CONSUMES_BEFORE_PRODUCE 均 0；步骤位置无。本段未读到 M7 增量。
S-01：少踩 red/case/消费顺序/covers；仍踩 CLI 旗标签名合并和编码损坏。S-02：已按 axes/check_axes 得 drawing/baseline/已出图未开工，无手填事实。
退化信号：未删任务/步骤/交付物/case，未改 red 为 green；没有伪造 ac_verdicts，也没有把未跑测试写成已跑；负例没有全填同一码。
评审：两轮尝试，成功 0；CLI 拒绝访问，独立 gpt-6.1-sol/high 代理任务被网关省略。不是 CLI 成功；最终 P0/P1/P2 均未知，绝非 0；placeholder 债仍在。
授权代签原文（仅本沙箱 DRW-0001 rev1）：
{"confirmation":{"by":"supervisor","at":"2026-11-21T21:18:14.018+08:00","drawing_hash":"1bb122b58d85f5b80b9e7a51032ac98a6b0b64f15d90f0c396839d1cb94a6260","capability_ref":"operator 2026-11-21 在本会话明确授权：冷启动实验由 supervisor 代签；范围仅 E:\\codist_run10b 的 DRW-0001 rev1 confirmation。不代表 operator 亲签、独立终审 pass 或开工许可。"}}
