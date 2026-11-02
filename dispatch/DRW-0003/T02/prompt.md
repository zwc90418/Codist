# 任务书：DRW-0003 / T02 —— 三层判据、check/confirm 拆分与 M1 正式收口

> 你是施工 worker。只做 T02，不改合同，不提交 Git。合同原文：`drawings/DRW-0003.md` 机器块 `tasks[1]`（T02），只读。
> 这是本图最关键的一步：`confirm --milestone M1` 会在真账本写下 M1 的 `milestone.closed`，之后 T04–T07 都在这个新事实上跑。

## 必须读

1. `drawings/DRW-0003.md` 的 T02（D-01…D-05 / X-01…X-04 / must_not / steps）。
2. `src/codist/ledger_core.py`（T01 已加 `milestone.closed`）。
3. `src/codist/ledger_store.py`（`Ledger.verified_events`、`locked`、`append`、`find_event`）。
4. `src/codist/ownership.py` 的 `registered_blocks`（已注册图纸按注册表哈希钉版，只读）。
5. `src/codist/prd_parse.py`、`src/codist/plan_model.py` 的读取面；`src/codist/checklist.py` 的 `load_manual` / `manual_status`。
6. `docs/closure/M1.json`（现有文档级收口，里面已有 `ac_deferred` 两条）与 `dispatch/M1/manual.jsonl`。

## 交付

**D-01 `src/codist/closure_model.py`（纯函数，domain，不读文件、不跑子进程）**
- `l0_closure(plan, prd, drawings, deferred) -> findings`：
  - 里程碑的每条 REQ 必须被某张**已注册**图的 `scope.req_refs` 覆盖；`deferred[].req_refs` 里的 REQ 计入覆盖但标 `deferred`，不算已验证；
  - 每条 AC 必须被某张已注册图的某个任务 `traces.ac_refs` 引用；`ac_deferred[].ac_id` 计入覆盖但不 verified；
  - 只判“里程碑 REQ/AC → 图/任务”这一向，**不判**单图 scope 是否 ⊆ 里程碑 REQ（反向归 REQ-65）。
- `l1_closure(inputs, results) -> findings`：把“该跑哪些证据”和“跑出来的结果”分开；`results` 由 io 层传入。
  - 任务证据：`done_when.evidence` 的每个 id 对应 step 的 `run{cmd,expect_exit}`；
  - AC 证据：`kind=command` 的 `verify{cmd,expect_exit}`；`kind=manual` 只看 manual 记录或 `ac_deferred`；
  - 退出码必须等于 `expect_exit`；缺证据、重复 id、命令为空都算缺口。
  - **红转绿控制（已核实的口径）**：M1 的 6 条证据是任务期的“修前应失败”控制，命令带 `expect_exit != 0`
    （具体是 `expect=1`），修好后现在退 0。规则：若 `actual != expect`、`expect != 0`、`actual == 0`，
    且**本任务里存在同一条命令、`expect_exit == 0` 的另一条证据**（成对的红/绿控制），判
    `red_control_flipped`：不算缺口，但在结果里记 `{expect, actual, pair_id}`。
    没有配对的非零证据仍必须严格相等（`expect=2` 的夹具负例就是这种）。这条是本图对 REQ-56 的
    解释性收窄，必须在 `receipt.md` 与 `docs/closure/M1.json` 的 `evidence[]` 里留痕，不许静默跳过。
- `evidence_digest(entries)`：对排序后的 `{kind, drawing, task, id, cmd, expect_exit, actual_exit, output_sha256}` 取 sha256；不包含时间、路径、随机量。

