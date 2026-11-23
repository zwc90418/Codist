# DRW-0024 干跑处置（督导，2026-11-23T23:00+08:00）

> 干跑原文：`dispatch/DRW-0024/dry-run.md`（rev1，hash `b8d6c606…`）。结论：有缺口（7 条 P1、2 条 P2）。
> **不注册、不掩盖**：逐条改写图纸 rev2，再干跑一次。

| # | 干跑意见 | 我的处置（rev2 必须落进机器块） |
|---|---|---|
| P1-1 | AC-23 正负例互相冲突 + 夹具不是前置 | **保留 PRD 原命令与 exit 0**（正例，EP-06/W-06 e2e）；W-06 的 negative 改成"临时根里删掉覆盖该越界路径的 finding → 非零且首码 `E_REVIEW_BLAST_UNREPORTED`"；W-04 的 negative 改成"改受审字节 → `E_REVIEW_RECORD_STALE`"。`reviews/RV-0007` + `reviews/RV-0007.bundle.json` 由**督导在派 T04 前**造好并核验（写进散文 §5 与 T04 prerequisite 的自由文本） |
| P1-2 | T01/T02 缺生产接线 | T01 增加 `modified`：`src/codist/review.py`（`run --type code --artifact <bundle>` 的清单定位与放行前重验）；T02 增加 `modified`：`src/codist/review.py`、`src/codist/review_model.py`（三透镜与 delta 轴真接上 `review run`）。两棒都要有"真实入口 + 离线假通道"的 e2e 断言 |
| P1-3 | T04 没交代旧路径收敛 | T04 定位改为**复用** `review_schema`/`review_store`/`review_record_gate` 的既有绑定与放行链：交付 `review_report.py`（service，派生视图 + `check --blast`）+ `modified: src/codist/review.py`（加位置参数与 `--blast`）；明确"历史 `.report.md` 只读兼容，新报告只认 @2 JSON" |
| P1-4 | AC-18 反例不完整 | X-01/X-05 的断言补齐：恒真断言、未调用受审逻辑、漏条件、只引行号、break 三类边界证据、undeclared 只在别栏且 break 未引用 → 都要有可红的成对输入 |
| P1-5 | AC-184 历史样本没钉死 | T03 增一条静态清单：固定 AC 所指 45 份 @2 报告（路径 + 原字节哈希 + 旧判），另核对新增 2 份；新报告省略 `lenses.arch` 不能逃过判据；五条判据接 `review_rubric` 既有 macro/micro，不另产判决 |
| P1-6 | 码表闭集没锁定 | T04 增：17 个 block 码 + 12 个 code finding 码的完整枚举与可执行 fix；未知 finding code 走生产校验被拒；原字节回放 `P2-JOINT-AC` 保持原判 |
| P1-7 | T05 自相矛盾 | T05 交付实际生产物：派发前骨架生成、`doctor` 的 `worker/*.md` 60 行检查、`worker/<type>.md` 卡片本身；从既有 schema 与 `review_model.axes` 取权威值；删掉"测试消费 `review_report#main`"这类自证消费 |
| P2-1 | 900 行不是预算 | 新增文件按 400 行棘轮；确实要超的（`review.py` 等存量）走既有审批上限，不新增例外 |
| P2-2 | ImportError 不算真红 | 五个 C-01 改为"测试文件存在、调用真实接缝、因指定断言失败"的红收据 |

**硬约束（rev2 起草时必须遵守）**：不新增第二份评审真值；不动 `reviews/**`（夹具由督导造）；不把判定写成恒真；
AC 命令逐字不变（20 条 case）；每条 AC case 仍有唯一 `expected` 绑定。
