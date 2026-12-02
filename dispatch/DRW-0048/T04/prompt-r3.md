# DRW-0048/T04 · run3：按 astra-r1 修 7 个 P1 + 2 个 P2，并修既有回归

图纸已升 **rev5**（`drawing.validated` 已登记，`task.activated`/`drawing.activated` = rev5）。rev5 把 T04 的写集扩到 **五个**文件，并新增两条 wiring：
- `D-04 src/codist/channel_adapter.py`：`execute` 把每轮仓外 TEMP/TMP/TMPDIR 作为**独立 env** 交给 spawn（含探针路径），**不读写父进程 `os.environ`**。
- `D-05 src/codist/process_tree.py`：`_run_tree` 增可选 `env`，两平台 spawn（含 Linux owner 包一层）都按它启动；**不传即行为不变**。
- 新 `authority_of`：`channel_adapter#execute`、`process_tree#_run_tree`；wiring `W-11`（EP-04 → channel_adapter#execute）、`W-12`（channel_adapter#execute → process_tree#_run_tree）。

评审原文：`dispatch/DRW-0048/T04/astra-r1.md`（P0=0 / **P1=7** / P2=2 / 结论 fail）。逐条对应处置如下，一条都不许漏。

## A. 既有回归（我实测，最优先）

`tests.test_worker_entry` 现在 **27 个用例里 22 失败 / 8 error**：离线夹具用 `channel="fake"`，而预检的 `review-model` 只按 PATH 找同名可执行文件 → 直接 `E_FIELD_OUT_OF_RANGE`。**这是真回归**，必须修到全绿（`tests.test_worker_entry` 是写集外文件，只许改 `doctor.py` 的判据，不许改那个测试）。

## B. 七条 P1

1. **`doctor.py:97` git 检查会起子进程**（评审：仅 `MERGE_HEAD` 时也已 `git rev-parse`；C-02 只测 TEMP 失败路径，掩盖了这一点）。
   → 改成**不 spawn** 的工作树判定：读 `<root>/.git`（目录或 `gitdir:` 文件 → 解析 `commondir`/`gitdir`），据此定位 `MERGE_HEAD`/`rebase-merge`/`rebase-apply`/`CHERRY_PICK_HEAD`；根不在 Git 工作树内时：若生效的 worker 组里有 `codex` → 失败并给 fix；否则该项报「不适用」且 ok。补一条**仅 git 失败**的用例，断言通道零 spawn、账本零事件。
2. **`worker.py:155` `_dispatch_temp` 改写父进程 env 且覆盖整段 `_execute`**。
   → 删掉 `os.environ` 手法。改为 spawn 边界传 env：`ExecRequest` 增可选 `env`（`channel_adapter`），`ChannelAdapter.execute` 把它交给 runner，`_default_runner`/`_run_tree` 透传到 `subprocess.Popen(env=…)`。worker 构造 `{"TEMP","TMP","TMPDIR"}` 指向本轮仓外目录后传下去；**父进程 `os.environ` 全程不写**。
3. **`worker.py:295` 探针早于注入**。
   → 探针路径同样走独立 env：`ChannelAdapter._live` 里构造的 `ExecRequest` 带上「若继承的临时根在仓内则改指仓外」的 env（可复用第 2 条的实现）。验收要点：探针与正式执行**同源**，不再出现「探针拿到仓内 TMP」。
4. **`doctor.py:74` 不完整审批也能放宽**（评审：`approval.lines` 非负即采信，`arch_ratchet._valid_approval` 不承认）。
   → 复用 `arch_ratchet` 的审批形状（`by`/`at`/`capability_ref` 非空 + `lines` 为正整数且 > `LINE_LIMIT`）：完整审批才计入 allowance；**残缺审批 → 该项失败** `E_FIELD_OUT_OF_RANGE` 并给出 fix。补两条用例：完整审批放行、残缺审批拒绝。
