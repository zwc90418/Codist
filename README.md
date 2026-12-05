# codist

施工链工具：需求（PRD）→ 图纸 → 账本 → 督导 → 派工 → 评审。

- 目标与设计结论见 `docs/HANDOFF.md`
- 双机接续见 `docs/HANDOFF_TWO_MACHINES.md`
- 项目规则见 `AGENTS.md`
- 写图 agent 的说明见 `skills/codist-drawing/SKILL.md`
- 已知待办见 `docs/TODO.md`
- 变动记录见 `CHANGELOG`，许可证见 `LICENSE`

## 状态

M1–M9 已正式收口（最新收口事件 `milestone.closed` seq 1281，见 `docs/closure/M9.json` 与 `docs/PROGRESS.md`）。当前处于 **M10A**（发布前止血与解锁，活动图 `DRW-0057`）施工收尾阶段；M10B 与 M10C 待出图。

- 实时进度表见 `docs/PROGRESS.md`（由 `codist.plan --write` 从账本与已注册产物确定性生成，勿手改）。
- 0.1.0 发布边界与顺延说明见 `CHANGELOG`（外部样例项目全链无人值守验证与自动关图已顺延至 M11）。

## 安装与依赖

- **Python ≥ 3.12**（单一解释器，不假定裸 `python`；Windows 建议使用 `py -X utf8`）。
- 运行时零第三方依赖（仅标准库；`setuptools>=68` 仅用于安装构建）。
- 在仓库根目录执行可编辑安装（REQ-49，安装后在任意目录均可运行 `{python} -m codist.*`，无需手动设置 `PYTHONPATH`）：

```text
py -X utf8 -m pip install -e .
```

## 快速上手（`doctor --preflight`）

开工或派工前，先执行环境与状态预检：

```text
py -X utf8 -m codist.doctor --preflight worker       # 检查 worker 所需解释器/tzdata、仓外 TEMP、Git、模型与写集余量
py -X utf8 -m codist.doctor --preflight supervisor   # 检查督导侧唤醒包、图纸漂移、活动 pin 与未来时间事件
```

常用主链入口：

```text
py -X utf8 -m codist.next                            # 由账本判定当前阶段、唯一建议动作与应加载 skill
py -X utf8 -m codist.plan --check                    # 逐字节校验 docs/PROGRESS.md 是否与账本一致
py -X utf8 -m codist.ledger verify --full            # 全量校验账本哈希链与封套形状
py -X utf8 -m codist.arch check arch/ARCH-0001.md    # 校验架构契约、越层边与棘轮基线
py -X utf8 -m codist.arch headroom                   # 输出权威文件行数与剩余棘轮额度
```

> 样例项目一条命令起跑：外部样例项目已按 §17 顺延至 M11，待样例项目落地后在此补齐起跑命令。

## 开发

```text
py -X utf8 -m unittest discover -s tests -t . -v              # 离线测试套件
py -X utf8 -m codist.sources index                            # 列出讨论锚点与 id
py -X utf8 -m codist.sources check --prd prd/PRD-0001.md      # 覆盖账本 + 双向核对
py -X utf8 -m codist.prd check prd/PRD-0001.md                # 只读校验 PRD
py -X utf8 -m codist.prd register prd/PRD-0001.md             # 校验 + 覆盖门禁通过后注册
py -X utf8 -m codist.drawing check --stage list drawings/DRW-0057.md  # 确认前只读自检
py -X utf8 -m codist.plan --write                             # 从账本重新生成 docs/PROGRESS.md
```

## 目录

| 路径 | 用途 |
|---|---|
| `reqdiscuss/` | agent 与用户的原始需求讨论记录（PRD 的**唯一输入源**），含每个项目的覆盖账本 `coverage.json` |
| `prd/` | 已注册的 PRD 正文 |
| `arch/` | 已注册的系统架构（ARCH）、影响面记录与棘轮基线 |
| `drawings/` | 施工图纸（md）与其校验产物（json） |
| `ledger/` | 事件流水（追加写） |
| `reviews/` | 制品/代码评审报告与评审债务清单 `REVIEW-DEBT.json` |
| `src/codist/` | 工具源码 |
| `tests/` | 离线测试与假 worker/评审夹具 |
| `skills/` | 面向 agent 的分阶段说明（`codist-drawing/SKILL.md` 等） |
| `docs/` | 设计、交接、收口、教学增量与进度报告 |
| `run/` | 运行时临时产物目录（已由 `.gitignore` 忽略，临时文件不得散落仓根） |
