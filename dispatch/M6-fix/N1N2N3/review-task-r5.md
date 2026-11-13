# M6-fix / N1N2N3 自评审（第 5 轮，最终确认）

你是独立评审者。只读、**不要跑测试套件**。仓库根：`F:\codist`。

r4 给了 P1（pytest `-V` 空证据）与 P2（`-khttp` 被误拒、`--` 被当成 info 前缀、
`--trace-config` 被误分类、长选项前缀没判歧义）。本轮按 r4 建议改成**按运行器维护的
短选项规格**，不再按字符扫：

- `SHORT_VALUE_OPTS = {"unittest": {k,s,p,t}, "pytest": {k,m,c,o,p,r,W,n}}`：
  短选项簇按取值规则拆，`-khttp` = `-k` + 值，`-vh` = `-v` + `-h`；
- `SHORT_INFO_OPTS = {"unittest": {h}, "pytest": {h,V}}`：`-V` 现在拒；
- `TEST_INFO_ONLY_LONG` 去掉 `--trace-config`（它继续跑测试），保留
  `--help/--version/--collect-only/--co/--fixtures/--funcargs/--fixtures-per-test/
  --setup-plan/--setup-only/--markers/--cache-show`；
- `--` 之后全是位置参数，直接放行；
- 测试：普通入口 + 引用入口各补 `-V`、`--fixtures-per-test`、`--markers`、
  `--cache-show` 反例，以及 `-khttp`、`--`、`--trace-config`、`--durations -1` 正例。

## 当前证据

- 定向：`tests.test_code_registry tests.test_drawing_selfproof
  tests.test_entrypoint_reference tests.test_drawing_codes_have_fix` = 104 tests OK。
- 全量：`.m6fix-full-r4.log`（2558+ tests；9 条失败与 `.baseline-m6fix.log` 逐条相同，
  全部是仓库状态漂移：PROGRESS 过期 ×5、DRW-0019 未进 REVIEW-DEBT、两条硬编码期望）。
- `py -m codist.drawing check drawings/DRW-0016.md --stage list` → pass，exit 0。
- `py -m codist.drawing check drawings/DRW-0019.md --stage list` → pass，exit 0。

## 请回答

1. r4 的 P1/P2 是否真的修掉；按规格拆短选项后还有没有“退出 0 但不跑用例”的
   unittest/pytest 模式，或正常命令被误拒。
2. 五轮后还有没有 P0/P1/P2。若没有，明确写「可收口」并列出核对点（严格放宽、union
   来源、covers 绕过面、两向测试、旧同签名路径、静态边界文档）。
3. 若仍认为有，请区分：**可静态修复的判据缺陷**（给文件:行号与可执行修法）vs
   **静态无法证明、只能留给收口执行/人工的边界**（说明文档已写明即可，不要再要求枚举）。

只输出评审结论，不要写代码，不要跑套件。
