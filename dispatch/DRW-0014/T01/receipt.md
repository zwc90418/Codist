# DRW-0014 T01 收据 — ARCH 契约：签字、回滚、内容快照

> **A5 补记（post-hoc，2026-11-06）**：本收据由 M4 收口后的复跑生成，**不是施工当时写的**。
> `drawings/DRW-0014.md` 的 T01 在 `declarations.created` 里声明了本文件，但 M4 收口时
> 由 A6 直接产出 `docs/closure/M4.json`（59 条证据），A5（任务收据）没有派工，本文件直到
> 本轮 A5b 才存在。下面每条只写**本轮实测**的命令、退出码、输出摘要与时间；不回填
> “当时通过”，也不把复跑结论冒充施工当时的记录。

- **图纸**：`DRW-0014` rev1，schema `codist/drawing@6`；`drawing_hash = 16f0e1f93447ecc9579ea9bbad3e6e34c1e55f912e02494cc2d8d9210bb7d9c6`
  （注册事件 `drawing.validated` seq **173**）。
- **收口**：`M4` 已关闭，`milestone.closed` seq **174**，
  `evidence_digest = 23e55e4525e4e658707f8fd8268ad0c71865dee8af25d08c7c7dc812d1a1ad66`。
- **任务**：T01（kind `baseline`），判据 AC-114 / AC-115 / AC-116；REQ-95 / REQ-96。
- **执行时间**：2026-11-06T20:09:04+08:00（Asia/Shanghai）；解释器 `py -3` = Python 3.12.9；
  `$env:PYTHONPATH = F:\codist\src`；仓库根 `F:\codist`，HEAD `8b05603`。
- **复跑入口**：`py -3 dispatch/M4/A5/rerun_evidence.py --task T01`；
  原始输出（命令、退出码、原始 hash、工作树前后状态）在 `dispatch/M4/A5/logs/T01.log`。
## 1 证据逐条复跑（5 条）

命令原文取自 `docs/closure/M4.json` 的 `evidence[]`（`drawing=DRW-0014`, `task=T01`）；
`{python}` 按仓库惯例换成 `py -3`。输出 sha256 是**本次复跑**的归一化 hash
（口径见 §4）；“与 closure”一列是拿它与 `closure.output_sha256` 逐字比较的结果。

| evidence | 命令原文 | expect_exit | closure.actual_exit | 本次复跑 exit | 输出 sha256（本次复跑，归一化） | 与 closure | 判定的 AC |
|---|---|---|---|---|---|---|---|
| C-01 | `py -3 -m unittest tests.test_arch_confirmation` | 0 | 0 | **0** | `a281ffd96c892d8dddd3779131fa06043d96e9afe3af9a5fa81c60f23306c4e3` | 一致 | AC-114 |
| C-02 | `py -3 -m unittest tests.test_arch_rollback` | 0 | 0 | **0** | `a281ffd96c892d8dddd3779131fa06043d96e9afe3af9a5fa81c60f23306c4e3` | 一致 | AC-115 |
| C-03 | `py -3 -m unittest tests.test_arch_snapshot` | 0 | 0 | **0** | `a281ffd96c892d8dddd3779131fa06043d96e9afe3af9a5fa81c60f23306c4e3` | 一致 | AC-116 |
| C-04 | `py -3 -m codist.arch rebuild` | 0 | 0 | **0** | `cbe7353af0a2131384bce6be715af9de2e46b408d3caea08fcdee7a70640b4f3` | 一致 | AC-116（重建面） |
| C-05 | `py -3 -m codist.arch check arch/ARCH-0001.md` | 0 | 0 | **0** | `20e93068f7614527ce01f714318f4e1e5ac4f8609ab1da4abb81523a42ce3df8` | 一致 | AC-114（契约自洽面） |


每条命令本次输出的首行/末行（完整内容见 `logs/T01.log`）：
- **C-01**（0.41s）：Ran 10 tests in 0.049s / OK
- **C-02**（0.61s）：Ran 9 tests in 0.307s / OK
- **C-03**（0.69s）：Ran 13 tests in 0.364s / OK
- **C-04**（0.18s）：已写 arch/REGISTRY.json：2 个 revision，0 个孤儿快照（不删）
- **C-05**（0.19s）：（无输出）


## 2 `expected[]` 落点（图纸原文 + 本次实测）

| expected | 断言（图纸原文） | 落点 run | 本次实测 |
|---|---|---|---|
| X-01 | 无签字/非法代签/代签无来源各自被拒；改签字不改变 arch_hash | C-01 | exit **0** ✓（与 closure 一致） |
| X-02 | 回滚=新 revision + rollback_of；同内容回滚不报 stale；缺签字/影响面即拒 | C-02 | exit **0** ✓（与 closure 一致） |
| X-03 | 只凭事件+快照离线重建；快照缺失或篡改拒绝重建而不是猜 | C-03 | exit **0** ✓（与 closure 一致） |
| X-04 | rebuild 退出 0：ARCH 索引与事件+快照一致 | C-04 | exit **0** ✓（与 closure 一致） |
| X-05 | arch check 退出 0：已注册 rev4 正文可解析且 pin 自洽 | C-05 | exit **0** ✓（与 closure 一致） |

## 3 复跑方式（可直接粘贴）

```powershell
$env:PYTHONPATH=(Resolve-Path .).Path + '\src'

# 本任务 5 条一次跑完，并把命令/退出码/原始 hash 落盘到 logs/T01.log
py -3 dispatch/M4/A5/rerun_evidence.py --task T01

# 或逐条（与 closure 的 cmd 逐字对应）
py -3 -m unittest tests.test_arch_confirmation
py -3 -m unittest tests.test_arch_rollback
py -3 -m unittest tests.test_arch_snapshot
py -3 -m codist.arch rebuild
py -3 -m codist.arch check arch/ARCH-0001.md
```

## 4 差异 / 未验

- exit：5/5 与 closure 记录的 `actual_exit` 一致（全 0），无差异。
- 输出 hash：5/5 归一化 `output_sha256` 与 closure 逐字一致。C-01…C-03 三条 hash 相同（`a281ffd9…`）是归一化口径的结果——unittest 的用例数与耗时被抹掉，剩下同形的进度行 + `OK`；三者的**原始 stderr** sha256 各不相同，stdout 均为空（空串 sha256 = `e3b0c442…`），见 `logs/T01.log`，不是复制粘贴。
- C-04 `arch rebuild` 的 stdout 是“已写 arch/REGISTRY.json：2 个 revision，0 个孤儿快照（不删）”；命令前后 `git status --porcelain` 完全一致（只有本轮新增的`?? dispatch/M4/A5/rerun_evidence.py`），说明写出字节与已提交版本相同，没有改注册产物。
- 未验：快照文件与 seq171 的 `snapshot.sha256` 的逐字节一致性只由 C-03（测试）与C-05（`arch check`）间接覆盖；本收据没有另写独立校验脚本。

---

本收据的表格由 `dispatch/M4/A5/build_receipts.py` 按 `logs/summary.json` 与 `docs/closure/M4.json` 生成（数字不手抄）；散文与判定是 A5b 施工会话写的。
