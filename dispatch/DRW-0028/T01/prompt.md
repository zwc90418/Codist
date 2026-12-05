<!-- preflight: task=DRW-0028/T01 drawing=DRW-0028 stage=build write=src/codist/supervisor_preview.py,src/codist/supervisor.py,tests/test_supervisor_preview.py,docs/capability-baseline.json -->

# DRW-0028 T01：`supervisor preview --drawing` 离线预派生 + `task_guidance` 增量拼接

你是 codist 仓库（`F:\codist`）的施工 worker。**合同在图纸里**：

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 dispatch/M9/task_spec.py drawings/DRW-0028.md T01
```

## 写集（只许改这些）

| 文件 | 动作 |
|---|---|
| `tests/test_supervisor_preview.py` | **新建**（先红后绿；本任务交付 AC-201 的 c1、c2 与 W-01/W-02 负例） |
| `src/codist/supervisor_preview.py` | **新建**（ARCH rev42 已登记 `planned`，`layer=service`，≤400 行） |
| `src/codist/supervisor.py` | 接入 `preview --drawing <ID>` 子命令；**当前 396 行，先腾再增，净增 ≤4 行**，显式 `add_argument` |
| `docs/capability-baseline.json` | 登记新子命令与开关（`claimed_by: "REQ-175"`）并同步 `ratchet.total` |
| `dispatch/DRW-0028/T01/run/` | 证据（工具追加） |

## 硬规矩

1. **只读复用、不许改** `src/codist/supervisor_wake.py`（351 行）——只能调用它的公开函数；
   需要钩子时在 `report.md` 里写「需要 DRW-0025 amend」并停手，**不要自己改它**。
2. `task_guidance` **只做增量**：不改已注册契约字段（`scope`/`forbidden`/`steps`/`done_when`）、不削弱禁写集、
   拼接前后图纸 `drawing_hash` 必须逐字节一致（测试要真的断言这一点）。
3. 常规首派 `attempt=1` **零等待**：不得引入额外复核阻塞。
4. 离线：不连真实 DSH/网络，全部用假传输层与临时目录。确定性：时钟可注入、输出显式排序。
5. `supervisor.py` 的 `add_argument` **逐个显式**（D-CH21）；行数超了就迁移逻辑，不许折叠。

## 验收

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
New-Item -ItemType Directory -Force -Path dispatch/DRW-0028/T01/run | Out-Null
py -X utf8 -m unittest tests.test_supervisor_preview 2>&1 | Tee-Object -Append dispatch/DRW-0028/T01/run/gates.log
py -X utf8 -m unittest tests.test_supervisor_queue tests.test_supervisor_wake tests.test_delegation_anchor 2>&1 | Tee-Object -Append dispatch/DRW-0028/T01/run/gates.log
py -X utf8 dispatch/M9/gates.py --milestone M8 --no-suite 2>&1 | Tee-Object -Append dispatch/DRW-0028/T01/run/gates.log
```

判据：`tests.test_supervisor_preview` 全绿（c1/c2 + W-01/W-02）；另两个模块全绿（证明没碰坏既有督导路径）；
13 门禁全 `exit=0`；`supervisor.py`、`supervisor_preview.py` 行数实测 ≤400；能力库存 = `ratchet.total`。

## 自评审

写 `dispatch/DRW-0028/T01/review-task.md`（findings 必须引用图纸 `expect`/`must_not` 或 PRD `AC-201` 的 case），然后：

```powershell
py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0028/T01/review-task.md --out dispatch/DRW-0028/T01/review-r1.md --model gpt-6.2-astra --timeout 1800
```

P0/P1 修完再复审，最多 3 轮。

## 交付

`dispatch/DRW-0028/T01/report.md`：首行 `STATUS: done|blocked`，含逐条步骤结果、行数实测、门禁结果、
`git status --porcelain`、自评审计数、遗留项。