5. **`doctor.py:120` `review-model` 查通道名而非可执行文件**（`custom-cli` 的真程序在 `argv[0]`；`fake` 不是 PATH 程序）。
   → 复用 `channel_adapter` 现成的可用性判定（`ChannelAdapter(fake_available=…)._availability(group)` 或等价的 `channel_probe`/`_direct_executable` 路径，**禁止**起真实模型探针）：`fake` → ok；`custom-cli` → 解析 `argv[0]`；`codex`/`agy`/`dsh` → 走各自既有判定。这一条同时修 A。
6. **`doctor.py:129` 无活动 pin 时直接报绿**（评审：有已注册图纸、正文漂移、无激活时会漏报）。
   → 区分两种情形：**没有任何已注册图纸** → 该项「不适用」ok；**有已注册图纸但没有有效 `drawing.activated` 或正文与注册不一致** → 失败，fix 给「补 `drawing.activated` 到注册版本，或把注册正文搬回正本」。补用例。
7. **`doctor.py:81` `tempfile.gettempdir()` 会先在仓内试写**（评审：拒绝发生在试写之后）。
   → 先解析候选目录（`TEMP`/`TMP`/`TMPDIR`/平台默认），**先在内存里排除仓内路径**，只对剩下的仓外候选做写探针；不得让 `gettempdir()` 的副作用发生在拒绝之前。补用例（仓内 TEMP 时零试写）。

## C. 两条 P2

8. **`worker.py:234` 清单可被符号链接/junction 重定向**：读清单前校验 `dispatch/M9/redispatch-list.json` 在根内、非链接（复用 `_link`），并补一条链接拒绝用例（Linux 上无法建链接时跳过并注明）。
9. **`tests/test_worker_entry.py` 既有夹具**：由 A 的修法解决；修完**必须**跑 `tests.test_worker_entry` 并给出结果（27+ 用例全绿）。

## 硬规矩

1. **只写五个路径**：`src/codist/doctor.py`、`src/codist/worker.py`、`src/codist/channel_adapter.py`、`src/codist/process_tree.py`、`tests/test_m10_preflight.py`（外加自己的 `draft.md`/`blocked.md`/`run/`）。`tests/test_worker_entry.py` **只读**。不 Git、不碰图纸/账本/PRD/ARCH/评审/配置。
2. 既有断言只许加强不许削弱；`ProtectedScan` 两条、C-01/C-02/C-05 判据保持。
3. 本轮是**收尾轮**：全跑完后写 `dispatch/DRW-0048/T04/draft.md`（`STATUS: draft`），**不写 `report.md`**；之后由督导另派 astra 复审。
4. 不建宿主 Goal；写完 draft 立即 idle；不跑全量 discover。
5. `process_tree` 是 spawn 安全边界：只加可选 `env`，缺省必须与原行为逐字节等价；不许改 Windows job object / Linux owner 逻辑。

## 证据命令（全跑）

```bat
<py> -X utf8 -m unittest tests.test_m10_preflight -v
<py> -X utf8 -m unittest tests.test_worker_entry -v
<py> -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_preflight_blocks_channel -v
<py> -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_dispatch_injects_external_temp_and_effective_line_limit -v
<py> -X utf8 -m codist.doctor --preflight worker --json
<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
git status --porcelain -- src/codist/doctor.py src/codist/worker.py src/codist/channel_adapter.py src/codist/process_tree.py tests/test_m10_preflight.py
```

（`<py>` 用 run1/run2 那个直接解释器并注明。）

## draft.md 必含

```
STATUS: draft
## 评审逐条处置（P1-1..P1-7、P2-8..P2-9 各一行：改了什么、哪个用例证明）
## 既有回归（tests.test_worker_entry 结果）
## 子进程 env 的实现路径（worker → ExecRequest.env → adapter → _run_tree → Popen）
## 证据（表格）
## 写集（git status 原始输出）
## 实仓预检现状（仍红的两项与原因）
## 还没做
```
