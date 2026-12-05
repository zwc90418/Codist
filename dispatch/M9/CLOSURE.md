# M9 收口清单（活文档，最后一步按实测更新）

> 判据只有一条机器权威：`py -X utf8 -m codist.closure check --milestone M9 --json` 返回 `gaps: []`。
> 本文件是**怎么做完**的顺序表，不是判据本身。任何数字以当场重跑为准。

**2026-11-26 02:12 实测**：91 gap = `E_MILESTONE_NOT_READY` 58 + `E_AC_UNREACHABLE` 31 + `E_ARCH_RATCHET` 1 + `E_TEACHING_MISSING` 1。
（T06 收口前是 97。）

| 阶段 | 内容 | 门禁/证据 | 状态 |
|---|---|---|---|
| R0 | 测试隔离：测试不许把假唤醒推给操作员（D-CH19） | 13 门禁 + 靶向 38 tests | 施工中 |
| R1 | 停轮锚点与规则注入（D-CH18） | 靶向 + 13 门禁 | 待派 |
| R2 | 通道入口与探针容错（治本） | 靶向 + 真实收据 | 待派 |
| DRAW | 五张图纸草稿 → 注册（DRW-0026…0030） | `drawing check --stage full` 逐张 | 起草中 |
| ARCH41 | 新增 3 个 planned 模块（judge/authority/converge） | `arch check` + 13 门禁 | 待做 |
| BUILD | 五张图共 21 个任务 | 每任务靶向 + 全量套件 | 未开工 |
| DEBT | 评审债 40 条 / 14 个占位清零 | `12-review-debt` | 未开工 |
| TEACH | `docs/teaching/M9.json` | `AC-*` 教学卡 | 未开工 |
| ACCEPT | T01–T04 的 `task.accepted` 链补齐 | 账本 | 未开工 |
| RATCHET | `arch/ratchet.json` 里 `ownership.py` 的例外（`due=M9@2027-03-31`） | `09-closure` | **必须排在最后两步之前** |
| CLOSE | `task.accepted` + `drawing.closed` + `milestone.closed` + 本份清单定稿 | 全 13 门禁 + 全量套件 | — |

## 硬约束（收口期间不许松）

1. **一个事实一个权威**：状态只从账本派生；`current_task`、图纸 json、评审结论各有唯一写者。
2. **不在施工轮里写 Git**；每轮验收绿了才提交，一次一笔、只暂存精确文件。
3. **行数上限只靠压缩或迁移**，不许用让 `enumerate_inventory` 看不见的折叠语法（D-CH21）。
4. **评审意见必须引用图纸 `expect`/`must_not` 或 PRD AC**，否则只能记 advisory（D-CH8/D-CH22）。
5. **四条代决禁区**一律停在 `BLOCK_*` 等操作员：PRD 代签越权、四类 ARCH 变更、价值取舍、二次评审争议。
6. **长程编排权只归 `codist.supervisor`**：不启用宿主 Goal / `/goal` / Stop-Hook 自循环；入队或派工后结束当轮 Turn。

## 收口前必须一次性复核的四件事

1. `py -X utf8 dispatch/M9/gates.py --milestone M9 --no-suite` 全 `exit=0`（**13 条**，不是 12 条）。
2. `py -X utf8 -m unittest discover -s tests -t .` 全绿（T06 基线：3727 tests / skipped=3 / 1457s）。
3. `docs/capability-baseline.json` 的 `ratchet.total` 与实时 `enumerate_inventory` 双向差集为空。
4. 真仓根目录没有 `run/supervisor/` 残留（R0 之后这是回归判据）。
