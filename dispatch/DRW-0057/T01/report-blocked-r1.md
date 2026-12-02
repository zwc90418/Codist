# DRW-0057 / T01｜施工前置阻塞

**结论：`propose(continue)`。T01 未开工、未交付，不可受理。** `DRW-0057` rev1 缺图级激活，`drawing_rituals` 缺图纸要求的督导 provisional 映射。本班没有自行落事件或放宽门禁。

## 阻塞与续作

- 已验证流水末尾 seq `1520`：`1519` 为 `drawing.validated`，`1520` 为 rev1 `DRW-0057/T01` 的 `task.activated`。没有对应 `drawing.activated`，活动图为 `None`。`activation.require_active('.', 'DRW-0057', 1)` 报 `E_DRAWING_NOT_ACTIVE`（exit `1`）；`-m codist.next --json` 给出候选激活提示，`target` 为 `null`（exit `0`），不是施工路由。规则见 `docs/WORKER.md:114`。
- 已验证流水中 `drawing_rituals` 的 `arch.module.provisional` 匹配数为 `0`。`drawings/DRW-0057.md:32` 将映射交给督导；`rebind` 已由 ARCH 声明，不重复映射。
- 请督导用真实当前时间执行 `{python} -m codist.dispatch activate --drawing-id DRW-0057 --revision 1 --at <now> --root .`，为 `drawing_rituals` 记有效的既有层映射，再用 `codist.next --json` 核对 current 路由，然后恢复 T01。

## AC-219 逐项状态

以下为合同证据入口：**均未执行，无退出码**。对应测试文件尚未获准落地，基线不替代验收。

| Case | 计划落点（未实现） | 合同命令 |
| --- | --- | --- |
| C-01 | `drawing.py` / `drawing_rituals.py`：改版授权、正本及激活恢复 | `py -X utf8 -m unittest tests.test_m10_rituals.Rituals.test_amend_apply` |
| C-02 | `ledger_store.py`：新写入时间容差 | `py -X utf8 -m unittest tests.test_m10_rituals.Rituals.test_future_event_rejected` |
| C-03 | `rebind.py`：三分类与有权机械重算 | `py -X utf8 -m unittest tests.test_m10_rituals.Rituals.test_rebind_three_classes` |
| C-04 | `drawing.py` / `next_model.py` / `supervisor.py`：只读检查、显式注册提示、缺 timeout 明拒 | `py -X utf8 -m unittest tests.test_m10_rituals.Rituals.test_check_no_side_effect` |
| C-05 | `channel_adapter.py` / `supervisor.py` / `ledger.py` / `drawing_rituals.py`：独立重试和锁内旧包归档 | `py -X utf8 -m unittest tests.test_m10_rituals.Rituals.test_bounded_channel_startup_transient_retries` |

## 已跑证据（未改代码的基线）

下列命令均因 `py` 报 `No installed Python found!` 退出 `112`：

```powershell
py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list
py -X utf8 -m codist.arch check arch/ARCH-0001.md
```

下列命令使用本机 Python 3.12.9 直连（`$exe` 为该解释器，`PYTHONPATH` 指向 `src`，禁写字节码）：

```powershell
& $exe -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list
& $exe -X utf8 -m codist.arch check arch/ARCH-0001.md
& $exe -X utf8 -m unittest tests.test_ledger_core tests.test_ledger_head tests.test_ledger_recover tests.test_next_model_preflight tests.test_next_model_preflight_readonly tests.test_drawing_amend tests.test_review_channel.Channel tests.test_channel_adapter
& $exe -X utf8 -m unittest tests.test_supervisor_budget
```

1. 图纸 list：exit `0`，`pass`。未跑 full。两条门禁前后，`ledger/current.jsonl`、`ledger/HEAD.json`、`drawings/REGISTRY.json`、`drawings/DRW-0057.md` 的 SHA-256 均未变。
2. ARCH：exit `0`，仅既有 `W_ARCH_BUDGET_UNCALIBRATED`。
3. 组合回归：exit `0`，120 项通过。当前树没有同名的 `tests.test_ledger_store`、`tests.test_next_model`、`tests.test_drawing_rituals`，已复跑上列相邻套件。
4. 督导预算：exit `1`，15 项中两条失败：`test_supervisor_section_roundtrip` 和 `test_supervisor_section_roundtrip_and_worker_type_axis` 均报 `E_INTERNAL: /agents.json: cannot write configuration`。未修改代码时已复现，未修复、未记为通过。

## 行数与评审

既有文件按 `len(path.read_text().splitlines())` 取基线，回执前独立复点。三个新增文件未创建，尚未评估所需净增行数。

| 文件 | 前 | 后 | 净变化 |
| --- | ---: | ---: | ---: |
| `src/codist/drawing.py` | 1650 | 1650 | 0 |
| `src/codist/ledger_store.py` | 413 | 413 | 0 |
| `src/codist/ledger.py` | 143 | 143 | 0 |
| `src/codist/next_model.py` | 407 | 407 | 0 |
| `src/codist/supervisor.py` | 400 | 400 | 0 |
| `src/codist/channel_adapter.py` | 475 | 475 | 0 |
| `tests/test_supervisor_budget.py` | 1657 | 1657 | 0 |

自评审未运行：没有本班 diff 或五条 case 收据可送审。P0/P1/P2 均未评定，不是零。未生成 `review-task.md`、`astra.md` 或复审件。

本班只写本回执。未动以上七个既有文件，未新建 `rebind.py`、`drawing_rituals.py`、`test_m10_rituals.py`；未动 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`docs/` 或其他 `dispatch/` 文件。未碰 T02–T04、未注册、未写账本、未启动督导、未提交 Git。工作区既有改动保留。
