STATUS: done

# M6-fix / N1N2N3 报告：三处判据落点 + 9 条状态红灯收口

## 0 结论

- **N1**：`negative.error_code` 的允许集合从 `DRAWING_CODES`（168 个）扩到全仓错误码
  `KNOWN_REJECT_CODES`（234 个，9 张既有码表的并集）。账本 / PRD / sources / milestones /
  收口码现在能作为负例绑定；编造码、缺码仍拒。
- **N2**：`e2e` 与 `invoke` 不同签名时，只认一种 covers 形状：`e2e.target` 是
  `tests.x[.Case[.method]]`、`e2e.cmd.strip()` **逐字节等于** `{python} -m unittest <target>`、
  `e2e.covers` 命中 invoke 模块 → 放行并给 `W_E2E_COVERS_DECLARED`（warn）；其余
  （含 pytest/选项/引号/方括号）仍 `E_E2E_MISMATCH`。不做任何命令解析。
- **N3**：`skills/codist-flow/SKILL.md` 补步骤三件套/顺序与 4 行示例、entrypoint 的
  `covers` 3 行示例；顺手修 `architecture.arch.arch_id` 与任务 `declarations` 两条 P2 文案。
- **9 条状态红灯已收口**（督导 steer-2 明确授权）：`docs/PROGRESS.md` 重生成、
  `reviews/REVIEW-DEBT.json` 只加 DRW-0019 一条、`test_next_stage` 改为从已注册事实派生、
  `test_arch_unblock` 历史记录冻结、`test_review_debt` 改为按已注册图纸派生。全量
  **2560 tests OK / 0 failures**。
- **版本**：`@7` 未改（没有 `@8`）。所有行为改动都是“原来被拒 → 现在放行”，没有让任何
  原来通过的图纸开始失败（两张既有图 `--stage list` 仍 `pass`）。
- **边界**：`prd/`、`arch/`、`drawings/`、`ledger/` 未碰；`reviews/REVIEW-DEBT.json` 只在
  steer-2 授权下加 DRW-0019 一条，未动其它 21 条；未 Git、未注册；未改 `dispatch/` 别轮产物。

## 1 N1：全仓错误码

| 文件 | 改动 | 语义 |
|---|---|---|
| `src/codist/code_registry.py`（新） | `KNOWN_REJECT_CODES` = `codes.CODES` ∪ `DRAWING_CODES` ∪ `OTHER_CODES` ∪ `LEDGER_CODES` ∪ `closure.InputError.ALLOWED` ∪ `sources_model.SOURCE_CODES` ∪ `milestones.CODES` ∪ `prd_consistency.LEDGER_CODES` ∪ `scope_drift.SCOPE_CODES`；`is_known_reject_code()` | 只并既有表，不新增码、不手写重复清单；`ENVELOPE_CODES` 是 `OTHER_CODES` 子集，`BLOCKED_CODES` 是状态阻塞码，故不单列 |
| `src/codist/drawing_checks.py` | `code.strip() not in DRAWING_CODES` → `not is_known_reject_code(code.strip())`；message 改“全仓错误码闭集（drawing / prd / ledger / closure）” | 原来被拒的账本/PRD/sources/milestones 码现在通过 |
| `src/codist/drawing_codes.py` | 同步 `E_WIRING_NO_NEGATIVE_CODE` / `E_WIRING_NEGATIVE_CODE_UNKNOWN` fix 文案 | 文案与实现一致 |
| `docs/DRAWING-CODES.md` | 8.22 写“允许集合 = 全仓错误码，不再只限图纸码”；两个码行同步 | 文档投影 |

两向测试（`tests/test_code_registry.py`）：

- 放宽侧：`E_SEGMENT_TAMPERED`、`E_HEAD_MISMATCH`、`E_CAPABILITY`、`E_REQ_EMPTY`、
  `E_LEDGER_MISSING`、`E_SRC_NO_DISPOSITION`、`E_MS_EMPTY`、`E_USAGE` 作为 wiring
  `negative.error_code` 全部通过。
