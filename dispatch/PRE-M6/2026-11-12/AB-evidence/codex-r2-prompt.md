# 只读复审（r2）：PRE-M6 A+B

你在 `F:\codist` 做只读复审。**不要运行测试套件**（约 6 分钟、可能挂住）；只读代码/测试/文档。

r1 结论（`dispatch/PRE-M6/2026-11-12/AB-evidence/codex-r1.md`）是 2×P2 + 1×P3，无 P0/P1。本轮改动：

1. **P2（case 正则 Unicode 边界）**：`src/codist/drawing_checks.py` 的 `_CASE_MENTION_RE`
   从 `\b(...)\b` 改为 ASCII 标识符 lookaround：
   `(?<![A-Za-z0-9_])(AC-\d+)\s*(?:/|\s)\s*(c\d+)(?![A-Za-z0-9_])`。
   新增 `tests/test_m5c_rules.py::StepEvidenceContract::test_ac_case_mention_ascii_boundary_accepts_chinese_adjacent`
   覆盖 `证明AC-149/c1`、`AC-149/c2通过`、`AC-149/c9不存在`。
2. **P2（测试绕过总入口）**：新增
   `test_run_checks_reaches_wiring_and_case_checks`，直接调 `drawing_checks.run_checks(block, prd, findings)`
   断言 `E_WIRING_NO_NEGATIVE_CODE` 与 `E_AC_CASE_UNPROVEN` 都出现；另新增
   `test_wiring_negative_valid_code_accepted`（合法码不报缺码/未知码/复用）。
3. **P2/P3（schema 推导版本未锁）**：三条 `*_is_v7_only` 测试各加一段**不显式传 `version`**、
   仅靠 `block["schema"]="codist/drawing@6"` 推导版本的断言。
4. **P3（skill prose 过强）**：`skills/codist-flow/SKILL.md` 改成
   「red 与 wiring 码、case 点名写错会被拒，复用只给 warning」；「每步 expect 点名」改成
   「每个 case 至少被本任务一步 expect 点名」；反例补「若没有其他步骤覆盖该 case」；prose 补 manual 整条跳过。

## 请回答

① r1 的两个 P2 是否真的修掉了？逐条给证据（文件:行、正则行为、测试断言）。
② 修 P2 有没有引入新的 P0/P1/P2？特别注意：
   - ASCII lookaround 是否漏掉合法点名或误匹配（`AC-149x`、`XAC-149/c1`、`AC-149/c10`）；
   - `run_checks` 集成测试是否因为其他 finding 噪音而“偶然通过”；
   - 三条 schema 推导版本的断言是否真的锁住了门控。
③ skill 的正例/反例现在还和判据一致吗？有没有新的 P3。
④ 除已修项外，还有没有 P0/P1/P2（若没有，明确写“无”）。

## 输出

先给结论（P0/P1/P2 数量），再逐题列 finding；P3 可简短。不要改文件、不要 `git commit`、不要跑全量测试。
