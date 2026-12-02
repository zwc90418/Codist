# DRW-0048/T04 · run5：收尾 1 个 P0 + 3 个 P1（r3 复审结论）

`dispatch/DRW-0048/T04/astra-r3.md`：**P0=1 / P1=3 / P2=0 / fail**。已判「已修」的**不要再动**：pin（`doctor.py:183`）、收口三态（`doctor.py:189`）、`repr=False`、默认执行路径的探针 env、静态非法 env 拒绝。

## [P0] `doctor.py:111` 松散 ref 只查存在、不读内容

现状：合法符号 HEAD（`ref: refs/heads/main`）+ **空的分支 ref 文件** + `objects/` 就被判为有效工作树。
要求（仍零 spawn）：
- 松散 ref 必须解析到**合法 OID**（40 或 64 位十六进制），空值/坏值/非十六进制一律不认；
- refs 里再出现 `ref: …`（符号引用）时按链解析，**检测环**并拒绝；
- `HEAD` 为十六进制 → detached，绿；
- 用例：可解析到真实提交的正例（`refs/heads/main` 内容为 40 位 OID）→ 绿；**空 ref 文件** → 红；**环引用**（A→B→A）→ 红；其余保持。

## [P1] `channel_adapter.py:212` 旧签名 runner 静默丢 `env`

现状：包装器收到 `env` 后调用 `runner(argv, **kwargs)`，把 `env` 丢掉；该 runner 若起子进程就继承父环境，却仍报成功。
要求：
- **live probe** 路径要求 runner 支持 `env`；不支持 → 在**启动前**明确拒绝（`rejected` + 既有 bad-field 码，或专门的不可用原因），不许「丢 env 还报成功」；
- 普通调用**未传 `env`** 时保持旧签名兼容（不得因这次改动让既有自定义 runner 全废）；
- 用例：旧签名 runner + live probe → 启动前拒绝；旧签名 runner + 未传 env → 仍工作。

## [P1] `channel_adapter.py:264/301` 校验的不是最终交给 runner 的那份

现状：遍历 `request.env` 校验，之后仍把**同一个可变映射**交给 runner；调用者可在两步之间改值（甚至改成 NUL）让未校验环境抵达 spawn，失败还会迟至 spool 写入之后。
要求：任何 I/O 之前把 `env` **复制成私有 dict**，校验该副本，并**只把该副本**传下去；用例：传一个自定义 `dict` 子类/在 `__getitem__` 或校验后改值，断言 runner 收到的是已校验快照、且替换成 NUL 也不会抵达 spawn。

## [P1] `doctor.py:249` 写集行限对「棘轮不治理的路径」也判死

现状：写集逐路径套 400 行限，但 `ratchet_inputs` 只枚举 `src/codist/*.py`、`arch_ratchet` 的基线条目也只接受这种路径；于是写集里的 `tests/test_m10_preflight.py`（486 行）**永远无法靠 rev53 冻结解除**。
**督导裁定（照此实现）**：`write-set-margin` 只对**arch 棘轮治理的路径**（`src/codist/<module>.py`，即 `ratchet_inputs` 的枚举口径）判行限；其余路径在 detail 里如实报「不受 arch 棘轮治理：实测 N 行，未参与判定」，**不判失败**。
- 理由：AC-218 说的是「预检与写集余量使用运行时 **arch.line_limit** 生效值」——该值对测试文件根本不存在；R1 的域是生产模块，测试与产物的行数由图纸 `ceilings.file_lines` 另管。硬套 400 会让任务对自己永久自锁，这是 fail-closed 用错地方。
- 必须在 `draft.md` 写明这条裁定与理由；用例：写集里同时放一个超限的 `src/codist/xxx.py` 和一个 500 行的 `tests/xxx.py` → 只报 src 那条红，tests 那条以「不受治理」出现在 detail 里。

## 硬规矩

- 只写五个路径（`doctor.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`、`tests/test_m10_preflight.py`）+ 自己 `draft.md`/`run/`。`tests/test_worker_entry.py` 只读。不 Git。
- 不许为了让 `tests/test_m10_preflight.py` ≤400 而删断言或改断言强度（本轮**不需要**把它压到 400 以下）。
- 收尾写 `draft.md`（`STATUS: draft`），不写 `report.md`。

## 证据命令（全跑）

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
## 四条逐条处置（P0-ref、P1-runner-env、P1-快照、P1-治理范围裁定）
## 治理范围裁定的理由（照抄上面督导裁定，并写你如何用两条用例证明）
## 复跑结果（预检 22+ / worker 27 / 适配器 11）
## 实仓预检现状（仍红几项、分别是什么）
## 写集（git status 原始输出）
## 还没做
```