- 仍拒侧：`E_NOT_A_REAL_CODE` → `E_WIRING_NEGATIVE_CODE_UNKNOWN`；缺 `error_code` →
  `E_WIRING_NO_NEGATIVE_CODE`。
- 守门：逐表断言每张既有码表 ⊆ `KNOWN_REJECT_CODES`；规模 ≥ 四张主表并集的下界且严格
  大于 `len(DRAWING_CODES)`（防止 union 退回单表）。

## 2 N2：`e2e.covers` 出口（督导 steer-4：字符串相等、零命令解析）

> 决策痕迹：`steer-1.md` 曾要求“unittest + pytest 两种白名单形状”，但同一目录后续的
> `steer-3.md` / `steer-4.md` 已把它进一步收窄为“只支持 unittest + target + 逐字节规范
> 命令、删掉 pytest 分支与所有解析”。本轮以**最新的 steer-4** 为准；steer-1 的 pytest
> 形状不再实现。

`src/codist/drawing_selfproof.py`：

- `e2e_covers_invoke()` 只判四条：
  1. `e2e.covers` 非空，且等于 invoke 模块或以“模块.”开头；
  2. `e2e.target` 形如 `tests.x[.Case[.method]]`（只允许字母、数字、下划线、点；
     不许空白/引号/方括号/`::`/`-` 开头）；
  3. `e2e.cmd.strip()` **逐字节等于** `{python} -m unittest <target>`；
  4. 运行器只支持 unittest（covers 出口不承诺支持其它 runner）。
- **没有** `split()` / `_OPTIONAL_SEGMENT` / 方括号/引号处理 / pytest 分支 / 选项表；
  `grep -n pytest src/codist/drawing_selfproof.py` = 0。`-v`、`--help`、`-V`、`--`、
  `@文件`、引号、方括号、第二个 token、pytest 命令全部因“与规范命令不相等”被拒。
- `judge_e2e_edge()` 的同签名分支原样返回（旧行为不变）；不同签名且不满足 covers →
  `E_E2E_MISMATCH`，message 写清“同签名”或“target + 逐字节 unittest 命令”两条出路。
- 普通入口与引用入口（比链上最终 invoke）共用同一函数。

码表/文档：`drawing_codes.py` 新增 `W_E2E_COVERS_DECLARED`（8.16，owner DRW-0005，
severity=warn）；`docs/DRAWING-CODES.md` 加行并给 `E_E2E_MISMATCH` 补出口（target +
逐字节规范命令、只支持 unittest、不保证运行时执行）；`docs/capability-baseline.json`
加 `code:W_E2E_COVERS_DECLARED`（claimed_by REQ-24），`tests/test_code_capability_trace.py`
更新冻结摘要，inventory 354→355。

两向测试（`tests/test_drawing_selfproof.py`、`tests/test_entrypoint_reference.py`）：

- 放宽侧：ledger invoke + `target="tests.test_ledger_rotate[.Case[.method]]"` +
  `cmd="{python} -m unittest <target>"` + `covers="codist.ledger"` →
  `W_E2E_COVERS_DECLARED`（普通入口 + 引用入口 + 多跳最终 invoke）。
- 仍拒侧：wrong/prefix/空 covers、缺 target、target 带空格/引号/方括号/`::`/`-` 开头、
  cmd 带 `-v`/`--`/`--help`/`-V`/`[--help]`/第二个目标/pytest（`-m pytest ...`，含
  `@args.txt`）、产品命令 → `E_E2E_MISMATCH`。
- 旧写法：同签名过、不同签名拒，不带 covers 时行为不变。

## 3 N3 与两条 P2 文案

- `skills/codist-flow/SKILL.md`：`@7` 步骤小节加“先排步骤三件套，再写产物顺序”一段
  （`do`/`intent`/`expect`、任务级 `done_when`、`consumes` 只能引用更早产物、red/green
  分工，≤12 行）+ 4 行 JSON 示例；entrypoint 小节加 3 行 `e2e.covers` 示例（写明
  `target` + 逐字节 `{python} -m unittest <target>`、只支持 unittest）；`architecture.arch`
  pin 改成 `{"arch_id": ...}`；
  任务级改为按 `declarations` 写并说明 schema 的任务闭集里没有 `scope`。
