阶段：r4 收口复审。**作者侧图纸与回执通过**（P0=0、P1=0、P2=0、P3=0）；**整轮注册仍为 `blocked`**（外部账本 P0=1，P1/P2/P3=0）。

- **W-25（P1 关闭）**：`drawings/DRW-0001.md:685` 指定由 `supervisor` 经 `Ledger.append` 请求已登记且仅限 `validator` 的 `system.recovered`。测试必须经过 `allowed_roles`，再由 `spec("E_CAPABILITY")` 构造拒绝；前置分支即使返回同码也判失败。图纸要求断言 `CapabilityError` 的 `code` 和对应 `fix`、目标事件未写入且留存拒绝证据。该合同与 T02/D-02（`drawings/DRW-0001.md:968`）、T05/D-01（`drawings/DRW-0001.md:1501`）一致；这是图纸结论，不是产品测试已通过。
- **总述（P2 关闭）**：`drawings/DRW-0001.md:28` 与逐条计数一致：4 条直接 CLI 拒绝命令（W-01、W-04、W-05、W-06），21 条独立负例测试。一般校验、只读、CAS 负例要求零文件与零事件副作用；REQ-03 的 W-17、W-19、W-25 要求目标事件未写入，但允许保留拒绝证据。
- **哈希与纯检查**：按机器块口径独立复算的 `drawing_hash` 为 `216f3c7dc1e7fb154a5779767092b7636f91f488cc8f6fcdc91cef3ec1faa242`，与 `placeholder.json`、`dry-run.md`、`worker-report.md`、`receipt.md` 的现稿值全部一致。只读纯检查为 **0 条阻断、3 条 `W_E2E_COVERS_DECLARED`**，分别对应 EP-04、EP-05、EP-06。

命令：本轮最后执行 `Python312\python.exe -B -` 复跑纯检查，退出码 `0`。正式 `drawing check --stage list` 据回执退出 `2`，原因为 `E_SEGMENT_TAMPERED`；纯检查不替代正式门禁。  
下一步：由督导从可信来源恢复配套账本段与 `HEAD.json` 后，重跑正式门禁。在此之前，图纸保持未签 `confirmation`、未注册，`worker-report.md` 保持 `STATUS: blocked`，不放行开工。