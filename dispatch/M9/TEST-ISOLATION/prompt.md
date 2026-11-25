<!-- preflight: task=M9-TEST-ISOLATION drawing=- stage=build write=tests/__init__.py,tests/support.py,tests/test_supervisor_loop.py,tests/test_supervisor_wake.py -->

# R0：测试不许把假唤醒推到操作员的真实会话（D-CH19）

## 事故（已复现四次）

当班 agent 的会话环境里有 `DSH_WEB_URL` / `DSH_HOME` / `DSH_SESSION_ID`。测试进程整体继承这套环境，于是：

1. `tests/test_supervisor_loop.py:86` 起**真的** `python -m codist.supervisor run`（临时项目根）；
2. 同文件 `_subprocess_env()`（:100 起）是 `os.environ.copy()`，只改 `CODIST_HOME`/`PYTHONPATH`/`PYTHONUTF8`；
3. 被测 supervisor 用 `supervisor_wake.dsh_transport()` 建 Push 栈 → 环境里是**操作员本人的会话**；
4. 于是单元测试把 `Codist paused. Read run/supervisor/wake_packet.json; trigger: stage=close` 真推给了操作员，
   而那个包在**临时根**里，操作员在真仓永远找不到——四次都发生在套件/施工轮期间。

这比 D-CH1（`CODIST_HOME` 泄漏到真 `~/.codist`）严重：前者改坏全局配置，这个能让测试直接对操作员的会话发号施令。

## 写集（只这 4 个文件，全在 `tests/`）

| 文件 | 改什么 |
|---|---|
| `tests/__init__.py` | 在**包导入时**（早于任何用例）把 `DSH_WEB_URL`/`DSH_HOME`/`DSH_SESSION_ID` 置空。用 `os.environ.pop` 或显式赋 `""` 都行，但要留注释说明「这是测试隔离，不是产品行为」 |
| `tests/support.py` | 导出一个可复用的 `scrub_dsh_env(env)`（就地过滤三个键并返回），供子进程 env 使用；再补一条 `assert_no_live_dsh()` 之类的断言助手（可选） |
| `tests/test_supervisor_loop.py` | `_subprocess_env()` 改成先 `os.environ.copy()` 再 `scrub_dsh_env(env)`（直接过滤三个键，别只依赖 `tests/__init__.py`——子进程 env 是复制出去的） |
| `tests/test_supervisor_wake.py` | 新增一个用例：在净化后的进程环境里 `supervisor_wake.dsh_transport()` **必须返回 `None`**；并断言三个 `DSH_*` 键当前为空 |

## 不许做

- 不改 `src/**`（产品侧的 root+sha256 归 R1/R2，不在本单）。
- 不改任何既有断言的语义；`test_supervisor_wake.py` 里既有的 `patch.dict(os.environ, {...DSH_*...})` 用例**必须继续能跑**
  （它们靠自己显式设值，净化不冲突）。
- 不跑全量套件（督导跑）；不写 Git。

## 验收判据

1. `py -X utf8 -m unittest tests.test_supervisor_loop tests.test_supervisor_wake` 全绿。
2. `grep -n "DSH_" tests/__init__.py tests/support.py` 非空（两条都要有）。
3. **真仓根目录下不得出现 `run/supervisor/`**：跑完上面两条后 `Test-Path run\supervisor` 必须为 `False`
   （真仓的 `run/` 里只有历史临时文件；出现 `supervisor/` 就说明还在漏）。
4. `py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite` 全 `exit=0`（13 条）。
5. 改动仅这 4 个文件（`git status --porcelain` 自己核）。

## 证据与自评审

```powershell
$env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
New-Item -ItemType Directory -Force -Path dispatch/M9/TEST-ISOLATION/run | Out-Null
py -X utf8 -m unittest tests.test_supervisor_loop tests.test_supervisor_wake 2>&1 | Tee-Object -Append dispatch/M9/TEST-ISOLATION/run/gates.log
"run/supervisor exists: $(Test-Path run\supervisor)" | Tee-Object -Append dispatch/M9/TEST-ISOLATION/run/gates.log
py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite 2>&1 | Tee-Object -Append dispatch/M9/TEST-ISOLATION/run/gates.log
```

自评审：自己写 `dispatch/M9/TEST-ISOLATION/review-task.md`，然后
`py -X utf8 scripts/review.py --prompt-file dispatch/M9/TEST-ISOLATION/review-task.md --out dispatch/M9/TEST-ISOLATION/review-r1.md --model gpt-6.2-astra --timeout 1200`
（不写裸 `codex`；评审者只读、不跑套件；P0/P1 修完再复审，最多 2 轮。）

## 交付

`dispatch/M9/TEST-ISOLATION/report.md`：四处改动 + 判据 1–5 的证据（尤其第 3 条）、自评审结论、遗留项。
**报告只能在评审落盘后写。**
