# DRW-0014 T06 收据 — 占位与债务

> **A5 补记（post-hoc，2026-11-06）**：本收据由 M4 收口后的复跑生成，**不是施工当时写的**。
> `drawings/DRW-0014.md` 的 T06 在 `declarations.created` 里声明了本文件，但 M4 收口时
> 由 A6 直接产出 `docs/closure/M4.json`（59 条证据），A5（任务收据）没有派工，本文件直到
> 本轮 A5b 才存在。下面每条只写**本轮实测**的命令、退出码、输出摘要与时间；不回填
> “当时通过”，也不把复跑结论冒充施工当时的记录。

- **图纸**：`DRW-0014` rev1，schema `codist/drawing@6`；`drawing_hash = 16f0e1f93447ecc9579ea9bbad3e6e34c1e55f912e02494cc2d8d9210bb7d9c6`
  （注册事件 `drawing.validated` seq **173**）。
- **收口**：`M4` 已关闭，`milestone.closed` seq **174**，
  `evidence_digest = 23e55e4525e4e658707f8fd8268ad0c71865dee8af25d08c7c7dc812d1a1ad66`。
- **任务**：T06（kind `build`），判据 AC-91 / AC-122 / AC-123；REQ-72 / REQ-100。
- **执行时间**：2026-11-06T20:09:15+08:00（Asia/Shanghai）；解释器 `py -3` = Python 3.12.9；
  `$env:PYTHONPATH = F:\codist\src`；仓库根 `F:\codist`，HEAD `8b05603`。
- **复跑入口**：`py -3 dispatch/M4/A5/rerun_evidence.py --task T06`；
  原始输出（命令、退出码、原始 hash、工作树前后状态）在 `dispatch/M4/A5/logs/T06.log`。
## 1 证据逐条复跑（5 条）

命令原文取自 `docs/closure/M4.json` 的 `evidence[]`（`drawing=DRW-0014`, `task=T06`）；
`{python}` 按仓库惯例换成 `py -3`。输出 sha256 是**本次复跑**的归一化 hash
（口径见 §4）；“与 closure”一列是拿它与 `closure.output_sha256` 逐字比较的结果。

| evidence | 命令原文 | expect_exit | closure.actual_exit | 本次复跑 exit | 输出 sha256（本次复跑，归一化） | 与 closure | 判定的 AC |
|---|---|---|---|---|---|---|---|
| C-01 | `py -3 -m unittest tests.test_artifact_review` | 0 | 0 | **0** | `a281ffd96c892d8dddd3779131fa06043d96e9afe3af9a5fa81c60f23306c4e3` | 一致 | AC-91 |
| C-02 | `py -3 -m unittest tests.test_review_placeholder` | 0 | 0 | **0** | `a281ffd96c892d8dddd3779131fa06043d96e9afe3af9a5fa81c60f23306c4e3` | 一致 | AC-122 |
| C-03 | `py -3 -m unittest tests.test_review_debt` | 0 | 0 | **0** | `a281ffd96c892d8dddd3779131fa06043d96e9afe3af9a5fa81c60f23306c4e3` | 一致 | AC-123 |
| C-04 | `py -3 -m codist.review_placeholder show reviews/ARCH-0001.rev4.placeholder.json` | 0 | 0 | **0** | `51d26df1c528ffeac305cd47eead8b365bf0805bc04add1ef5ba2bfdb6d80962` | 一致 | AC-122（EP-03 e2e） |
| C-05 | `py -3 -m codist.review_debt check` | 0 | 0 | **0** | `7c5090851ce6e3032c740f8676e00e9ce3dca7e4b589d706076c8863b0743a31` | 一致 | AC-123（EP-04 e2e） |


每条命令本次输出的首行/末行（完整内容见 `logs/T06.log`）：
- **C-01**（0.37s）：Ran 13 tests in 0.119s / OK
- **C-02**（0.37s）：Ran 14 tests in 0.044s / OK
- **C-03**（0.41s）：Ran 11 tests in 0.119s / OK
- **C-04**（0.16s）：此处待开发：ARCH ARCH-0001 rev4 尚未评审。当前为占位，需要一次人工评审，由督导组织；评审结论落 reviews/ARCH-0001.rev4.review.json，或在后续里程碑由机器化评审替代。
- **C-05**（0.17s）：评审债务清单可用：15 条，未清 15 条


## 2 `expected[]` 落点（图纸原文 + 本次实测）

| expected | 断言（图纸原文） | 落点 run | 本次实测 |
|---|---|---|---|
| X-01 | 每份已注册制品有评审证据；PRD 每版 operator 确认；四个注册门缺记录即拒 | C-01 | exit **0** ✓（与 closure 一致） |
| X-02 | 占位形状合法、提示词逐字节等于模板；二者都缺即拒 | C-02 | exit **0** ✓（与 closure 一致） |
| X-03 | 债务条数可枚举，owner/due/reason 齐全；缺覆盖即拒 | C-03 | exit **0** ✓（与 closure 一致） |
| X-04 | show 退出 0：占位合法并打印固定提示词 | C-04 | exit **0** ✓（与 closure 一致） |
| X-05 | review_debt check 退出 0：清单覆盖全部已注册图纸（含本图登记后） | C-05 | exit **0** ✓（与 closure 一致） |

## 3 复跑方式（可直接粘贴）

```powershell
$env:PYTHONPATH=(Resolve-Path .).Path + '\src'

# 本任务 5 条一次跑完，并把命令/退出码/原始 hash 落盘到 logs/T06.log
py -3 dispatch/M4/A5/rerun_evidence.py --task T06

# 或逐条（与 closure 的 cmd 逐字对应）
py -3 -m unittest tests.test_artifact_review
py -3 -m unittest tests.test_review_placeholder
py -3 -m unittest tests.test_review_debt
py -3 -m codist.review_placeholder show reviews/ARCH-0001.rev4.placeholder.json
py -3 -m codist.review_debt check
```

## 4 差异 / 未验

- exit：5/5 与 closure 一致（全 0）。
- 输出 hash：5/5 与 closure 逐字一致。
- **时序差异（如实记录）**：C-05 与 T08/C-13 的 `review_debt check` 在本轮改`reviews/REVIEW-DEBT.json` **之前**复跑，输出是“15 条，未清 15 条”；改完后（新增 ARCH-0001 rev4 一条）已单独复跑为“16 条”并 exit 0，见`dispatch/M4/A5/report.md` §4。本表保留 15 条那一刻的真实输出，不回填。
- C-04 的 `show` 输出是占位固定提示词（逐字节模板），exit 0。
- 未验：`tests/test_artifact_review.py` 是 T06 唯一新建文件（A2 当时缺失）；本收据只证它现在通过，不证它是 M4 收口时写的。

---

本收据的表格由 `dispatch/M4/A5/build_receipts.py` 按 `logs/summary.json` 与 `docs/closure/M4.json` 生成（数字不手抄）；散文与判定是 A5b 施工会话写的。
