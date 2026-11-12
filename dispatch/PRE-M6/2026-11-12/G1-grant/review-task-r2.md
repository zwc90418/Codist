# G1 只读评审（第 2 轮，复审 r1 的 P2）

仓库 `F:\codist`，HEAD `a432d47`，工作树有本轮改动（未提交）。
**不要运行任何测试套件**（会挂死）；只读代码、diff、记录与测试。

## r1 结论与已修项

r1：P0=0，P1=0，P2=3，P3=1。已按 r1 修：

1. **P2 图纸端丢失授权错误分类**：`drawing_arch_pin.check_impact_gate` 现在只把
   `E_IMPACT_HOLD` 映射到图纸路径；`E_IMPACT_GRANT_EXPIRED` / `E_IMPACT_GRANT_SHAPE`
   保留原始 code 与 path。新增图纸测试断言过期与坏形状的诊断码。
2. **P2 真实 CLI / 默认时钟接线覆盖不完整**：新增测试覆盖
   - `closure check` 与 `closure confirm` 缺省取钟且只取一次；
   - `confirm` 在证据收集前挡住过期授权；
   - `drawing check` 的 CLI list/full 两条分支都传 `--now`，缺省取钟一次、显式 `--now` 不取系统时钟；
   - `impact status` 缺省取钟并看到未过期授权；
   - 非法 `--now` 在 closure/drawing/impact 都退 3。
3. **P2 记录加宽没有直接回归保护**：新增 `WidenedRepoRecordTest`，对真实仓库断言
   `r2.affected == r1.affected ∪ PRD 候选集`、`revision=2`、`level=minor`、
   `decided_by/capability_ref/at` 与 evidence 可复核。
4. **P3 记录过程证据**：收据将补 `record --write` 的完整命令、`at` 与退出码（本轮先记下，
   不要求你验证命令是否真跑过；只评代码/记录/测试）。

## 请复审

1. 上述 3 条 P2 是否真的修好？有没有引入 fail-open 或第二套时间源？
2. 新增测试是否能在对应回退后变红？请点名测试。
3. 记录 r2 是否仍满足“只加宽、level=minor、evidence 由工具重算”？
4. 还有没有 P0/P1/P2；P3 只记录。

输出格式：先给 P0/P1/P2/P3 计数与一句话结论，再逐条列
`严重度 | 文件:行 | 问题 | 修法 | 回归保护`。不要修改文件，不要 `git commit`。
