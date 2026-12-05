# DRW-0057 / T03 回执｜AC-223

**实现已交付，未登记验收。** C-10～C-13 单跑和隔离收口执行器均退出 0；图纸 list 与 ARCH 检查退出 0。相邻套件有两处非本轮红项，未越界修改。2026-12-01 真实树预查为 PRD 退出 0、总前置退出 2，不能据此收口。

## 四条 case 与命令

本机 `py` 两条门禁命令均报 `No installed Python found!`、退出 112。以下在仓根同参数改用已安装的 Python 3.12.9：`$Python = Join-Path $env:LOCALAPPDATA 'Programs/Python/Python312/python.exe'`；`$env:PYTHONPATH='src'`、`$env:PYTHONDONTWRITEBYTECODE='1'`。

| Case | 实现落点与反例 | 证据命令（各退出 0） |
|---|---|---|
| C-10 / c1 | `src/codist/closure_debt.py:290` 实跑指定日的 `prd check`；`src/codist/plan_inputs.py:99` 读原表。夹具在实际日期先退出 2，修复后退出 0，移除 PRD 基线或任一 ARCH 表各报 `E_FIELD_MISSING`。 | `& $Python -X utf8 -m unittest tests.test_m10_debt.DebtClearance.test_prd_check_green_at_close` |
| C-11 / c2 | `src/codist/closure_debt.py:187`、`src/codist/closure_debt.py:227` 核三类处置、单笔身份与原证哈希；逐项移走凭证、改证据字节、改占位内容或日期格式都拒。46 条分离，仅核冻结原状和日期。 | `& $Python -X utf8 -m unittest tests.test_m10_debt.DebtClearance.test_each_due_debt_disposed` |
| C-12 / c3 | `src/codist/closure_debt.py:57` 从固定 Git 对象读原状，`src/codist/closure_debt.py:227` 比原/现行单笔 due；三表共同移到未来仍逐条拒绝。 | `& $Python -X utf8 -m unittest tests.test_m10_debt.DebtClearance.test_batch_due_shift_rejected` |
| C-13 / c4 | `src/codist/closure_debt.py:178`、`src/codist/closure_debt.py:227` 对四笔各校授权、理由、M10 目标与另件实证/性质豁免；缺任何一件、复用授权、只有顺延或普通裁决均拒。 | `& $Python -X utf8 -m unittest tests.test_m10_debt.DebtClearance.test_four_urgent_debts_require_separate_settlement` |

同一解释器从图纸读取 T03 的四个 `step.run`，原样交 `closure._run_command(run, Path.cwd(), {})`：C-10、C-11、C-12、C-13 的 `actual_exit=0`、`isolation_violation=False`，外层退出 0。用例用临时仓和离线事件夹具，PRD 检查本身不 mock；核对前后夹具树的文件路径与字节相同。

| 命令 | 实测 |
|---|---|
| `& $Python -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` | 0，`pass` |
| `& $Python -X utf8 -m codist.arch check arch/ARCH-0001.md` | 0；planned 落盘和预算告警，无阻断 |
| `& $Python -X utf8 -m unittest tests.test_plan` | 0，21 项 |
| `& $Python -X utf8 -m unittest tests.test_plan_report` | 0，21 项 |
| `& $Python -X utf8 -m unittest tests.test_plan_segments` | 1，11 项中 1 红：`tests/test_plan_segments.py:241` 的账本段引用白名单。只读 A/B 用 HEAD 中的 `plan_inputs.py` 并排除两个 T03 新 Python 文件，仍是逐条完全相同的 44 项（首项 `src/codist/drawing_rituals.py:143`）；归因命令退出 0。 |
| `& $Python -X utf8 -m unittest tests.test_gate_decoupling` | 1，8 项中 1 红：`tests/test_gate_decoupling.py:880` 的码集基线 51，活树 52。只读载入 HEAD 的码表，条数和 SHA-256 均匹配断言；活树只多 `src/codist/codes.py:272` 的既有 `E_CONFIG`；归因命令退出 0。 |
| `& $Python -X utf8 -m unittest tests.test_closure_replay_basis` | 0，11 项 |

两项红门均不改断言、不扩写集；请督导确认既有白名单和码表基线由谁承接。`git diff --check -- src/codist/plan_inputs.py` 退出 0。

## 逐文件行数

UTF-8 `ReadAllLines`、Python `bytes.splitlines()` 双算一致；既有文件另以 Git diff 的 +10/-10 复核。

| 文件 | 轮前 → 轮后 | 净变化 |
|---|---:|---:|
| `src/codist/plan_inputs.py` | 230 → 230 | 0 |
| `src/codist/closure_debt.py` | 0 → 332 | +332（≤400） |
| `tests/test_m10_debt.py` | 0 → 239 | +239 |
| `docs/M10A-debt-reconciliation.md` | 0 → 51 | +51 |
| `dispatch/DRW-0057/T03/report.md` | 0 → 48 | +48 |

## 读表口径与未做

- 已读图纸 T03、PRD 的 REQ-185/187/188/197 与 AC-223、T02 r5 回执及 M2 清单／交接。对照不可替换的 `9564fd399e6f770b59c4161051bd6eb611811ca0` 与现行表：`docs/prd-contract-baseline.json` 看 pin、实际日期与四笔 `manual_fields`；`arch/layers-allowlist.json`、`arch/clock-allowlist.json`、`arch/ratchet.json` 看单笔双锚（无 due 的棘轮仅记规模）。`docs/capability-baseline.json` 核日历债和本里程碑锚，`drawings/RUN-DEBT.json` 核表头 due 与每条 run，`dispatch/M1/manual.jsonl` 核手签债（含 open 的 AC-02），`reviews/REVIEW-DEBT.json` 核 46 条冻结占位与后追加的普通债。完整 ID、凭证及后续责任见 `docs/M10A-debt-reconciliation.md:11`。
- 实际施工预查：`& $Python -X utf8 -m codist.closure_debt --root . --milestone M10A --now 2026-12-01` → **2**，`prd_check_exit=0`、历史占位 46。阻断对象为 AC-40/43/46/47 各自的独立授权及另件清偿前件，以及非历史的 DRW-0048 rev1、DRW-0049 rev20 缺处置。请督导提供真实授权和证据后按实际收口日重跑；正式收口未做。
- REQ-185/188 仅消费已核验且形状合法的事件；账本写入契约由 M10B 承接。两条路径在本轮为离线事件夹具，不宣称现场已有事件或取得豁免/裁决。
- 独立自评审：**未跑**。尝试 `codex exec --skip-git-repo-check --ephemeral -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only`，app-server 初始化因沙箱拒绝访问（os error 5）退出 1，未产出结论。
- 未修改原债表、真实账本、图纸、ARCH、其他任务或相邻测试；未注册、未写 Git、未重跑 46 条占位，未添加 skip／expectedFailure。
