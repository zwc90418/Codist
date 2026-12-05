角色：独立只读评审者。对象仍是 `dispatch/M10/ARCH-0001.rev74.md` **ARCH-0001 rev74 候选**，受审正文 SHA-256 `32e641e4b4839c1ed48f53e3964cb3920828e062ae033f0fcb64cff54f9f43a1`，机器块 artifact hash `4de7a8e0ae8f5479e04f4a2c71f1bc5402825ff2039ee96157ef3370fef365f5`。不得修改文件、不得运行测试套件。

背景：r1 已判 `pass-with-notes，P0=0/P1=0/P2=0/P3=1`，唯一 P3 是机器块 title 沿用旧文案，不阻断注册。正式 review@2 注册门还要求新增强制题面：ARCH 三栏证据、双线 coverage、五条护城河以及机器候选集逐条判级。本次只补这些结构化证据，不重新扩大审查范围，不改候选字节。

必读：
- `dispatch/M10/ARCH74/astra-r1.md`
- `dispatch/M10/ARCH74/machine-candidates.json`（47 条机器候选）
- `dispatch/M10/ARCH-0001.rev74.md`
- `arch/ARCH-0001.rev73.md`
- `prd/PRD-0001.md` 的 REQ-94/203–211 与 AC-236/237
- `src/codist/arch_rubric.py` 的 `GUARDS` 与 `ARCH_LINE_FOCUS`

请完成：

1. `coverage.lines.macro` 与 `coverage.lines.micro`：每条给 `conclusion`、`focus`、`evidence`。macro focus 必须含 technology/build_buy/structure；micro focus 必须含 components/layers/lifecycle/dependencies。两条结论都应与 r1 一致为 `pass-with-notes`。
2. `rubric.lenses.arch.guards` 五条：
   - entry_smoke：`real_entry_e2e`、`offline_external_isolation`
   - startup_config：`centralized`、`startup_validated`
   - narrow_design：`narrow_flat`、`responsibility_sliced`、`io_separated`、`speculative_framework`
   - simple_stack：`overlapping_libraries`、`unneeded_reimplementation`、`unneeded_distributed_components`
   - shared_writes：`concurrent_shared_writes`、`protected`
   每条给布尔值与至少一条 `{module 或 design_point, observation}` 证据。只针对 rev74 增量与直接相关现有边界作答，不把全仓历史债务说成已清零。
3. `rubric.lenses.biz` 与 `rubric.lenses.break`：各给 `conclusion: support` 和非空字符串证据数组，说明本版是否支持 M10C 地基、是否破坏既有层/边/ADR/技术/棘轮。
4. `rubric.omissions`：对 `machine-candidates.json` 的 47 条**逐条**给 `{kind, subject, severity, evidence}`。证据须说明该候选是 rev73 既存、本版未新增/未扩大，并给出文件或字段依据；不要把既存候选伪装成本版新缺口。允许同一条既存证据被多条引用，但每条都要有可核观察。
5. `rubric.fundamental: false`。

输出格式：

先给：
- `VERDICT: pass-with-notes`
- `COUNTS: P0=0 P1=0 P2=0 P3=1`
- `FINDINGS:` 保留 r1 的 title P3；如发现新增 P0/P1 则改为 fail 并明确写出。
- `COVERAGE: ...`

然后给一个完整 JSON 代码块，顶层只含：
`{"coverage_lines":{"macro":{...},"micro":{...}},"rubric":{"schema":"codist/review-rubric@1","fundamental":false,"lenses":{"arch":{"guards":{...}},"biz":{...},"break":{...}},"omissions":[...]}}`

JSON 必须可解析、47 条 omissions 不得缺条。只读，不执行测试，不修改文件。
