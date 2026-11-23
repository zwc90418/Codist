> 对象：`drawings/DRW-0024.md` rev1，`drawing_hash = b8d6c606…`

# 干跑结论：有缺口

20 项 AC 的命令和步骤绑定都对。**不能签的是施工合同**：AC-23 把同一条命令同时当作通过和拒收证据；其余几项也能在生产入口未接线的情况下靠单测变绿。

## P1（必须改）

1. [`drawings/DRW-0024.md:328` W-04、`drawings/DRW-0024.md:357` W-06、`drawings/DRW-0024.md:1108` T04/C-04] **AC-23 的正负例互相冲突，夹具也没成为前置。** PRD 钉死原命令退出 `0`；EP-06 把它当正例，W-04 却要求同一调用拒收并报 `E_FIELD_OUT_OF_RANGE`。现有拒收路径返回 `2`，`check` 仍必填 `--type`，不识别位置参数和 `--blast`（`src/codist/review.py:81`、`src/codist/review.py:181`）。`reviews/RV-0007` 不存在，T04 的 `prerequisite` 只查 PRD 注册。→ 保留原命令及退出 `0`，由督导在派工前交付并核验绑定报告、diff、任务声明的合格夹具；另在临时根用同一 CLI 验证缺对应 finding 时非零、首码为 `E_REVIEW_BLAST_UNREPORTED`。W-06 的 stale 负例另证：目前 `negative.error` 写 blast 码，`error_code` 写 stale 码，绑定的 AC-25 并不要求改受审字节。

2. [`drawings/DRW-0024.md:479` T01/X-02、`drawings/DRW-0024.md:763` T02/D-02、`drawings/DRW-0024.md:795` T02/modified] **T01、T02 缺生产接线，不能等 T04 再补。** `CodeBundle` 的消费者只声明在测试交付物里；`review run` 仍按必填 `--artifact` 读取对象并走探针，`review_model.axes` 对 code 恒算 baseline；代码放行另走 `submit.accept_code`（`src/codist/review.py:173`、`src/codist/review.py:792`、`src/codist/review_model.py:476`、`src/codist/submit.py:674`）。→ T01 明领 CLI 清单定位和放行重验：**不改旧清单**，分别改一份受审代码或任务证据，旧报告都须 stale。T02 明领运行、轮次轴及校验接线，证明同派发第二轮真走 delta。两棒各自用真实入口、离线假通道收口，不以测试类调用新类代替。

3. [`drawings/DRW-0024.md:329`、`drawings/DRW-0024.md:359` 两条 `wiring.to`，`drawings/DRW-0024.md:1268` T04/modified] **T04 没交代旧评审路径如何收敛到单一真值。** 图把生产入口接到拟建的 service `review_report#main`，却只声明新服务和测试文件。现有 `review.py` 生成带机器块的 `.report.md` 运行记录，`review_schema` 已负责 @2 校验和序列化，`review_store` / `review_checks` 已有绑定及放行链（`src/codist/review.py:896`、`src/codist/review.py:969`、`src/codist/review_schema.py:924`、`src/codist/review_record_gate.py:135`）。→ 保留 `review.py` 为 CLI，把 T04 定为复用既有 schema、绑定和放行链的服务；明确历史 Markdown 只读兼容、新报告只认 JSON。AC-20 别只查本来就不存在的 `review.jsonl`：还须证明只剩 `review.md` 时不能放行。

4. [`drawings/DRW-0024.md:689` T02/X-01、`drawings/DRW-0024.md:713` T02/X-05] **AC-18 漏了会产生假绿的反例。** X-01 写了识别恒真断言，却没钉住未调用受审逻辑、漏条件、须定位测试位置、仅引用行号就判已覆盖，以及 break 的并发／异常／资源三类证据。低概率假设在 `must_not` 有提，但未绑到账本可复核的 c1 反例。X-05 没明确覆盖「相关 finding 只在别栏、break 未引用」及 baseline/delta 同组反例（`prd/PRD-0001.md:2278`）。→ 给原用例加成对输入，核对真实 `run/check` 结果、finding 位置及调用计数，不改命令。

5. [`drawings/DRW-0024.md:928` T03/X-01、`drawings/DRW-0024.md:994` T03/consumes] **历史回放写了目标，没钉住样本和生效边界。** 缺证据 P1 不接收已在 X-02，45 份回放也已在 X-01；但当前 `reviews/` 顶层有 **47** 份独立 @2 JSON，其中 **9** 份 ARCH 无五条新透镜。2026-11-23 新增的两份是 `PRD-0001.rev37.review.json` 和 `ARCH-0001.rev29.review.json`。→ 固定 AC 所指 45 份的路径、原字节哈希与逐份旧判，另核对两份新增存量；新报告仅靠省略 `lenses.arch` 不能逃过新规则。五条判据接入既有 ARCH macro/micro 校验（`src/codist/review_rubric.py:1208`），不另产判决；T03 不应以 type=code 专用清单为生产前置，ARCH 证据由调用层传入纯判据。

