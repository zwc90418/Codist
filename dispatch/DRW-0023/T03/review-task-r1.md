# DRW-0023 rev4 / T03 独立只读评审

请只读核对 `src/codist/worker_status.py` 与 `tests/test_worker_status.py`；不要改文件、运行测试或调用真实 worker 通道。权威：DRW-0023 rev4 的 T03、EP-04、W-04、§5；PRD-0001 的 REQ-162 / AC-188 完整两条 case。CLI 在 T07，不要求本轮改既有模块。

- c1：固定 11 字段、注入时钟、四阶段与每个输出块可见、独立查询；核对失败原子性与 Windows 在读句柄跨越替换时的行为。
- c2：用 mtime/size 发现快照更新、同尺寸快照不丢、已消费内容不重读、单次尾读有调用者提供的上限、未变更无流读；核对追加/读取竞争和 Windows/POSIX 的路径。
- W-04：c2 中非法 phase 明确拒绝为 E_FIELD_OUT_OF_RANGE，不发布半份文件，而不是仅凭退出 0。
- 按 AGENTS.md 的 M1 / R1–R22 核对适用项与实现/证据边界；指出任何 P0/P1/P2，不把尚未落地的 T07 CLI 当作 T03 通过证据。

请仅输出 JSON：{"conclusion":"pass|fail","findings":[]}；每个 finding 给出 severity（P0/P1/P2/P3）、文件与可复核理由。
