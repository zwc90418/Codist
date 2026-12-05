你是**独立评审者**（M5B / PRD rev29 **第三轮**）。仓库根 `F:\codist`。

## 上一轮（v2）结论与 v3 改动

v2 判 fail：p0=0、p1=4、p2=4。v3 已逐条修：

1. **M5B-R1-04 / REQ-120**：条文改为「`created` 覆盖 **或** 本图声明且工作树已存在的既有文件」；
   `authority_of` 仍不算创建；**引用的测试方法必须在文件里按 AST 真实存在**（文件存在不算）；
   AC-145 增加 c6（方法缺失拒）、c7（同任务先引用后创建拒）、c8（既有文件免 created 通过）。
2. **M5B-R1-05 / REQ-121**：改为命中 `technology[].decision` 或 `build_buy[].chosen.id`（chosen 为字符串取自身），
   AC-146 增加 c5（chosen={id,why} 通过）。
3. **M5B-R1-07 / REQ-120（原 #10）**：测试方法覆盖改由「AST 存在性」判，文件级 created + 方法存在；见上。
4. **M5B-R1-09 / R2-01 / REQ-123**：闭集补 `concurrency`；**删掉「照抄」规则**（误拒合法同集合）；
   空 `touches` 允许；AC-148 改为 c1 非闭集词、c2 模块名、c3 空、c4 合法。
5. **M5B-R2-02 / REQ-122**：入口自身不计可达，且每个入口必须有出边；
   AC-147 增加 c3（孤立入口拒）、c5（多入口共用首条边、各自有路径通过）；unknown 节点仍拒。
6. REQ-117/118/119/115 与 AC-141…144 未改。

## 操作员授权（必须照写）

- **REQ-81 豁免**：`operator@2026-11-09:authorize-blind-extraction-waiver#dispatch/M5B/PLAN.md`。
  沿用 rev28 真实抽取；本轮新增来自操作员候选清单，未做新盲抽；如实写豁免，不再据此 fail。
- **P2 必须处置**：不得留下新的 open p2；历史 RV-24 / RV-50 可保留并写 owner/due。
- 结论：p0+p1=0 且无新 open p2 才可 `pass` / `pass-with-notes`。

## 你要判什么

1. 上一轮 4 个 p1 + 4 个 p2 是否真的修掉（逐条 fixed/still-open）。
2. REQ-120 的「既有文件」「AST 方法存在」「同任务顺序」三件事是否都能由图纸校验器判。
3. REQ-121 `chosen.id`、REQ-122 入口出边、REQ-123 闭集/空值是否成立。
4. 新 AC cases 是否能判正反例（`tests.test_m5b_checks.*` 不存在是 R2 才建，算预期）。
5. 规则 R1–R22 引用。

## 产出（唯一允许写的仓库文件）

`F:\codist\reviews\PRD-0001.rev29.review.json`

- **UTF-8**；自检 CJK > 1000、`?` < 200，贴命令与结果。
- `artifact = {"kind":"prd","id":"PRD-0001","rev":29,"hash":"59e8ef88ce45367e2aaf64bb0a6fc918a5d418a1a9e6a74715b6c6fe91d150af"}`
- 结构照 rev28：`reviewer`（盲抽取者 read_prd=false + current_verifier read_prd=true）、
  `review{at,conclusion,scope,summary,severity_counts,unresolved_count}`、`atomicity.candidates` 覆盖 REQ-01..123、
  `architecture.verdicts` 123 条、`architecture_novice`、`capabilities[]`、`blind_extraction`、`issues[]`、`version_comparison`。
- 未改的 116 条沿用 rev28 判定，summary 写明并附 rev28→rev29 规范化哈希对比。
- `issues[]` 逐条处置 v2 的 14 条（fixed / still-open + 理由）。

## 纪律

只写 `reviews/PRD-0001.rev29.review.json`；不改其它文件、不注册、不写账本、不 commit。
最后 ≤10 行回报：结论 / p0+p1 数 / v2 的 4 个 p1 处置 / 编码自检。
