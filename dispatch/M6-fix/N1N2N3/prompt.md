# M6 判据修复轮（fix-only，工具 + 教程）：把 RUN7 暴露的三处判据落点改对

你是本仓施工 worker。这一轮**只改工具判据与教程/文档**，不写实现、不碰 PRD/图纸/账本/Git。
背景：RUN7 冷启动实验（`dispatch/RUN7/verdict.md`）证明上一轮 @7 证据判据方向对、两处落点错：

- **N1（P1）**：`negative.error_code` 只认 `DRAWING_CODES` 闭集，而账本码在 `ledger_codes.py`
  里 → 账本类负例只能统一填 `E_FIELD_MISSING`，判据从"真实返回码"退化成"闭集允许"。
- **N2（P1）**：`e2e` 命令必须与 `invoke` **字符串同签名**（`drawing_selfproof.py:1839` 与
  引用入口分支 `:1751`），加上「red 必须是 unittest」，真实 CLI 入口无法表达 → RUN7 的 13 个
  入口全退化成 `-m unittest tests.test_contract_*`。
- **N3（P2）**：教程没教「`intent` / `done_when` / `consumes` 必须先于 `produce`」，
  RUN7 首轮因此吃 39 条结构码（`E_STEP_CONSUMES_BEFORE_PRODUCE 26`、`E_STEP_INTENT 6`、
  `E_DONE_WHEN_NO_FAIL 7`）。

## 硬约束（违反任一条本轮作废）

1. **只做放宽（permissive），不改版本号**：所有改动必须是"原来被拒的表达现在放行"，不许让任何
   现在已经通过的图纸开始失败。`@7` 版本号保持 7，不做 `@8`；需要收紧的事只写进文档"将来 @8 再做"。
