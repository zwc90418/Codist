verdict: fail  
counts: P0=0, P1=0, P2=4, P3=2

**结论：运行时 test-id 采集已撤掉，真实账本的双图号问题已修；但 `AC-221/c2` 仍有把无效依据或受损红步判成历史通过的路径。** 以下均为只读源码复核；未修改文件，未运行测试套件，不把静态核对当作测试通过收据。

**剩余发现**

| 级别 | 位置 | 反例、影响与修复方向 |
|---|---|---|
| P2 | `src/codist/closure_policy.py:248` | `extract_task_bases` 只检查 `basis` 是 `Mapping`，随即入表。仅含 `{"policy_id":"legacy@1"}` 的畸形依据也会被 `src/codist/closure_policy.py:360` 标为 `accepted=True, basis_pinned=True`；若任务只有正常绿步，历史栏还会显示通过。账本入口虽有深校验，但提取函数未满足本轮明确的“畸形依据不入表”。应在赋值前复用六键校验，并用纯绿任务验证它被列为未受理。 |
| P2 | `src/codist/closure_policy.py:200`、`src/codist/closure_policy.py:205` | 坐标解析只去首尾空白、数斜杠，不校验图号和任务号。比如 `object.id="DRW-0023/T01"`、`payload.task_id="T01 "` 会被认作同一任务；`DRW-0023/..` 也能入表。应只规范化合法的裸号与全号，不把畸形文本修剪成真实任务的受理证据。 |
| P2 | `src/codist/closure_policy.py:291` | 同命令绿步分支先于红步完整性检查。给红步结果设置 `actual_exit=0, assertions_compromised=True`，同任务再放一个同命令且正常退出的绿步，两栏仍会得到 `red_control_flipped=True`。现有负例 `tests/test_m10_gate_consistency.py:752` 用的是**不同命令**，没有覆盖这条提前返回路径。应在授予配对前拒绝已知受损的红步；不必引入 c3 或恢复采集器。 |
| P2 | `src/codist/closure_policy.py:274` | 历史依据分支仅在 `task_results` **已有** `subject` 时检查干净退出。直接调用策略入口，给出合法同版依据、`actual=0` 和空结果表，也能得到 `gap=False, historical_basis=…`。常规 L1 调用会先拦缺失结果，但策略入口自身仍放行。应要求能取到该红步的干净退出记录，而不是把缺记录视作干净。 |
| P3 | `src/codist/closure.py:226` | `_l1_inputs` 在每个任务内重复计算整张图的哈希。一图有 N 个任务就重复规范化、哈希同一机器块 N 次。移到每图的任务循环外即可，结果不变。 |
| P3 | `tests/test_m10_gate_consistency.py:510` | C-02 对旧摘要只断言长度为 64；即使摘要算法改变、已登记的旧摘要不再匹配，该断言仍会通过。应与固定历史夹具的已知摘要比对，或断言真实旧摘要核对入口接受该值。未发现摘要算法本身被改动。 |

**五项核查**
1. **撤采集：符合。** `_run_command` 保留原生命令、既有隔离、超时和退出码收据路径；未发现指定的包装器、记录环境变量、ID 回读或按模块名猜包含关系。见 `src/codist/closure.py:687`。
2. **A1 与双栏接线：在 T01 写集内符合。** `basis` 是加性可选字段；账本深校验、受理时的图纸与收据绑定、策略分发、JSON 与文本出口均在。见 `src/codist/ledger_shapes.py:152`、`src/codist/ledger_core.py:463`、`src/codist/submit.py:717`、`src/codist/closure.py:1263`、`src/codist/closure.py:1306`。图纸已明确顺延的督导自动写入不计为本轮缺陷。
3. **历史坐标：部分符合。** 已对照真实账本 seq 338、344、351；三种形状均可归一到 `DRW-0023/T01`，不再拼出双图号。冲突与真正未受理的断言在 `tests/test_m10_gate_consistency.py:524`；仍有前两项 P2。
4. **两栏裁定：部分符合。** 永久负例优先，`apply_replay_basis` 未提前拆除；合法历史依据命中时明确输出 `red_control_flipped=False`、`pair_id=None`，没有冒称配对。仍需堵住受损红步和缺失结果两条路径。见 `src/codist/closure.py:263`、`src/codist/closure_policy.py:289`、`src/codist/closure_policy.py:299`。
5. **C-01/C-02：主要业务断言保留。** 两个方法名、真实入口、T03 历史依据正例、无基宽套件、零用例退出码 5、跨版、未知策略、不可达 AC、旧三栏及 JSON/文本断言均在。缺的是上述反例及能证明旧摘要兼容的断言。

七个文件的物理行数按题给顺序复核为 `396 / 605 / 1106 / 719 / 922 / 1502 / 864`，满足 T01 的 R1 上限。阻止签收的是 **D-01/D-07 的受理依据与执行证据校验**，不是行数，也不是尚属 T02 的 c3。