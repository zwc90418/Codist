# M6-fix / N1N2N3 收据

回执日期：2026-11-13（Asia/Shanghai）。仓库：`F:\codist`，HEAD `bb87533` + 本轮工作树改动
（未 Git、未注册）。解释器：`py`（Python 3.12）。

## 1 改动文件

新增：

- `src/codist/code_registry.py`：`KNOWN_REJECT_CODES`（9 张既有码表并集，234 个）+
  `is_known_reject_code()`。
- `tests/test_code_registry.py`：N1 两向 + union 守门。

修改（判据/教程/文档）：

- `src/codist/drawing_checks.py`：`check_wiring_negative_codes` 改用
  `is_known_reject_code`；message 改“全仓错误码闭集”。
- `src/codist/drawing_codes.py`：`W_E2E_COVERS_DECLARED` 登记（warn）；两个 wiring 码与
  `E_CREATED_COVERAGE` 的 fix 文案；8.16 分组。
- `src/codist/drawing_selfproof.py`：`e2e_covers_invoke()`（target + 逐字节规范 unittest
  命令）；`judge_e2e_edge()`；普通入口与引用入口共用；covers 出口零命令解析。
  （督导 `steer-1` 的 pytest 两形状已被后续 `steer-3`/`steer-4` 取代，按最新 steer-4
  只支持 unittest。）
- `tests/test_drawing_selfproof.py`、`tests/test_entrypoint_reference.py`：N2 两向 +
  边界（covers 命中/指错/空/前缀边界/产品命令/旧写法/无 `-m`/选项/`--`/引号/第二个目标/
  pytest 参数化节点/多跳）。
- `tests/test_code_capability_trace.py`：冻结摘要随基线更新。
- `tests/test_capability_claim_binding.py`：inventory 354→355（新增 warning 码）。
- `docs/DRAWING-CODES.md`：wiring 码说明、`E_E2E_MISMATCH` 出口、`W_E2E_COVERS_DECLARED`
  行、全仓码说明、AST 边界、执行/覆盖边界。
- `docs/capability-baseline.json`：`code:W_E2E_COVERS_DECLARED`（claimed_by REQ-24），
  total 354→355。
- `skills/codist-flow/SKILL.md`：`@7` 步骤三件套/顺序 + 4 行示例；entrypoint 的 e2e/covers
  3 行示例；`architecture.arch.arch_id`；任务按 `declarations` 写。

修改（督导 steer-2 授权收口 9 条状态红灯）：

- `docs/PROGRESS.md`：`py -m codist.plan --write` 重生成（派生文件）。
- `reviews/REVIEW-DEBT.json`：只加 DRW-0019 rev3 一条（placeholder，owner supervisor，
  target M6，hash 取 REGISTRY 的 `4216a19c…`；due 用校验器要求的 `2026-12-31`）。
- `tests/test_next_stage.py`：从 `collect_facts` + `_ready_task` 派生图号/任务号。
- `tests/test_arch_unblock.py`：历史 r2 `affected` 冻结为记录值（逐键精确比较）。
- `tests/test_review_debt.py`：已注册图纸集合改为从 `known_artifacts` 派生。

未改：`prd/`、`arch/`、`drawings/`、`ledger/`；未改 `dispatch/` 里别轮产物；未 Git、
未注册、未改 `@7` 版本号。

## 2 放宽语义（逐条）

| 判据 | 原来被拒 | 现在放行 | 仍然拒绝 |
|---|---|---|---|
| `negative.error_code` | 码不属于 `DRAWING_CODES`（168） | 码属于全仓 `KNOWN_REJECT_CODES`（234），含 `E_SEGMENT_TAMPERED` / `E_HEAD_MISMATCH` / `E_CAPABILITY` / `E_SRC_*` / `E_MS_*` / `E_USAGE` | 编造码、缺码 |
| `e2e` 签名 | 与 `invoke` 不同签名一律 `E_E2E_MISMATCH` | `e2e.target`（dotted `tests.*`）+ `cmd` 逐字节等于 `{python} -m unittest <target>` + `covers` 命中 invoke 模块 → 放行 + `W_E2E_COVERS_DECLARED` | covers 空/指错/超边界、缺 target、target 含空白/引号/方括号/`::`、cmd 带选项/`--`/第二目标/pytest、产品命令 |
| 教程/文案 | 未教顺序、示例与 schema 冲突 | 文档补齐 | 无行为变化 |

没有收紧任何既有放行路径：N1 只把集合从 168 扩到 234；N2 的同签名分支原样返回，新增的
covers 分支只把“原来报 E”的表达改成“W + 放行”。

## 3 证据命令与退出码

```bat
set PYTHONPATH=src
py -m unittest tests.test_drawing_checks tests.test_drawing_selfproof tests.test_entrypoint_reference tests.test_codes_have_fix -v
```

