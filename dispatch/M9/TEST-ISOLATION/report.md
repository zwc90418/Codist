STATUS: done

# R0：测试隔离（D-CH19 / `M9-TEST-ISOLATION`）交付报告

## 一、四处改动（严格限于 `tests/` 白名单 4 文件）

| 文件 | 行号 | 改动摘要 |
|---|---|---|
| `tests/__init__.py` | `L8`, `L15-L21` | 包导入期早于任何测试用例清空 `DSH_WEB_URL` / `DSH_HOME` / `DSH_SESSION_ID`（`os.environ.pop(..., None)`），并显式注明「这是测试隔离，不是产品行为（D-CH19）」。 |
| `tests/support.py` | `L7-L11`, `L20-L50` | 导出 `DSH_ENV_KEYS`、`scrub_dsh_env(env)`（就地过滤三个键并返回原 `env`，Windows 下兼容大小写键名）以及 `assert_no_live_dsh(env=None)` 断言助手。 |
| `tests/test_supervisor_loop.py` | `L14`, `L20-L26`, `L232-L242` | `_subprocess_env()` 改为 `scrub_dsh_env(os.environ.copy())` 显式净化子进程环境；新增 `SingleInstance.test_subprocess_env_scrubs_dsh_vars` 验证即便 `os.environ` 含三个 `DSH_*` 键也会被子进程环境过滤。 |
| `tests/test_supervisor_wake.py` | `L20`, `L567-L607` | 新增独立于 `Fixture` 的 `DshIsolation` 用例组：验证净化后进程环境中三个 `DSH_*` 键为空且 `supervisor_wake.dsh_transport()` 返回 `None`；验证新子进程注入三键后 `import tests` 自动清空；验证 `scrub_dsh_env` / `assert_no_live_dsh` 边界。既有 `PushDelivery` 用例（`L544-L561`）语义未改。 |

- **未改动禁区**：未改动 `src/**`（产品侧 root+sha256 归 R1/R2）；未运行全量测试套件；未执行任何 Git 写操作。

## 二、验收判据 1–5 证据

原始日志落盘于：`dispatch/M9/TEST-ISOLATION/run/gates.log`。

1. **判据 1（定向单测全绿）**：
   - 命令：`py -X utf8 -m unittest tests.test_supervisor_loop tests.test_supervisor_wake`
   - 结果：`Ran 38 tests in 28.314s` / `OK` / `unittest exit=0`（见 `dispatch/M9/TEST-ISOLATION/run/gates.log:9-12`）。
2. **判据 2（`DSH_` 检索命中两文件）**：
   - `tests/__init__.py`: `L17`, `L19`, `L20`, `L21`
   - `tests/support.py`: `L21`, `L25`, `L26`, `L31`, `L34`, `L41`, `L44`, `L47`
3. **判据 3（真仓根目录不得出现 `run/supervisor/`）**：
   - 定向单测跑完后实测：`Test-Path run\supervisor` → **`False`**（见 `dispatch/M9/TEST-ISOLATION/run/gates.log:13`：`run/supervisor exists: False`）。
4. **判据 4（13 条 M8 门禁全绿）**：
   - 命令：`py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite`
   - 结果：`02-prd` 至 `12-review-debt` 全部 `exit=0`，`ALL GREEN` / `gates exit=0`（见 `dispatch/M9/TEST-ISOLATION/run/gates.log:14-29`）。
5. **判据 5（写集核对）**：
   - `git status --porcelain -uno` 中本任务触达的已跟踪文件仅以下 4 个 `tests/` 文件（`src/**` 零改动）：
     - `M tests/__init__.py`
     - `M tests/support.py`
     - `M tests/test_supervisor_loop.py`
     - `M tests/test_supervisor_wake.py`
   - 注：工作树中另存在两处派工前即已存在的督导侧未提交修改（`dispatch/M9/HOST-GOAL/prompt.md`、`dispatch/M9/SUPERVISOR-STATE.md`），本轮未触碰亦未重置。

## 三、独立自评审结论

- 评审题目：`dispatch/M9/TEST-ISOLATION/review-task.md`
- 评审报告：`dispatch/M9/TEST-ISOLATION/review-r1.md`（调用 `py -X utf8 scripts/review.py --model gpt-6.2-astra --timeout 1200`，共 1 轮）
- 结论：**PASS**
- 逐项计数（与 `review-r1.md:12` 逐字一致）：`P0: 0, P1: 0, P2: 0, P3: 1`

## 四、遗留项

- **P3 卫生观察（非阻断）**：`tests/test_supervisor_loop.py:801` 的 `git_env` 仍以 `dict(os.environ, ...)` 构造 Git 子进程环境。由于 `tests/__init__.py` 已在导入期清空 `DSH_*` 且 `git` 不调用 `dsh_transport()`，无假唤醒风险；后续清理时可顺手改为 `scrub_dsh_env(os.environ.copy())`。
- **产品侧隔离（超出本单范围）**：产品侧 wake/session 的 `root + sha256` 绑定按合同留给 R1/R2，本单不触碰 `src/**`。