- `docs/DRAWING-CODES.md` 与 `drawing_codes.py` 的 `E_CREATED_COVERAGE`：补“已 created
  声明但尚未创建的文件留到实现阶段验方法（与既有实现一致）”。

## 4 9 条状态红灯的收口（督导 steer-2 授权）

| 项 | 处置 |
|---|---|
| `docs/PROGRESS.md` 过期（6 条失败：`test_m5_progress`、`test_cli_exit`、`test_contract_e2e`、`test_install_clean_env` ×2、`test_m5_gates`） | 跑 `py -m codist.plan --write` 重生成；`plan --check` exit 0 |
| `reviews/REVIEW-DEBT.json` 缺 DRW-0019（1 条） | 只加一条：rev3、hash `4216a19c…`（取自 `drawings/REGISTRY.json`）、status=placeholder、owner=supervisor、target_milestone=M6、reason=“DRW-0019 自评审 3 轮，无独立正式评审（占位）”；`review_debt check` exit 0（22 条）。**due 用校验器要求的 `2026-12-31`**（steer 写“M6 收口前”，但 `E_REVIEW_DEBT_SHAPE` 只接受 `YYYY-MM-DD`） |
| `tests/test_next_stage.py` 硬编码 DRW-0016/T01（1 条） | 改为 `next_model._ready_task(collect_facts(ROOT))` 派生 `drawing_id/task_id`，不再写死图号 |
| `tests/test_arch_unblock.py` 用当前 ARCH 重算历史候选（1 条） | 冻结 r2 记录 `affected` 的逐键值并在注释写明“历史记录不随上游升版重算”；整字典精确比较，未改成子集 |
| `tests/test_review_debt.py` 固定 17 张图（收口副作用） | 改为与 `review_debt.known_artifacts(ROOT)["drawing"]` 集合精确相等 |

### 漂移收口（steer-2 四条 + r6 计数）

四条已按顺序做完并留证：

1. `py -m codist.plan --write` → `已写入 docs\PROGRESS.md`；随后 `py -m codist.plan --check`
   → `docs\PROGRESS.md 与派生结果一致`，exit 0。
2. `reviews/REVIEW-DEBT.json` 只追加 DRW-0019 rev3（hash `4216a19c…` 取自
   `drawings/REGISTRY.json`，status=placeholder，owner=supervisor，target_milestone=M6，
   reason 为“DRW-0019 自评审 3 轮，无独立正式评审（占位）”）；`py -m codist.review_debt check`
   → `评审债务清单可用：22 条，未清 22 条`，exit 0。**due 必须用 `2026-12-31`**：
   `E_REVIEW_DEBT_SHAPE` 只接受 `YYYY-MM-DD`，“M6 收口前”会被形状校验拒绝。
3. `tests/test_next_stage.py` 已改为 `next_model._ready_task(collect_facts(ROOT))` 派生
   `drawing_id/task_id`；没有把字面量换成 DRW-0019/T01。
4. `tests/test_arch_unblock.py` 采用 steer-2 允许的第二种做法：把 r2 记录的 `affected`
   冻结为记录值，整字典精确比较，并在注释写明“历史记录不随上游升版重算”；未改成子集。

结果：全量从改动前 `2530 tests / 9 failures`（`.baseline-m6fix.log`）变为
`2560 tests / 0 failures`（`.m6fix-full-final6.log`）。

**r6 计数**：`codex-r6.md` 已落盘（2026-11-13 20:21，3636 bytes），原结论为
**P0=0 / P1=1 / P2=0**；P1 是 pytest 别名（`--collectonly` 等）。随后按督导
steer-3/steer-4 删除 pytest 分支、改为 target + 逐字节 unittest 命令，r10 复审为
**P0=0 / P1=0 / P2=0**（其唯一 P2 是定向日志串用旧实现，已重跑覆盖并改准计数）。

## 5 证据命令与结果

