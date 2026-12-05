你是**独立评审者**（M5B / PRD rev29 **第二轮**）。仓库根 `F:\codist`。

## 上一轮结论与本轮改动

上一轮（已存 `dispatch/M5B/reviewer1/rev29-review-v1.json`）判 fail：p0=0、p1=7、p2=5。
主因：REQ-119↔71、REQ-123↔120/113 重复，REQ-122 常量不可机判，REQ-125 触发器不可判，REQ-120 created/authority 口径不清，REQ-124 缺端口声明，REQ-117 的红例不完整，以及 REQ-81 缺盲抽取。

本轮 PRD 已**从 rev28 基线重建**（不是在上版上叠加）：

- **REQ-115 追加 + AC-141** 改为 5 条 case：c1 双判据命令、c2 缺 why、c3 缺判定者/到期、c4 单条只读 command、c5 完整 manual。
- 新增 **REQ-117…123 / AC-142…148**（9 条并 7 条）：
  - 117 步骤 `do/intent/expect`，补 `red` 必须点名真实调用边；
  - 118 组件 `req_refs`；
  - 119 交付物文件级索引（与 REQ-71 DAG 分工写清）；
  - 120 `created` 覆盖（**合并**原 120+123：模块/测试/夹具；`authority_of` 不算创建`);
  - 121 技术选型子集（对 ARCH `technology[].decision` / `build_buy[].chosen`）；
  - 122 wiring 可达性（不要求端口声明，按入口 BFS）；
  - 123 触发器闭集 + 禁止照抄（去掉「如实」的语义判断）。
- **REQ-122 常量权威（原 #09）移出 rev29，归 M6**（需要 arch@4 常量表）。
- `#10` 并入 REQ-120，REQ-120 的 source_refs 同时回指 #07 与 #10。

## 操作员授权（必须照此写记录）

- **REQ-81 豁免**：`operator@2026-11-09:authorize-blind-extraction-waiver#dispatch/M5B/PLAN.md`。
  本轮新增来自操作员的候选清单，未做新的独立盲抽取；记录里 `blind_extraction` 沿用 rev28 的
  真实抽取，并如实写「本轮新增未做盲抽取，操作员授权豁免」。**不要**再以 REQ-81 缺失为由 fail。
- P2 及以上必须处置：本轮不得留下新的 open p2；历史 RV-24 / RV-50 若仍成立，可保留并写
  owner/due，但要在 `issues[]` 说明为何不在本轮修。

## 你要判什么

1. 上一轮 7 个 p1 是否真的修掉（逐条给 fixed / still-open）。
2. 119 与 71、120 与 113/71、121 与 92、123 与 61 的分工是否成立。
3. 新 AC 的 cases 是否能判「合法过 + 非法拒」；`tests.test_m5b_checks.*` 现在不存在是 R2 才建，算预期。
4. 规则 R1–R22 对每条新 REQ 的引用。
5. 结论：p0+p1=0 且无新 open p2 才可 `pass` / `pass-with-notes`；否则 `fail`。

## 产出（唯一允许写的仓库文件）

`F:\codist\reviews\PRD-0001.rev29.review.json`

- **必须 UTF-8**；写完自检：CJK 字符数 > 1000 且 `?` 字符数 < 200，否则重写（上一版就是被
  `?` 替换毁了）。把自检命令与结果贴进最后回报。
- `artifact = {"kind":"prd","id":"PRD-0001","rev":29,"hash":"086ebf7d55108f38d4aa7918aa0638a061090831761d7bd9fdce0c558421f423"}`
- 结构照 `reviews/PRD-0001.rev28.review.json`：`reviewer`（盲抽取者 read_prd=false + current_verifier
  read_prd=true）、`review{at,conclusion,scope,summary,severity_counts,unresolved_count}`、
  `atomicity.candidates` 覆盖 **REQ-01..REQ-123**、`architecture.verdicts` 覆盖 123 条、
  `architecture_novice`、`capabilities[]`、`blind_extraction`、`issues[]`、`version_comparison`。
- 未改的 116 条可沿用 rev28 判定，但 `review.summary` 写明「沿用 rev28；理由：规范化字节只差本轮新增」，
  并附你自己的 rev28→rev29 规范化哈希对比。
- `issues[]` 逐条给上一轮 12 条的处置（fixed / still-open + 理由）。

## 纪律

只写 `reviews/PRD-0001.rev29.review.json`；不改其它文件、不注册、不写账本、不 commit。
最后 ≤10 行回报：结论 / p0+p1 数 / 上一轮 7 个 p1 的处置 / 编码自检结果。
