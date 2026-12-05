**结论：DRW-0024 rev1 / T05 完成，AC-192/c1–c2 通过。** `scaffold skeleton` 只生成候选，不判绿、不注册；`doctor` 已接入四类作战卡检查。

**三步收据**
- C-01：`py -X utf8 -m unittest tests.test_teaching_cards.TeachingCards.test_skeleton_matches_authoritative_schema` → **1**。实现前真实 `scaffold` 入口返回 2：`invalid choice: 'skeleton'`，触发目标断言 `AssertionError: 2 != 0`，不是导入失败。
- C-02：`py -X utf8 -m unittest tests.test_teaching_cards.TeachingCards.test_skeleton_matches_authoritative_schema` → **0**。
- C-03：`py -X utf8 -m unittest tests.test_teaching_cards.TeachingCards.test_worker_card_limits_content_and_safety_valve` → **0**。

**c1：骨架实证**  
临时目录中，`scaffold skeleton` 退出 **0**，产物预填 `codist/drawing@7`、`PRD-9001 rev1`／`ARCH-9001 rev1` 的完整 hash、`mode=baseline` 和 `stage=milestones`。只填业务空槽，保留机器预填值；真实 `drawing check --stage list --json` 退出 **0**，返回 `[]`。C-02 输出完整 diff，摘录：

```diff
--- generated.skeleton:drawing
+++ minimal-fill
- "entry": ""
+ "entry": "T01"
- "title": ""
+ "title": "DRW-9002 变更与依赖夹具"
- tasks[0]: task_id="", kind="", declarations={}
+ tasks[0]: task_id="T01", kind="build", declarations={authority_of: […], created: […]}
```

**c2：五类拒绝实证**  
五个 `subTest` 均观察到 `doctor` 退出 **2**，且返回定位和可执行 `fix`。

| 违规 | 定位 | 拒绝码 |
|---|---|---|
| 缺首段停手安全阀 | `worker/code.md:3` | `E_FIELD_MISSING` |
| 61 行 | `worker/code.md:61` | `E_FIELD_OUT_OF_RANGE` |
| 缺禁止写集红线 | `worker/code.md:5` | `E_FIELD_MISSING` |
| 四步命令换成无效参数 | `worker/code.md:10` | `E_FIELD_OUT_OF_RANGE` |
| 第 6 条实证坑 | `worker/code.md:22` | `E_FIELD_OUT_OF_RANGE` |

**硬门禁与额度**
- `py -X utf8 -m unittest` 分别运行 `tests.test_teaching_cards.TeachingCards`、`tests.test_doctor`、`tests.test_scaffold_gate`、`tests.test_worker_entry`、`tests.test_arch_rubric`：均退出 **0**（2、23、8、25、6 例）。
- `py -X utf8 -m codist.doctor`、`py -X utf8 -m codist.doctor --worker-cards`、`py -m codist.arch check arch/ARCH-0001.md` 均退出 **0**；架构检查无 `E_ARCH_RATCHET*`。
- `worker/arch.md:1`、`worker/code.md:1`、`worker/management.md:1`、`worker/requirements.md:1` 各 **19 行**，两种计数方式一致。`doctor.py` 1065 行（+24），`scaffold.py` 66 行（+31），`teaching_cards.py` 168 行。
- `py -X utf8 -m codist.doctor --skills` 退出 **0**，仍按 **200/50** 检查；`tests.test_skills_inventory` 65 例通过。`skills/**` 与 `arch/ratchet.json` 无差异。

**自评审：** R1 两次超时；R2–R4 报出的 Windows 写入边界和 Markdown 绕过均已修复并补回归。R5 评审脚本退出 **0**，`verdict=pass`，P0/P1/P2 均为 **0**，见 `dispatch/DRW-0024/T05/review-r5.json:1`。

**未做项：** 未写 Git 或账本，未对真实仓库运行 `--stage full`；正式受理与 ARCH 转正由督导处理。

STATUS: done