6. [`drawings/DRW-0024.md:55`、`drawings/DRW-0024.md:1176` T04/X-04] **码表验收没锁定闭集和归属。** X-04 未钉死 17 个 block 码及 12 个 code finding 码的完整集合；现有 schema 对 finding code 只查非空（`src/codist/review_schema.py:763`）。`BLOCK_CONFIRM_REQUIRED` 是已有流程阻塞码，只是被 `code_registry` 有意排除；这与缺少 `E_REVIEW_BLAST_UNREPORTED` 判定不是一回事（`src/codist/code_registry.py:23`）。→ 按 `reqdiscuss/codist/REVIEW.draft.md:170` 和 `reqdiscuss/codist/REVIEW.draft.md:194` 锁定枚举及可执行 fix，明确旧校验码在 @2 的触发语义；走生产校验验证未知 code finding 被拒，同时原字节回放 `P2-JOINT-AC` 保持原判。不要以通用字段码代替业务拒收码。

7. [`drawings/DRW-0024.md:1400` T05/D-01、`drawings/DRW-0024.md:1417` T05/consumes、`drawings/DRW-0024.md:1447` T05/modified] **T05 声称有消费者，又豁免了消费者。** `scaffold` 只有 `propose`，`doctor.check_skills` 走 skill 的 50/200 行限制；T05 不声明接入口、不交付实际 `worker/*.md` 卡片，测试反而消费 `review_report#main`（`src/codist/scaffold.py:12`、`src/codist/doctor.py:760`）。→ 把派发前生成、doctor 检查、实际卡片列成生产交付；从现有 schema 与 `review_model.axes` 取权威值。c1 用真实骨架产物交给对应校验器，c2 走 doctor 证明五类坏卡被拒、skill 原限不变。

## P2（建议改）

1. [`drawings/DRW-0024.md:189` ceilings] **900 行不是施工预算。** 它与 M8a 的图纸口径一致，但仓库对无基线超限新文件的棘轮是 **400 行**（`src/codist/arch_review.py:275`、`src/codist/arch_ratchet.py:225`）。五模块层级与 ARCH rev29 一致；主要粒度风险是 T04 同时接 CLI、报告、闭集和兼容回放。建议先划清接缝，再按判据分验，别把新增逻辑堆回已有超限入口。
2. [`drawings/DRW-0024.md:425` 等五个 C-01] **缺测试文件的 `ImportError` 不算业务红。** 五个 C-01 都是额外 red 步，不是漏绑的 AC；但红收据应能证明测试已发现、调用了真实接缝，并因指定断言失败，而不是模块根本没加载。

## 我确认没问题的点（简短）

JSON 与 Markdown 机器块一致，重算哈希一致。五个 `produces` 和 `authority_of` 名义上一一对应，六条 wiring 的端点均能解析到图内声明；这不等于生产接线已成立。`T01 → {T02,T03} → T04 → T05` 无环；AC-23 只归 T04，不要求其他四棒提前跑通。**未执行验收或测试套件，未写文件、改 Git 或注册。**

25 条 `steps[].run.cmd` 均与 PRD 命令逐字相同：20 条 green 的期望退出码也一致，各有唯一 `expected` 绑定；另外 5 条是复用首项命令的 red。下表的连续编号按 case 顺序一一对应。

| PRD `verify` | 图纸 `run → expected` |
|---|---|
| AC-18 c1–c5，`prd/PRD-0001.md:2278` | T02 `C-02…06 → X-01…05` |
| AC-19，`prd/PRD-0001.md:2312` | T02 `C-07 → X-06` |
| AC-20，`prd/PRD-0001.md:2321` | T04 `C-02 → X-01` |
| AC-21，`prd/PRD-0001.md:2330` | T04 `C-03 → X-02` |
| AC-23，`prd/PRD-0001.md:2348` | T04 `C-04 → X-03`；绑定正确，执行合同有冲突 |
| AC-24，`prd/PRD-0001.md:2357` | T04 `C-05 → X-04` |
| AC-25，`prd/PRD-0001.md:2366` | T04 `C-06 → X-05` |
| AC-184 c1–c5，`prd/PRD-0001.md:5163` | T03 `C-02…06 → X-01…05` |
| AC-185 c1–c2，`prd/PRD-0001.md:5197` | T01 `C-02…03 → X-01…02` |
| AC-192 c1–c2，`prd/PRD-0001.md:5340` | T05 `C-02…03 → X-01…02` |