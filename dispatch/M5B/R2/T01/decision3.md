# T01 第 2 轮评审：fail（3 p0 / 2 p1 / 2 p2）——继续修

评审：`reviews/DRW-0017.rev1.review.r2.json`。逐条按下面改；RV-06 有督导裁决，照裁决实现。

## p0

**RV-03 账本读不到时也不许降级放行**
- 现状：`Ledger(...).verified_events()` 抛 `LedgerError` → `events=None` → 退回
  `validate(block)`，组件规则与 PRD 校验全跳过（探针：坏 `current.jsonl` 下 `check_file=[]`）。
- 要求：未注册 ARCH 时，账本不可读/不可验 → **block**（`E_ARCH_REQ_UNREADABLE` 或同义码，
  path 点名 ledger），不得退回“无组件规则”的旧路径。已注册版本仍可只读兼容。
- 验收：坏账本 + 未注册 ARCH 的 `check_file` 必报 block；`arch main check` 退 2。

**RV-05 规则必须从真实入口也生效，且不许被命令注释骗过**
- 现状：直接调 `check_steps` 能拒 `expect="maybe"`，但同一 @7 块走真实
  `drawing.check_file`/`validate_machine` 时 `check_steps=[]`；red 的 `expect` 只点名
  `entrypoint:EP-01`，而 `run.cmd='{python} -c "raise SystemExit(2)" # codist.demo run'`
  用注释伪造“调用了边”也被放行。
- 要求：
  1. `check_steps` 的 @7 分支必须由 `run_checks` 传同一个 `version`，真实入口与直接调用
     结论一致（不许两套口径）；
  2. `expect` 点名调用边时只认**真实边**（入口 id / `entrypoint:EP-xx` / wiring 的
     from/to 节点），且该边要在 `architecture` 里存在；命令注释里的文字不算；
  3. green 的 `expect` 必须可定位到本步产物（输出/断言/路径/退出码 token），`maybe` 拒。
- 验收：真实 `check_file(stage='full')` 对这两个反例都 block，并给
  `E_STEP_INTENT /tasks/0/steps/...`；完整 green/red 0 block。

**RV-06 `kind=test` 仍要有真实归宿（按督导裁决）**
- 裁决：REQ-120 最后一句“引用不到任务且文件不存在即拒”意味着 **created 可覆盖尚未存在的
  测试文件**；但一旦文件在工作树里存在，引用的方法必须按 AST 存在（文件存在不能代替方法）。
  `produces kind=test` 的 ref 也必须落在这两种之一：真实存在的 `tests/` 文件，或本图
  `created` 覆盖的路径。
- 要求：保留 created 覆盖（不因文件尚未创建就拒注册）；但若文件存在而方法不存在 → 拒；
  若既无 created 又无文件 → 拒。加两条测试：a) created 覆盖尚不存在文件 → 通过；
  b) 文件存在但方法不存在 → 拒。
- 验收：a/b 两条断言落在 `CreatedCoverage` 或 `DeliverableIndex`，方法名不改 AC 清单里的。

## p1

**RV-08 技术选型边界要收窄，不许误伤本仓命令/标准库**
- 现状：`{python} -m codist.arch_register` 被 `E_TECH_SUBSET` 拒；`--verbose` 因子串
  `verbose` 命中；`concurrent.futures` 被拆成多个 token。
- 要求：
  1. 只判“第三方包/方案”形态：`pip install X`、`import X`/`from X import`、`-m X`（X 非
     `codist.*`）、包名形状（小写字母/数字/`-`/`_`，长度 ≥ 3，排除标准库与 `codist`）；
  2. 标准库白名单（至少 `unittest`/`json`/`pathlib`/`subprocess`/`datetime`/`re`/
     `concurrent`/`futures`/`typing`/`dataclasses`/`argparse`/`os`/`sys`/`hashlib`）与
     `codist.*` 不判；
  3. `--verbose` 这类 CLI 选项不判；dotted 模块按整名匹配，不拆词。
- 验收：`{python} -m codist.arch_register`、`--verbose`、`concurrent.futures` 均 0；
  `pip install requests` / `import requests` / `-m uvicorn` 仍拒（未登记时）。

**RV-12 测试不许靠放宽断言过关**
- `tests/test_artifact_review.py`：恢复“首行必须说明这是评审记录”的原断言强度；只允许为
  `.review.r<n>.md` 文件名扩展正则，不许把首行检查改成“前 5 行”。
- 不许删用例、不许把 block 期望改 warning、不许放宽 `severity` 断言。改回后重跑该文件。

## p2

**RV-11 `StepIntent` c4 必须走真实全链**
- 现状：c4 用 `fake_checkers` 换掉五个检查器再断言 0 finding，不能证明真实 @7 图能注册。
- 要求：构造一张最小但完整的 @7 图（含真实 `confirmation`、pin、dry-run 等必要件），用
  `drawing.check_file(stage='full')` 真实跑，断言 **0 block**（warning 可列出并说明）；
  若确有环境依赖无法离线构造，必须在测试里写明“判不了”的原因，并保留可复跑的 manual 步骤。
- 其余 c6/DeliverableIndex c3/TechSubset c3/c4 已按 r2 改好，不重复。

**RV-13 `W_ARCH_REQ_UNCOVERED` 要进可枚举清单**
- 它是真实 emit 的码：按既有口径登记进 `DRAWING_CODES`（severity=warn）与
  `docs/DRAWING-CODES.md`、`terminal_rows()`/`enumerate_inventory()` 一致；能力基线是否登记
  warning 码按既有规则办（若基线只收 `E_*`，在 docstring 说明并加测试固定该口径）。
- 验收：`test_drawing_codes_have_fix` 全绿；基线/清单与常量逐字一致。

## 交付

- 新码/清单同步仍沿用授权扩围。
- 重跑四条命令；全量 0 失败；receipt 追加“第 2 轮评审处置表”。
- 修完停住等第 3 轮评审；不要 commit。
