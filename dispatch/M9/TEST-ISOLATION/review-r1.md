**结论：PASS**

- `git diff -- tests/` 仅涉及白名单四文件；未发现 `src/**` 改动、机器路径或真实凭据。
- `tests/__init__.py:15-21` 在测试包初始化阶段清除三个 `DSH_*`，并明确注明“这是测试隔离，不是产品行为”。
- `tests/support.py:20-46` 的 `scrub_dsh_env()` 原地修改并返回原对象；Windows 下处理大小写键，保留非 `DSH_*` 键，并正确忽略空字符串泄漏。
- `tests/test_supervisor_loop.py:21` 使用显式净化后的环境；`test_subprocess_env_scrubs_dsh_vars` 位于 `:232-242`，不依赖 `Fixture.setUp()`。
- `tests/test_supervisor_wake.py:567-607` 的 `DshIsolation` 独立于 `Fixture`，覆盖进程净化、子进程 `import tests` 自动清除、辅助函数边界；既有 `PushDelivery` 用例 `:544-561` 未改语义。
- `dispatch/M9/TEST-ISOLATION/run/gates.log:9-29` 记录 `38 tests`、`OK`、`run/supervisor exists: False`，以及 13 条 M8 门禁均 `exit=0`。
- 非阻断观察：`tests/test_supervisor_loop.py:801` 的 `git_env` 仍会把父环境传给 Git 子进程；Git 不调用 `dsh_transport()`，不构成本合同定义的假唤醒或假绿红，记作 P3 卫生建议。
- 当前工作树还有其他任务的既有修改；但本任务范围内的 `tests/` diff 文件数为 4，且无 `src/` diff。未运行测试套件或门禁，仅核对已有日志证据。

`P0: 0, P1: 0, P2: 0, P3: 1`