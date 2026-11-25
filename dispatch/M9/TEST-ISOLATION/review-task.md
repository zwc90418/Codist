# 独立只读评审：R0 测试隔离（D-CH19 / `M9-TEST-ISOLATION`）

## 评审边界（只读、不跑测试套件）

- **只读检查**：你可以阅读仓库文件和执行只读命令（如 `git diff -- tests/`），**严禁修改任何文件**，**严禁运行测试套件或门禁命令**（不要跑 `unittest` / `gates.py`，避免挂死或抢锁）。
- **结论口径**：
  - `P0`：不可复现 / 越界改 `src/**` / 仍能把假唤醒推给真实 DSH 会话 / 会在真仓根创建 `run/supervisor/` / 破坏既有测试语义。
  - `P1`：假绿或假红（例如新用例依赖 `Fixture.setUp()` 的 `DSH_SESSION_ID=""` 掩盖缺失净化、在宿主机未设 `DSH_*` 时永远绿灯、Windows 大小写键遗漏、`scrub_dsh_env` 未就地修改或破坏其他键）。
  - `P2`：与派工书 `dispatch/M9/TEST-ISOLATION/prompt.md` 验收判据 1–5 或硬规矩（如明确注释「这是测试隔离，不是产品行为」、可移植性、代码整洁度）漂移。
  - `P3`：文字、命名、风格小建议。
- 末尾必须给出**显式逐项计数**：`P0: <N>, P1: <N>, P2: <N>, P3: <N>` 以及结论 `PASS` 或 `FAIL`。

## 任务合同摘要

参考 `dispatch/M9/TEST-ISOLATION/prompt.md` 与 `src/codist/supervisor_wake.py`（`dsh_transport()`）：

写集**仅允许**以下 4 个 `tests/` 文件（不碰 `src/**`，不改既有断言语义，不写 Git）：

1. `tests/__init__.py`：包导入时（早于任何用例）清空 `DSH_WEB_URL` / `DSH_HOME` / `DSH_SESSION_ID`，并注释说明「这是测试隔离，不是产品行为」。
2. `tests/support.py`：导出可复用的 `scrub_dsh_env(env)`（就地过滤三个键并返回），可选补 `assert_no_live_dsh()` 断言助手。
3. `tests/test_supervisor_loop.py`：`_subprocess_env()` 改为先 `os.environ.copy()` 再 `scrub_dsh_env(env)`（不单纯依赖 `tests/__init__.py`）。
4. `tests/test_supervisor_wake.py`：新增用例验证净化后的进程环境中 `supervisor_wake.dsh_transport()` 必须返回 `None`，且三个 `DSH_*` 键均为空；既有的 `patch.dict(os.environ, {...DSH_*...})` 用例不受影响。

## 请重点核查

1. 用 `git diff -- tests/` 逐行核对 4 个文件的改动是否严格落在白名单内、无副作用、无硬编码机器路径或真实凭据。
2. 核对 `tests/__init__.py` 在包导入最早期就清空三个键，且没有引入循环导入或重型依赖；`grep -n "DSH_" tests/__init__.py tests/support.py` 均有命中。
3. 核对 `tests/support.py` 中 `scrub_dsh_env(env)` 与 `assert_no_live_dsh(env=None)` 的边界行为：
   - 是否就地过滤并返回原 `env`；
   - 在 Windows (`os.name == "nt"`) 下传入普通 `dict`（可能含小写/混合大小写键）与 `os.environ` 是否均行为正确；
   - 是否会误删非 `DSH_*` 键或误报空字符串 `""` 为泄漏。
4. 核对 `tests/test_supervisor_loop.py` 中 `_subprocess_env()` 以及所有子进程启动处（含 `git_env`）是否存在 `DSH_*` 泄漏风险；核对新增的 `test_subprocess_env_scrubs_dsh_vars` 是否有效防回归。
5. 核对 `tests/test_supervisor_wake.py` 中新增的 `DshIsolation`：
   - 是否独立于 `Fixture.setUp()`（不被 `Fixture.setUp()` 里的 `patch.dict(os.environ, {"DSH_SESSION_ID": ""})` 掩盖）；
   - 是否覆盖「净化后进程环境 `dsh_transport() is None` + 三键为空」、「新子进程注入三键后 `import tests` 自动清空」、「`scrub_dsh_env` / `assert_no_live_dsh` 行为」；
   - 既有的 `PushDelivery.test_dsh_push_success_fallback_and_non_dsh_skip` 是否原封不动且语义未变。
6. 核对 `dispatch/M9/TEST-ISOLATION/run/gates.log` 中的实测证据是否支持判据 1–4（38 tests OK、`run/supervisor exists: False`、13 条 M8 门禁全部 `exit=0`）。