```bat
set PYTHONPATH=src
py -m unittest tests.test_drawing_checks tests.test_drawing_selfproof tests.test_entrypoint_reference tests.test_codes_have_fix -v
:: Ran 107 tests ... OK, exit 0
```

```bat
py -m unittest discover -s tests -t .
:: Ran 2560 tests ... OK（0 failures）
```

```bat
py -m codist.drawing check drawings/DRW-0016.md --stage list   :: pass, exit 0
py -m codist.drawing check drawings/DRW-0019.md --stage list   :: pass, exit 0
py -m codist.plan --check                                      :: 一致, exit 0
py -m codist.review_debt check                                 :: 22 条, exit 0
```

日志：`.m6fix-targeted.log`、`.m6fix-full-final6.log`；基线对照 `.baseline-m6fix.log`
（改动前 HEAD `bb87533` 为 2530 tests / 9 failures）。

## 6 自评审（10 轮）

每轮题目 `review-task-r*.md`、原文 `codex-r*.md`（同目录）。命令：

```bat
Get-Content dispatch\M6-fix\N1N2N3\review-task-r1.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch\M6-fix\N1N2N3\codex-r1.md -
```

| 轮 | 结论 | 处置 |
|---|---|---|
| r1 | P1×1（N2 未验 `-m`）+ P2×2（N1 漏 sources/milestones；N2 边界测试） | 修 |
| r2 | P1×1（`--help/--version/--collect-only` 空证据） | 修（后按 steer-1 改白名单） |
| r3 | P1×1（`--fixtures/--setup-*`、`--he`、`-vh`） | 修（后按 steer-1 删除逐个补洞） |
| r4 | P1×1（pytest `-V`）+ P2×1（`-khttp`/`--`/`--trace-config` 误伤） | 按 steer-1 改 minimal 白名单 |
| r5 | P2×1（长选项跨运行器 `unittest --ver/--c`） | 白名单后消失 |
| r6 | P1×1（pytest 别名 `--collectonly/--setupplan/--setuponly`） | 按 steer-1 改 minimal 白名单 |
| r7 | P1×1（引号目标 `pytest "--help"`）+ P2×2（`[...]` 先剥后计数；report/receipt 未同步） | 修：raw split、拒绝引号、不剥方括号；报告重写 |
| r8 | P1×1（pytest `@args.txt` 参数文件）+ P2×1（证据计数不一致） | 修：拒绝 `@` 目标；按实际日志校正 |
| r9 | 可收口（P0/P1/P2=0，旧“minimal 两形状”）；指出 report 日志名未同步 | 随即按督导 steer-3/steer-4 改成 target + 逐字节；report 同步 |
| r10 | 代码可收口（P0=0/P1=0），P2×1（定向日志串用旧 107 条实现） | 用官方定向命令重跑并覆盖 `.m6fix-targeted.log`；计数按日志写 107 |

最终：P0=0 / P1=0 / P2=0（r10 的 P2 已按日志原文修正；随后无代码改动）。静态无法
证明的边界见 §7。

## 7 残留项（执行验收边界，不再加判据）

`covers` 门禁只校验**受支持的 target + 逐字节 unittest 命令形状**；配置、插件、加载逻辑、用例被
`skip`/全跳过、以及“测试内容是否真的覆盖了 covers 指向的模块”无法由静态判据证明。
收口必须核对实际执行记录，确认目标用例真的执行，不能只凭退出码 0、收集数量或“全跳过”
结果验收；模块覆盖关系仍需评审确认。该边界已写进 `docs/DRAWING-CODES.md` 的
`E_E2E_MISMATCH` 说明。

## 8 明确声明

- 没碰 `prd/`、`arch/`、`drawings/`、`ledger/`；未改 `dispatch/` 里别轮产物。
- `reviews/REVIEW-DEBT.json` 在督导 steer-2 授权下只加 DRW-0019 一条，未动其它 21 条。
- 没 Git、没注册、没写账本、没改 schema 版本；`@7` 仍是 7。
- `docs/PROGRESS.md` 是派生文件，按 steer-2 授权重生成。

最终：r9 复审 P0/P1/P2 = 0/0/0，可收口。