**D-02 `src/codist/closure.py`（io + CLI）**
- `check --milestone M --root PATH [--json]`：锁外加载 plan/PRD/已注册图纸/manual 记录，锁外跑证据；只判不写。全绿 0，有缺口 2（逐条列出），用法/输入错 3。
- `confirm --milestone M --root PATH [--json]`：先跑同一份判据；有缺口退 2 且不写；全绿才在**锁内** append 一条 `milestone.closed`，payload 恰好 `{milestone_id, evidence_digest}`，actor `{role:"validator", id:"codist.closure"}`。
- 幂等：已存在同 `milestone_id` 且同 digest 的事件 → 退 0、不追加、输出“已收口”；已存在但 digest 不同 → 退 2（同一里程碑只收口一次，事件是冻结事实）。
- 证据命令：`{python}` 替换为 `sys.executable`；cwd=`--root`；env 继承并加 `PYTHONPATH=<root>/src`、`PYTHONIOENCODING=utf-8`；timeout 600s；捕获 stdout/stderr 的 sha256，不把原文写进账本。
- `--json` 输出判据结果、缺口、digest、是否已收口。

**D-03 `docs/closure/M1.json`（confirm 写出的投影，事件是权威）**
- 保留现有 `ac_deferred` 两条（AC-02→M5、AC-61→M3）与 `deferred`（可为空）；
- 写 `status:"closed"`、`at`（事件时间）、`by:"codist.closure"`、`evidence_digest`、`evidence[]`（每条命令与退出码）、`ledger_seq`、`not_an_event:false`；
- 首次运行时，旧文件里的 `ac_deferred`/`deferred` 就是输入；confirm 之后它们原样保留。删掉一条 `ac_deferred` 必须让对应 AC 变未覆盖。

**D-04 `tests/test_milestone_close.py`**
六组变异各拒一次：摘一条 REQ 覆盖、改坏一条 AC 命令、改一条证据退出码、删一条 manual 记录、收口后再升 revision、同证据重复 confirm；加 `ac_deferred` 一组（删记录即未覆盖）；再加两条退出码断言：有缺口 check 退 2 且逐条列出、判据全绿时 check 退 0（哪怕事件还没写）。
用临时 root 或纯函数夹具，不拿本仓 M2 当自己的负例。

**D-05 `tests/test_closure_idempotent.py`**
同一证据连跑两次 confirm：第二次退 0、不追加事件、输出“已收口”；持账本锁时 drawing check 不报 `E_LEDGER_BUSY`。

## 证据（必须自己跑，exit 0）

```powershell
cd <仓库根>; $env:PYTHONPATH="<仓库根>/src"
py -3.12 -m unittest tests.test_milestone_close
py -3.12 -m unittest tests.test_closure_idempotent
py -3.12 -m codist.closure confirm --milestone M1     # 只在 C-01/C-02 全绿后跑一次
py -3.12 -m codist.closure check --milestone M1
py -3.12 -m unittest tests.test_milestone_close       # C-05 缺口面仍在测试内部
```

**顺序**：C-01、C-02 绿了再跑 C-03。C-03 跑完账本会多一条 `milestone.closed`（M1），这是预期的；
不要重复跑出第二条。C-04 在事件存在后必须仍退 0。若 L1 报任何一条证据失败，**停下来**把失败清单写进
`dispatch/DRW-0003/T02/receipt.md` 并用 `propose(fix-only)` 回报，不要改 M1 的图纸、PRD、manual 记录来凑绿。

## 禁止

- 不改 `drawings/**`、`prd/**`、`docs/plan.milestones.json`、`dispatch/M1/manual.jsonl`、`docs/M2-INPUT-GAPS.md`。
- 不在持锁期间跑证据；不让 confirm 跳过判据；不新增错误码。
- 不提交 Git、不 reset/checkout/clean；文件 UTF-8 无 BOM；不写机器绝对路径。

## 收据（`dispatch/DRW-0003/T02/receipt.md`）

文件清单、C-01…C-05 的命令→退出码→关键输出、账本事件数前后、M1 收口后的 `docs/closure/M1.json` 摘要、
`ac_deferred` 是否原样保留、L1 的失败清单（若有）、`propose(continue|fix-only)`。