结果：`Ran 107 tests ... OK`，Python 退出码 **0**（`.m6fix-targeted.log`，命令与下方逐字一致）。

```bat
py -m unittest discover -s tests -t .
```

结果：**2560 tests ... OK，0 failures**（`.m6fix-full-final6.log`）。

```bat
py -m codist.plan --write     :: 已写入 docs\PROGRESS.md, exit 0
py -m codist.plan --check     :: 与派生结果一致, exit 0
py -m codist.review_debt check :: 22 条，未清 22 条, exit 0
py -m codist.drawing check drawings/DRW-0016.md --stage list :: pass, exit 0
py -m codist.drawing check drawings/DRW-0019.md --stage list :: pass, exit 0
```

## 4 9 条状态红灯的收口

| 红灯 | 处置 |
|---|---|
| `docs/PROGRESS.md` 过期（6 条：`test_m5_progress`、`test_cli_exit`、`test_contract_e2e`、`test_install_clean_env` ×2、`test_m5_gates`） | `plan --write` 重生成，`plan --check` exit 0 |
| `test_review_debt` 缺 DRW-0019 | 债务清单加一条；`review_debt check` exit 0（22 条） |
| `test_next_stage` 硬编码 DRW-0016/T01 | 改为从已注册事实派生 `_ready_task` |
| `test_arch_unblock` 用当前 ARCH 重算历史候选 | 冻结历史记录值（整字典精确比较，非子集） |
| `test_review_debt` 固定 17 张图（收口副作用） | 改为与已注册图纸集合精确相等 |

改动前基线（HEAD `bb87533`，未动文件）实测：`.baseline-m6fix.log`，**2530 tests / 9 failures**；
收口后 **2560 tests / 0 failures**。任务书写的“2530 OK”对应
`dispatch/DRW-0016/rev4/verify-sup-full.log`（早于 DRW-0019 注册），与 HEAD 实测不一致；
本轮已按督导 steer-2 把 9 条红灯收口，而不是留给下一轮。

## 5 自评审

命令（10 轮，原文与输出同目录）：

```bat
Get-Content dispatch\M6-fix\N1N2N3\review-task-r1.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch\M6-fix\N1N2N3\codex-r1.md -
```

| 轮 | P0 | P1 | P2 | 处置 |
|---|---|---|---|---|
| r1 | 0 | 1（N2 未验 `-m`） | 2（N1 漏 sources/milestones；N2 边界测试） | 修 |
| r2 | 0 | 1（信息模式空证据） | 0 | 修（后按 steer-1 改白名单） |
| r3 | 0 | 1（`--fixtures`/`--setup-*`/`--he`/`-vh`） | 0 | 按 steer-1 删逐个补洞 |
| r4 | 0 | 1（pytest `-V`） | 1（`-khttp`/`--`/`--trace-config` 误伤） | 按 steer-1 改 minimal 白名单 |
| r5 | 0 | 0 | 1（长选项跨运行器 `unittest --ver/--c`） | 白名单后消失 |
| r6 | 0 | 1（pytest 别名） | 0 | 按 steer-1 改 minimal 白名单 |
| r7 | 0 | 1（引号 `pytest "--help"`） | 2（`[...]` 先剥后计数；交付记录不一致） | 修：raw split、拒绝引号、不剥方括号；报告重写 |
| r8 | 0 | 1（pytest `@args.txt`） | 1（证据计数不一致） | 修：拒绝 `@` 目标；按实际日志校正 |
| r9 | 0 | 0 | 0（可收口，旧“minimal 两形状”；指出 report 日志名未同步） | 按督导 steer-3/steer-4 改 target + 逐字节；report 同步 |
| r10 | 0 | 0 | 1（定向日志串用旧实现） | 用官方命令重跑覆盖 `.m6fix-targeted.log`；计数按日志写 107 |

最终 P0=0 / P1=0 / P2=0（r10 的 P2 已按日志原文修正；随后无代码改动）。静态无法证明的边界（配置、插件、加载逻辑、全跳过、真实
模块覆盖关系）已写进 `docs/DRAWING-CODES.md`：门禁只校验 target + 逐字节 unittest 命令形状，
收口必须核对实际执行记录，不能只凭退出码 0。

## 6 明确声明

- **没碰** `prd/`、`arch/`、`drawings/`、`ledger/`。
- **reviews/ 只在督导 steer-2 授权下**给 `REVIEW-DEBT.json` 加了 DRW-0019 一条，未动其它 21 条。
- **没 Git**、**没注册**、**没写账本**。
- **没改 @7 版本号**：`codist/drawing@7` 仍是 7，没有 `@8`。
- 全量已达到 **2560 tests / 0 failures**。
