# DRW-0048/T04 · run4：按 astra-r2 修 2 个 P0 + 3 个 P1 + 1 个 P2（run3 引入的回归为主）

复审 `dispatch/DRW-0048/T04/astra-r2.md` 判 **P0=2 / P1=3 / P2=1 / fail**。九问里 P1-2/P1-4/P1-5/P1-7/P2-8 已判「已修复」——**不要动它们**，只修下面六条。每一条都要有能红的用例，且**不许削弱**已验证的 15/15、27/27、11/11。

## [P0-1] `doctor.py:105` Git 工作树可假绿

现状：非 Git 目录里只要有一个 `.git/HEAD` 普通文件就被当成工作树（`tests/test_m10_preflight.py:76` 的绿灯夹具本身就只造了这个文件）。
要求（仍**零 spawn**）：
- 解析 git dir：`.git` 是目录 → 自身；`.git` 是文件且首行 `gitdir: <path>` → 按相对 `<root>` 解析；链接工作树再读 `<gitdir>/commondir` 得公共目录。
- 结构校验：`HEAD` 存在且内容为 `ref: refs/…`（且该 ref 文件在 gitdir 或实际 HEAD 内容里解析得到）**或** 40/64 位十六进制提交；`objects` 目录在 git dir（链接工作树则在 common dir）里存在。
- 残缺 → 失败并给可执行 fix（例：`git init` 或修复 `.git`）。
- 用例：**有效最小仓库**（HEAD=`ref: refs/heads/main`、`refs/heads/main` 存在、`objects/` 存在）→ 绿；**只有 HEAD 的残缺目录** → 红；**detached HEAD（十六进制）** → 绿。

## [P0-2] `doctor.py:145` 旧 pin 掩盖新注册版本

现状：同图 rev1 已激活、rev2 已注册未激活、正本仍 rev1 时，`active_registration()` 拿到 rev1 的注册记录，于是「正本 vs rev1 注册」匹配 → 报绿，完全没看 rev2。这正是 amend 已注册、正本未搬、激活未补的状态。
要求：先取**该图最新已注册 revision**（账本 `drawing.validated` 的最大 revision），再判：
- 正本 `revision` ≠ 最新注册 revision → 红（漂移），fix 给「把注册快照搬回正本」的具体命令；
- 最新注册 revision > 活动 pin revision → 红（pin 落后），fix 给「补 `drawing.activated` 到该版本」；
- 三者一致才绿。
用例：rev2 注册未激活 → 红且 detail 点名 rev2；正文与最新注册不一致 → 红；一致 → 绿。

## [P1-6] `doctor.py:139` 正常收口后误拒

现状：全部图纸已关闭时没有活动 pin，但 `next.py:95` 会返回历史 fallback；预检却要求重新激活一张已关闭的图。
要求：区分三种状态——(a) 没有任何注册图 → 不适用 ok；(b) **有未关闭候选但缺 pin** → 红；(c) **只有已关闭的历史注册**（全部 `drawing.closed`）→ 不适用 ok。用例各一条。

## [P1] `channel_adapter.py:234` 探针的显式 env 有条件才生效

现状：`isolate=False` 时传 `env=None`，于是子进程重新继承当时的父环境；即使父环境安全，也不是 D-04 要求的**每轮独立目录**。
要求：探针**始终**传已构造的 `env`（每轮独立仓外目录），不再按 `isolate` 条件省略；补一条「父 TEMP 本来就在仓外」时仍断言子进程拿到的是**本轮目录**的用例。普通旧调用（不传 `env`）仍可省略。

## [P1] `channel_adapter.py:243` 新增 `env` 绕过请求形状校验

现状：`env` 传非映射、或含非字符串值/含 NUL 时，`fake` 直接成功；真实通道可能写完 spool 才以启动故障返回。
要求：在**任何 I/O 之前**（含 `fake` 分支之前）校验 `env`：只接受 `None` 或 `Mapping[str, str]`，键非空、无 NUL、值无 NUL；非法一律按模块既有 bad-field 形状拒绝（该码必须是 `E_FIELD_OUT_OF_RANGE`；若模块常量不同，用既有常量并在 draft 说明）。补 `fake` + 非法 `env` 用例（必须 `rejected`，且通道零 spawn）。

## [P2] `channel_adapter.py:58` 完整父环境进入默认 `repr`

现状：`ExecRequest.env` 是 dataclass 默认字段，`repr()` 会打印全部环境变量（潜在地带凭据）。
要求：该字段 `repr=False`（`field(default=None, repr=False)`），并用哨兵值断言 `repr(request)` / 失败诊断文本**不含**该哨兵；**不要**为脱敏而删掉子进程需要继承的变量。

## 硬规矩

- 只写五个路径：`src/codist/doctor.py`、`src/codist/worker.py`、`src/codist/channel_adapter.py`、`src/codist/process_tree.py`、`tests/test_m10_preflight.py`（+自己 `draft.md`/`run/`）。`tests/test_worker_entry.py` 只读。不 Git。
- 本轮收尾：跑完写 `draft.md`（`STATUS: draft`），**不写 `report.md`**；之后督导另派 astra 复审。
- `process_tree` 本轮原则上不该再改；确需改则只许动 `env` 透传且缺省逐字节等价。

## 证据命令（全跑，输出落 `run/r4-*.out`）

```bat
<py> -X utf8 -m unittest tests.test_m10_preflight -v
<py> -X utf8 -m unittest tests.test_worker_entry -v
<py> -X utf8 -m unittest tests.test_channel_adapter -v
<py> -X utf8 -m codist.doctor --preflight worker --json
<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
git status --porcelain -- src/codist/doctor.py src/codist/worker.py src/codist/channel_adapter.py src/codist/process_tree.py tests/test_m10_preflight.py
```

## draft.md 必含

```
STATUS: draft
## 六条逐条处置（P0-1、P0-2、P1-6、P1-probe、P1-env、P2-repr：改了什么、哪个用例证明）
## 复跑结果（15+/27/11 三条）
## 实仓预检现状（仍红的两项）
## 写集（git status 原始输出）
## 还没做
```
