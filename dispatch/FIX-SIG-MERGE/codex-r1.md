**评审通过：无残余 P0/P1/P2。** 本次修复消除的是“同子命令、不同旗标”被合并的误报；它判定的是**同签名**，不是 CLI 语义等价。

- **签名判定。** `src/codist/drawing_relations.py:79` 对入口和步骤使用同一规则：剥掉 `[...]` 和启动前缀，按原顺序比较剩余全部 token，包括旗标、旗标值和位置参数。因此 `verify --schema` 不会撞上 `verify --full`；两边都是 `verify --schema` 且创建者不在当前任务的允许依赖闭包内，仍会报 `E_STEP_USES_LATER_ENTRYPOINT`。
- **漏报边界。** 相对旧判定，步骤少写非可选旗标、调换旗标顺序，或把入口的 `[--json]` 写成实际 `--json`，都不再匹配。若 CLI 接受这些写法并路由到同一入口，语义上会漏报；按本轮明确要求的有序签名合同，不是实现缺陷。步骤侧的 `[...]` 同样会被剥掉：步骤 `follow [--json]` 匹配入口 `follow`，不匹配入口 `follow --json`。
- **测试覆盖。** `tests/test_drawing_relations.py:142` 保留 T01 的裸 `follow`，只给 T02 的 EP-02 加 `--json`，确实验证不报；`:148` 将两边都改为 `follow --json`，确实验证仍报。`:130` 的入口 `follow [--json]` 对裸步骤仍命中。`run/01` 明列三项均为 `ok`。**P3：**负例覆盖的是“无旗标 vs 有旗标”，未直接锁定 RUN10B 的“两边各有不同旗标”；可补 `verify --schema` 对 `verify --full`。
- **影响范围与文档。** 签名在生产代码中只有入口建索引和步骤查索引两个调用点，均服务于这一条判定。`E_ENTRY_CREATED_TWICE` 仍按入口 ID 和创建者判断；`E_MODULE_UNREACHABLE`、`E_BASELINE_MUST_NOT`、dry-run 和依赖闭包均未改。`docs/DRAWING-CODES.md:192` 没有把“同签名”说成“同子命令”。**P3：**文案可更精确地写成“剥掉可选段后，按顺序比较全部 token”，以涵盖位置参数和值。
- **验收证据。** `run/01`、`02`、`04` 分别为 37、24、12 项通过。`run/03` 唯一失败是 EP-04 的 `E_PORT_PATH docs/TODO.md:1070`，`run/05` 独立复现，与签名无关。修 TODO 后，`run/06-portability-after-todo.out:1` 显示 0 处待清理，`run/07-contract-e2e-after-todo.out:34` 显示 14 项、最终 `OK`。portability 与 contract E2E 均已转绿；`report.md`、`receipt.md` 记录的是首轮结果。

本次独立评审没有跑测试套件，没有运行 RUN10B，没有改文件或写账本；因此不把 RUN10B 的 11 条逐条消失表述为已实测。

建议督导提交。