2. 不碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`（除非是 `src/`/`tests/`/`docs/`/`skills/`
   之外的证据文件）、不改 `dispatch/` 里别轮的产物、不 Git、不注册。
3. 每个行为改动都要有**两向测试**：放宽后的表达通过 + 旧的坏表达仍被拒。
4. 现有全量套件必须仍全绿（当前基线 2530 tests OK）。

## 任务 N1：负例码闭集改为全仓错误码

- 新增 `src/codist/code_registry.py`：`KNOWN_REJECT_CODES: frozenset[str]`，由**既有**码表拼成
  （`codist.codes.CODES` + `codist.drawing_codes.DRAWING_CODES` + `codist.ledger_codes.LEDGER_CODES`
  + `closure.py` 里那份闭集元组；不要新增码、不要手写重复清单）。再给一个
  `is_known_reject_code(code) -> bool`。注意 import 环：别让 `code_registry` 反向依赖
  `drawing_checks`。
- `src/codist/drawing_checks.py:1624` 的 `elif code.strip() not in DRAWING_CODES:` 改为用
  `code_registry.is_known_reject_code(...)`；`E_WIRING_NEGATIVE_CODE_UNKNOWN` 的 message 与
  `drawing_codes.py` 里同码的 `fix` 文案同步改成「全仓错误码闭集（drawing / prd / ledger / closure）」。
- 测试：新文件或既有测试里加三条——① `E_SEGMENT_TAMPERED` 作为 wiring negative 的
  `error_code` 通过；② `E_HEAD_MISMATCH`、`E_CAPABILITY` 同样通过；③ 编造的码
  （如 `E_NOT_A_REAL_CODE`）仍报 `E_WIRING_NEGATIVE_CODE_UNKNOWN`。
  再加一条守门测试：`KNOWN_REJECT_CODES` 的规模 ≥ 三个来源各自规模之和的下界（防止某天
  有人把 union 写回单表）。
- 文档：`docs/DRAWING-CODES.md` 里该码的说明同步；写一句「允许集合 = 全仓错误码，不再只限图纸码」。

## 任务 N2：给 e2e 一条显式的「同一条边」出口

现状：`drawing_selfproof.py` 两处 `E_E2E_MISMATCH` 要求 `command_key(e2e.cmd) == command_key(invoke)`。
实现（**additive，不改 schema 版本**，`entrypoints[].e2e` 是自由对象，`e2e_ok` 只要求 `cmd` +
`expect_exit`）：

1. 允许 `e2e: {"cmd": "<测试命令>", "expect_exit": 0, "covers": "<模块或入口点>"}`：
   当 `e2e.cmd` 与 `invoke` 命令签名不同时，**若**同时满足下列三条则放行并给一条
   `W_E2E_COVERS_DECLARED`（warning，不是 block）：
   - `e2e.covers` 非空字符串；
   - `e2e.cmd` 是测试命令（`-m unittest` 或 `-m pytest`，用已有的命令解析/`command_key` 工具判，
     不要正则糊）；
   - `covers` 指向 **invoke 命令真正指向的模块**：把 `invoke`（`{python} -m codist.ledger rotate`
     这类）解析出模块名 `codist.ledger`，`covers` 必须等于它或以它加 `.` 开头
     （`codist.ledger`、`codist.ledger.rotate` 都算命中；`codist.doctor` 不算）。
2. 不满足上述任一条，仍报 `E_E2E_MISMATCH`，message 里写清出口：**要么与 invoke 同签名，
   要么用 `e2e.covers` 声明这条测试证明的是哪个模块，且 e2e 必须是测试命令**。
3. 两处（普通入口 + 引用入口）都要改，语义一致；`covers` 只在需要时才要求，旧图不受影响。
4. 测试（`tests/test_drawing_selfproof.py`、`tests/test_entrypoint_reference.py`）：
   - invoke=`{python} -m codist.ledger rotate` + e2e=`{python} -m unittest tests.test_ledger_rotate`
     + `covers="codist.ledger"` → 通过且出现 `W_E2E_COVERS_DECLARED`；
   - 同样的 e2e 但 `covers="codist.doctor"` → 仍 `E_E2E_MISMATCH`；
   - e2e 是产品命令（非测试）且与 invoke 不同 + 有 covers → 仍 `E_E2E_MISMATCH`；
   - 不带 `covers` 的旧写法行为字节不变（同签名过、不同签名拒）。
5. `docs/DRAWING-CODES.md` 给 `E_E2E_MISMATCH` 补出口说明；`skills/codist-flow/SKILL.md` 的
   entrypoint 小节加 3 行示例。

## 任务 N3：教程补「步骤三件套与顺序」

`skills/codist-flow/SKILL.md` 的 `@7` 步骤小节加一小段（≤12 行，带一个 4 行示例）：

- 每步必须有 `intent`（`red`|`green`）、`done_when`、`consumes`（可为空数组）；
- `consumes` 只能引用**更早**的步骤/task 已 `produce` 的产物（同任务内按步骤顺序、跨任务按
  `prerequisites` 顺序），否则 `E_STEP_CONSUMES_BEFORE_PRODUCE`；
- red 步必须 `-m unittest` 且断言"预期失败的那条"，green 步证明它转绿；
- 一句话点明：先写 `do`/`done_when` 再排 `consumes`，不要边写边凑。

## 顺手修两条 P2 文案（只改文档，不改行为）

- `SKILL.md:136` 的 `arch.id` 示例改成 `architecture.arch.arch_id`；`SKILL.md:251` 要求任务
  `scope.modules`/`scope.path_prefix`，而 schema 的任务闭集不允许——改成按 `declarations` 写，
  并说明这是 schema 的既定闭集。
- `docs/DRAWING-CODES.md` 与 `drawing_codes.py:476` 的 AST 说明补一句：**已 `created` 声明但
  尚未创建的文件**留到实现阶段验方法（与 `drawing_checks.py:1132` 的既有实现一致）。

## 证据（命令 + 退出码写进 receipt.md）

```bat
set PYTHONPATH=src
py -m unittest tests.test_drawing_checks tests.test_drawing_selfproof tests.test_entrypoint_reference tests.test_codes_have_fix -v
py -m unittest discover -s tests -t .
py -m codist.drawing check drawings/DRW-0016.md --stage list
py -m codist.drawing check drawings/DRW-0019.md --stage list
```

最后两条必须仍然 `pass`（放宽不许让既有图变红）。全量必须与基线一致（2530 tests，0 失败）。

## 自评审（两轮）

题目写 `dispatch/M6-fix/$(本轮)/review-task-r1.md`（目录自建），只读、不跑测试套件：

```bat
Get-Content <review-task> -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o <codex-r1.md> -
```

题目：① 三处改动是否**严格放宽**、有没有让旧行为变严或悄悄改语义；② N1 的 union 是否真的来自
既有码表、有没有漏表；③ N2 的 `covers` 出口是否可被"写个 covers 就过"绕过（重点）；
④ 测试是否两向、有没有只测happy path。P0/P1/P2 修完再复审一轮。

## 回执

写 `dispatch/M6-fix/N1N2N3/report.md`（第一行 `STATUS: done`）+ `receipt.md`：改了哪些文件、
每条改动的语义（放宽了什么）、两向测试结果、全量套件结果、自评审轮次与最终 P0/P1/P2 计数、
明确"没碰 prd/drawings/ledger/Git、没改 @7 版本号"。
