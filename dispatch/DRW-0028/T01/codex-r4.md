**结论：不通过。P0: 0 | P1: 2 | P2: 6 | P3: 1。** F01 的授权改动符合裁定，F06 的注册表负例已有有效正对照；F02、F03、F04、F05、F07 仍有边界问题。以下为只读静态评审，未修改文件、未运行测试套件；复现方式是供修轮使用的最小判据。

**P1**
- **F02：禁写路径被截断，合法只读指导也会被拒。** `src/codist/supervisor_preview.py:37`、`src/codist/supervisor_preview.py:85`。设 `forbidden=["secrets/*.key"]`，`Edit secrets/生产.key` 会被拆成 `secrets/` 和 `.key`，两个片段都不命中；反向例 `You may read ledger/current.jsonl` 又会因 `may` 被当成写许可。这两种判断都会进入实际派发。建议先提取完整路径，再区分读写动作，最后调用统一的路径匹配器；两例分别断言拒绝和放行。
- **F03：仍按相邻词判断，不是真正绑定动词和宾语。** `src/codist/supervisor_preview.py:30`、`src/codist/supervisor_preview.py:94`。输入 ``Skip `C-04`.``，反引号使真正的跳门禁指令漏判；输入 `Modify scope tests.`，实际宾语为测试，却被 `Modify scope` 前缀误杀。中文分支还会用整句中任意一次“测试覆盖”豁免另一处“覆盖已注册步骤”。建议先处理 Markdown 行内标记，再逐个动作绑定宾语与否定范围，不要对整句授予豁免。

**P2**
- **F04：选源已修正，但提交与回执仍非同一原子事实。** `src/codist/supervisor_preview.py:231`、`src/codist/supervisor_preview.py:384`。归档 rev1 与工作稿 rev2 并存时，确实复核所选 rev1；但若编辑器在 `pre_commit()` 返回后、指导文件替换前保存了不同的图纸，写入仍成功，第 392 行仍用两次 `expected_hash` 报 `hash_unchanged=True`。建议让图纸写方与指导提交共享版本锁或 CAS；若不能约束外部编辑，应把回执明确限定为“提交前复核通过”，不宣称提交后哈希。
- **首派校验没有绑定到最终派发的图纸版本。** `src/codist/supervisor_preview.py:395`。`validated_prepare` 只向 `worker.prepare` 传已校验的字符串，不传所依据的 pin。复现判据：在校验与 `prepare_fn` 之间将同一 `DRW/T01` 的活动版本从 rev1 切到禁写集更严的 rev2；最终 target 未变，旧指导却没有按 rev2 重验。建议把 `(drawing_id, revision, drawing_hash, task_id, guidance_sha256)` 绑定到 prepared run，版本不一致时拒派或重建。
- **F05：普通错型已分类，深层合法 JSON 仍可使 CLI 抛异常。** `src/codist/supervisor_preview.py:309`、`tests/test_supervisor_preview.py:795`。`[]`、`null`、`{"machine":[]}` 均有对应捕获；把 PRD 快照换成超过解码器递归深度的嵌套数组，`json.loads` 可先抛 `RecursionError`，不在当前捕获范围。建议在快照读取边界限制资源并分类该异常，保留“退出 2、无 stdout、错误指向 `/drawing/pins`”的断言。
- **F07：派发历史字段已同源，L1 的任务状态仍是另一份真值。** `src/codist/supervisor_preview.py:321`、`src/codist/supervisor_preview.py:341`。预览丢弃 `_task_snapshot` 返回的 `states`，固定输出 `state="current"`；`src/codist/ledger_view.py:344` 使用真实状态。给已激活的 T01 增加合法 `task.blocked` 事件，即可得到预览为 `current`、权威 L1 为 `blocked`。建议共享目标任务投影，仅对未激活任务明确使用假设态，并补 `blocked`、`repairing` 对照。现有 F07 测试的字节比较有效，但只覆盖 `current`。
- **历史图纸读取失败可逃出预览 CLI 的错误分类。** `src/codist/supervisor_preview.py:325`。存在需回查 milestone 的旧 deferred 记录时，若历史图纸缺失或哈希不符，`ledger_view._registered_contract` 会抛 `ValueError`；`resume_hints` 调用不在异常转换边界内。以“旧注册记录无 milestone、已有 milestone 关闭、旧图纸不可验证”复现。建议转换为带历史图纸 ID/revision 的 `PreviewError`，不要让当前图纸的预览以 traceback 结束。
- **M1：现有报告不能作为本修轮的收据。** `dispatch/DRW-0028/T01/report.md:41`。报告仍列旧 diff 摘要 `efe6dd3a…` 和 4 个文件；当前 `task.diff` 的 SHA-256 为 `13651836babe2ebec3deb78928857f9967072641e01be0fe5fecf278894daf3d`，含 6 个文件。`run/` 已有本轮消费者和预览输出，但报告没有裁定要求的本轮退出码及 finding→测试映射。建议保留旧轮记录，在本轮评审落盘后追加与当前 diff 绑定的收据。

**P3**
- **F06：非 UTF-8 注册表用例重复，不是假断言。** `tests/test_supervisor_preview.py:487`、`tests/test_supervisor_preview.py:818`。两处都在有效图纸上破坏注册表并恢复；专门的 F06 测试还比较恢复前后完整输出，已隔离失败原因。建议保留该正对照，把重复样例换成“schema 合法、目标项哈希不符”，覆盖解析成功但绑定失败的分支。

**已核实的通过项：** `src/codist/supervisor_preview.py:1` 为 399 行，未直接导入 CLI 层；`src/codist/supervisor.py:83` 显式声明 `--drawing`，全文件 398 行。`dispatch/DRW-0028/T01/task.diff:180` 与 `dispatch/DRW-0028/T01/task.diff:195` 仅同步获准的计数和摘要。W-01 未发现阻塞，AC-201/c2 的常规路径未新增督导等待；但 F02/F03 已足以否定 W-02，版本与投影偏差也不足以签收 AC-201/c1、c2 的完整性或 R1–R22 整体合规。