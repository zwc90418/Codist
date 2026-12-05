# DRW-0019 / T03 施工收据（D-11）

- 图纸：`drawings/DRW-0019.md` **rev4**（`6ad86773…`，账本 seq240），任务 `T03`
- 认领：AC-40 / AC-41 / AC-42 / AC-43 / AC-46 / AC-47 / AC-48（REQ-29 / REQ-30 / REQ-31 / REQ-33）
- 派工 prompt：`dispatch/DRW-0019/T03/prompt.md`；派工基线：`run/baseline.md`
- 证据目录：`dispatch/DRW-0019/T03/run/`；哈希清单：`run/gates.log`
  （`gates.log` 全部行由 `run/run_gates.py`（15 条 §七）与 `run/run_steps.py`（12 条步骤）
  追加，`out=` + `sha256=` 对应当前文件；评审各轮修复前的日志留在
  `run/gates.pre-r{1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16}-fix.log`，不改写、不删除）
- 评审：r1 0/4/2 → r2 0/3/0 → r3 0/2/1 → r4 0/2/0 → r5 0/2/0 → r6 0/2/2 → r7 0/2/2 → r8 0/3/2 → r9 0/3/2 → r10 0/5/1 → r11 0/3/1 → r12 0/1/0 → r13 0/0/1 → r14 0/1/0 → r15 0/1/0 → **r16 0/0/0 pass**（r2 起把红色探针的裁决转为 P3）

## 1. 改动 → 位置 → 依据

| # | 改动 | 位置 | 依据 |
|---|---|---|---|
| 1 | 规则块四态 `OK / STALE / DRIFT / MISSING`：版本 + digest + 正文完整性；行尾规范化只用于判定，写回保留原行尾 | `src/codist/doctor.py:67`、`:80`、`:96`、`:101`、`:222` | REQ-29 / AC-41；D-02 |
| 2 | 四种候选检测；零候选/多候选判断不了时返回 `None` + 问人理由，**不默认 AGENTS.md**；多候选里任一读不到也阻塞（codex r2/r4） | `src/codist/doctor.py:46`、`:136`、`:145`、`:157` | AC-46；D-02 |
| 3 | 注入：按标记原地替换 / 尾部追加；严格 UTF-8 读（读不到/坏编码拒写，codex r1）；首次接入未确认阻塞 `BLOCK_CONFIRM_REQUIRED`；重复块拒绝 | `src/codist/doctor.py:71`、`:114`、`:311` | AC-40 / AC-46；REQ-29 的“未确认阻塞开工” |
| 4 | `doctor` 命令面：`--rules` / `--confirmed` / `--skills` / `--root`（两个新动作互斥） | `src/codist/doctor.py:1159`、`:1185`、`:1204` | REQ-30/31/29；EP-07 |
| 5 | `codist.rules` 薄 CLI（`check`）：只做参数与退出码，判定全部委托 `doctor#rules_check` | `src/codist/rules.py:39`、`:50` | AC-41；EP-05；D-01 |
| 6 | skill 清单与形状：五片 + 一片路由、每片 ≤200 行 / 路由 ≤50 行、一次只加载一片、无内联契约正文 | `src/codist/doctor.py:382`、`:389`、`:390`、`:391`、`:394`、`:963`、`:973` | REQ-30 / AC-47；D-02 |
| 7 | skill→工具漂移：**用真实 argparse 判**——把目标 CLI 的 `main(argv)` 跑到 `parse_args` 截获 parser，再用它 `parse_known_args` 判 skill 的 argv（r8 后重写：不再自己重写 argparse 语义） | `src/codist/doctor.py:437`、`:491`、`:540`、`:561`、`:587`、`:618` | REQ-31 / AC-48；D-05 的 `SkillDrift` |
| 8 | `plan --check`：BOM/非法编码 `E_DOC_BOM`、代码围栏拒绝、派生结果**逐字节**比对；编码检查先于输入校验；`--stdout` 写原始字节（codex r1 P2） | `src/codist/plan.py:26`、`:41`、`:72`、`:102`、`:147` | REQ-33 / AC-42 / AC-43；W-07 |
| 9 | 规则注入测试：`RuleBlock`（13 条）、`RuleCheck`（9 条）、`UnconfirmedProbe`（3 条） | `tests/test_rules_injection.py:66`、`:214`、`:315` | AC-40/41/46；D-04 |
| 10 | skill 测试：`SkillInventory`（10 条）、`SkillDrift`（50 条） | `tests/test_skills_inventory.py:34`、`:101` | AC-47 机器半 + AC-48 拒绝面；D-05 |
| 11 | 报告测试：`ProgressReport`、`ReportShape`、`StaleReport`、`CodeFenceProbe` | `tests/test_plan_report.py:100`、`:159`、`:190`、`:225` | AC-42/43；D-06 |
| 12 | 三组夹具：rules 五组、plan 三组、skills 四组；生成脚本可复跑 | `tests/fixtures/rules/`、`tests/fixtures/plan/`、`tests/fixtures/skills/`；`run/make_fixtures.py` | D-07/D-08/D-09 |
| 13 | red 探针（先真实调用再按 `expect_exit=1` 失败）与包初始化 | `tests/doctor/rules_check.py:25`、`tests/doctor/skills_check.py:24`、`tests/plan/check.py:26`、`tests/doctor/__init__.py`、`tests/plan/__init__.py` | D-13/D-14；图 T03 step 1/5/10 |
| 14 | 五片 skill + router：新建 requirements / prd / review / supervisor / router；`codist-drawing` 重写（去掉字段表、JSON 示例、`kind` 枚举，指向契约文档与校验器） | `skills/codist-*/SKILL.md`（行数见 §6） | REQ-30 / AC-47；D-12；codex r1 P2 |
| 15 | 人工 AC 骨架：四条 `status=open`、`by`/`at`/`evidence` 留空 | `dispatch/M6/manual.jsonl` | D-10；图 §7 |
| 16 | 能力表**追加** 7 条（`codist.rules` 3 + `doctor` 新开关 4），旧条目逐字未改 | `docs/capability-baseline.json:2518`、`:2525`、`:2532`、`:2539`、`:2546`、`:2553`、`:2560`、`:2568` | §4 例外 1；AC-40/41/48 |
| 17 | 冻结摘要显式更新；清单计数 359 → 366（只改计数） | `tests/test_code_capability_trace.py:44`；`tests/test_capability_claim_binding.py:36`、`:51`、`:52` | 能力表与枚举逐条相等 |

## 2. T03 的 12 条步骤证据（命令逐字取自图纸）

| 步骤 | 命令 | exit | 证据 |
|---|---|---|---|
| C-01 red | `py -m unittest tests.doctor.rules_check.Probe.test_c1_stale_version` | **1** | `run/C-01.out`；末行 `AssertionError: test_c1_stale_version 期待 doctor#rules_check 报过期…` |
| C-02 green | `py -m unittest tests.test_rules_injection.RuleCheck` | 0 | `run/C-02.out`：9 tests OK |
| C-03 green | `py -m codist.rules check` | 0 | `run/C-03.out`：`规则块状态: MISSING`（本仓 AGENTS.md 尚无规则块，见 §4） |
| C-04 green | `py -m unittest tests.test_rules_injection.RuleBlock` | 0 | `run/C-04.out`：13 tests OK |
| C-05 red | `py -m unittest tests.plan.check.Probe.test_c1_byte_equal` | **1** | `run/C-05.out`；末行 `AssertionError: test_c1_byte_equal 期待 plan#check 的复算结果与文件一致…` |
| C-06 green | `py -m unittest tests.test_plan_report.ProgressReport` | 0 | `run/C-06.out`：7 tests OK |
| C-07 green | `py -m codist.plan --check` | 0 | `run/C-07.out`：`docs\PROGRESS.md 与派生结果一致` |
| C-08 green | `py -m unittest tests.test_plan_report.StaleReport` | 0 | `run/C-08.out`：4 tests OK |
| C-09 green | `py -m unittest tests.test_plan_report.ReportShape` | 0 | `run/C-09.out`：5 tests OK |
| C-10 red | `py -m unittest tests.doctor.skills_check.Probe.test_c1_skill_drift` | **1** | `run/C-10.out`；末行 `AssertionError: test_c1_skill_drift 期待 … 报 SKILL_DRIFT 并阻塞，AC-48` |
| C-11 green | `py -m unittest tests.test_skills_inventory` | 0 | `run/C-11.out`：60 tests OK |
| C-12 green | `py -m codist.doctor --skills` | 0 | `run/C-12.out`：五片 + 路由清单、`命令核对：31 条 … 全部被工具支持` |

> **red 探针的合同**（T01 r2 已接受的同一写法）：图里 C-01 / C-05 / C-10 的 `run.expect_exit`
> 是 **1**，`expect` 要求 `AssertionError` 点名该次判定。三个探针都先真实调用被测函数并做
> 实质断言（STALE 判定、逐字节复算、SKILL_DRIFT 判定），末尾按图纸写死的 red 收据失败；
> 文件名 `rules_check.py` / `check.py`（在 `tests/doctor/`、`tests/plan/`）不匹配 `test*.py`，
> 不进默认 discover。**它不是“实现前真实失败的证明”**：实现后这三条命令只可能靠固定收据退出 1；
> 实现正确性由 C-02 / C-06 / C-11 的 green 证据承担。该冲突已写进 `propose.md`（propose(continue)），
> codex r2 起按 P3 记录（裁决 A）。

## 3. 六条活证据（EP-05 / EP-06 / EP-07 与 W-06 / W-07 / W-08）

| 编号 | 命令 | exit | stderr 首行 | 证据 |
|---|---|---|---|---|
| EP-05 | `py -m codist.rules check` | 0 | — | `run/05-rules.out` |
| W-06 | `py -m codist.rules check --root tests/fixtures/rules/missing-version` | **2** | `E_FIELD_MISSING: 规则块缺必填字段：codist-rules-version` | `run/06-rules-neg.out` |
| EP-06 | `py -m codist.plan --check` | 0 | — | `run/07-plan.out` |
| W-07 | `py -m codist.plan --check --root tests/fixtures/plan/bom` | **2** | `E_DOC_BOM: docs\PROGRESS.md 以 UTF-8 BOM 开头…` | `run/08-plan-neg.out` |
| EP-07 | `py -m codist.doctor --skills` | 0 | — | `run/09-skills.out` |
| W-08 | `py -m codist.doctor --skills --root tests/fixtures/skills/over-limit` | **2** | `E_FIELD_OUT_OF_RANGE: skills/codist-router/SKILL.md … 超过 路由 50 行上限` | `run/10-skills-neg.out` |

三个码都在 `codist.code_registry.KNOWN_REJECT_CODES` 闭集内；三个负例都能由输入字面证伪
（缺 version、带 BOM、路由 73 行）。
**`E_RULE_STALE` / `E_SKILL_DRIFT` 未登记（图 §7）**：前者用状态词 `STALE:`、后者用领域词
`SKILL_DRIFT:` 阻塞，不伪造 `E_` 码；两者的码表缺口由图纸的 `propose(repair)` 承接。

## 4. 规则四态对照（`run/receipt_facts.py` 可复跑，二进制捕获）

| 输入 | 状态 | exit | 输出（首行） |
|---|---|---|---|
| `tests/fixtures/rules/agents-only` 的临时副本，注入后 | **OK** | 0 | `规则块状态: OK`；版本 1（工具 1）；digest `4d7b3299…`（工具同值） |
| `tests/fixtures/rules/stale` | **STALE** | 2 | `STALE: 规则块 digest 000000000000… 与工具当前正文 4d7b3299… 不一致：过期，不静默使用` |
| `tests/fixtures/rules/missing-version` | **DRIFT** | 2 | `E_FIELD_MISSING: 规则块缺必填字段：codist-rules-version` |
| `tests/fixtures/rules/none` | **MISSING** | 0 | `规则块状态: MISSING` + “没有候选…不默认 AGENTS.md，先问人” |
| 仓库根（`AGENTS.md` 唯一检测、尚无块） | **MISSING** | 0 | `规则块状态: MISSING`；`规则文件: AGENTS.md` |

四态与码的对应：`DRIFT` 用已登记的窄码（`E_FIELD_MISSING` / `E_BLOCK_MISSING` /
`E_BLOCK_DUPLICATE` / `E_TYPE_MISMATCH` / `E_FIELD_OUT_OF_RANGE` / `E_DOC_BOM`）；
`STALE` 无码、退出 2。`MISSING` 是“未注入”，查询命令退出 0 并显式提示，真正的阻塞在注入路径
（`BLOCK_CONFIRM_REQUIRED`，C-04 的 `UnconfirmedProbe` 覆盖）。

## 5. 两次生成字节对照（`run/receipt_facts.py`，原始字节）

| 项 | 值 |
|---|---|
| `py -m codist.plan --stdout` 第 1 次 | exit 0，sha256 `6c90bbe4d43d23e53ea25868bb77ba8f4646d867c449b02bb03e945ee3d6a218` |
| 第 2 次 | exit 0，sha256 同上；两次字节相等 |
| `docs/PROGRESS.md` | sha256 同上；与两次生成逐字节相等 |

**本轮没有跑 `plan --write`**：`plan.py` 只改了 `--check` 的判定面与 `--stdout` 的写字节方式，
渲染层（`plan_model` / `plan_render`）一行未改；`--check` 退出 0 同时证明
“上一版代码生成的 `docs/PROGRESS.md` == 新代码派生结果”，所以它不需要重生成，也没有手改过一行。

## 6. skill 行数与漂移清单（`run/09-skills.out`）

| 片 | 行数 | 上限 | 引用命令（被核对） |
|---|---|---|---|
| `codist-requirements` | 45 | 200 | `sources index` / `sources check` |
| `codist-prd` | 70 | 200 | `sources baseline|check`、`prd check|register|confirm`、`arch check|register`、`milestones check|confirm`、`plan --write|--check` |
| `codist-drawing` | 93 | 200 | `drawing check --stage list` |
| `codist-review` | 54 | 200 | `findings --severity p2 --open`、`review_debt list|check`、`closure check --milestone` |
| `codist-supervisor` | 58 | 200 | `rules check`、`doctor --skills`、`plan --check`、`claims check`、`closure check`、`next` |
| `codist-router`（路由） | 36 | 50 | `next` |

合计 **31 条** `{python} -m codist.*` 引用，`doctor --skills` 逐条用**真实 parser** 核对（exit 0）。
漂移判据由 `tests/fixtures/skills/drift`（`codist.nonexistent --bogus-flag` → exit 2、
首行 `SKILL_DRIFT`）与 `SkillDrift` 的 42 条断言共同证明，覆盖：未知模块 / 未知位置参数 /
未知开关 / 开关归属（`prd register --strict`、`prd --strict check`）/ 多级路径
（`drawing registry rebuild --check`）/ `BooleanOptionalAction`（`--no-strict`）/
`--help` 与父层 help / `-h` / 前置开关 / `--flag=value` / 引号里的空格与 `#` 与标点 /
`--` 终止符 / 负数参数 / 零参开关带值 / 缺值 / 唯一前缀缩写（`--che`、`--he`）/
统一入口（`-m codist <sub>`）/ `dsh_bridge` 的 helper 建 parser /
**不支持改写**（转义字面量、续行、重定向、未闭合引号、围栏与行内 span 里的标点）。
判据本身是 argparse：见 `run/probe_surface.py`（60 条复现，0 条不符合预期）。

`skills/codist-flow/SKILL.md`（310 行，旧教程）**未改**；它不属于 REQ-30 的五片，
`test_skill_tutorial_matches_tool.py` 的 26 条防漂移仍按其原文判。

## 7. 能力表追加（只追加，旧条目逐字未改）

`docs/capability-baseline.json` 新增 7 条，`owner=supervisor`、`due=M6`：

| 能力 | `claimed_by` | 行 |
|---|---|---|
| `cli:codist.rules` | AC-41 | `:2518` |
| `cli:codist.rules#check` | AC-41 | `:2525` |
| `cli:codist.rules#opt:--root` | AC-41 | `:2532` |
| `cli:codist.doctor#opt:--root` | AC-48 | `:2539` |
| `cli:codist.doctor#opt:--skills` | AC-48 | `:2546` |
| `cli:codist.doctor#opt:--rules` | AC-40 | `:2553` |
| `cli:codist.doctor#opt:--confirmed` | AC-40 | `:2560` |

`ratchet.total` 359 → **366**（`:2568`）。冻结摘要
`37ddf048…` → `8bea2047525e98f98874f9be0e1c1ab8855f6cbdf142f98d56354649dd34a5b4`
（`tests/test_code_capability_trace.py:44`）。清单计数 359 → 366
（`tests/test_capability_claim_binding.py:36`、`:51`、`:52`），只改计数、未改判据方向。

## 8. 人工 AC 骨架（D-10，未冒充已判定）

`dispatch/M6/manual.jsonl` 四行，`status=open`，`by`/`at`/`evidence` 为空字符串。
用仓库自己的判定器复核（只读，不跑收口）：

```
py -c "from codist import checklist; print(checklist.check_manual('.', 'M6'))"
-> []   （4 条记录，ac_id = AC-40 / AC-43 / AC-46 / AC-47，status 全为 open）
```

| AC | 机器半证据 | 人工判定 |
|---|---|---|
| AC-40 | C-04 `RuleBlock` / `UnconfirmedProbe`（未确认阻塞、首次注入带版本与 digest） | **待督导** |
| AC-43 | C-09 `ReportShape` + `docs/PROGRESS.md` 无围栏 | **待督导** |
| AC-46 | C-04 的四种候选 / 只写实际在用文件 / 重复注入留一份 | **待督导** |
| AC-47 | C-11 `SkillInventory` + C-12 `doctor --skills` 清单 | **待督导** |

本收据、`report.md` 与任何测试都**没有**声称这四条已通过。

## 9. 自评审

| 轮 | 文件 | 结论 | 处置 |
|---|---|---|---|
| r1 | `codex-r1.md` | fail；P0 0 / P1 4 / P2 2 | ① 读失败当空文件→严格读 + 拒写；② 参数值后漏扫开关→整行扫；③ 开关按模块摊平→按子命令归属；④ red 探针合同→`propose.md` 升级给督导（r2 起按 P3 记录）；⑤ 出图片契约正文→重写该片 + 检测器补三类形态；⑥ 字节证据比较文本→`read_bytes` / 二进制捕获 / `--stdout` 写原始字节 |
| r2 | `codex-r2.md` | fail；P0 0 / P1 3 / P2 0 / P3 1 | ① 多候选读失败→选择阶段阻塞；② 循环条件开关→AST 常量折叠；③ 嵌套子命令→命令树（多级路径）；P3-1（red 探针）按裁决 A 保留 |
| r3 | `codex-r3.md` | fail；P0 0 / P1 2 / P2 1 / P3 2 | ① `check_skills` 漏传树→传入 + 集成断言；② 统一入口没挂目标树→`__main__` 挂 `codist.<sub>` 整树；③ 前置开关吞子命令→按 arity 消费；顺带补 helper 内联与“树 ⊇ 能力枚举”一致性断言；P3-2（未知条件并集）写进 §10 |
| r4 | `codex-r4.md` | fail；P0 0 / P1 2 / P2 0 / P3 2 | ① 漏 argparse 自动/派生开关→`--no-*` 反向开关 + `--help`；② 前置开关按“像不像子命令”猜→树里记 arity、按真实个数消费 |
| r5 | `codex-r5.md` | fail；P0 0 / P1 2 / P2 0 / P3 2 | ① 父层 `--help`（`prd --help` / `drawing registry --help`）被“需要子命令”先拒→路径合法且带 help 时允许停；② arity 盲跳 token 吞掉缺值后的非法开关→遇 `-` 开头就停 |
| r6 | `codex-r6.md` | fail；P0 0 / P1 2 / P2 2 / P3 2 | ① 短开关被丢弃（`plan -Z` 漏判 / `prd -h` 误拒）→短开关进核对、`-h` 等同 help；② 开关层级被并成整条路径（`prd --strict check` 漏判）→`positions` 记录出现层级、按层取允许集合（`add_parser` 不继承父开关，positional command 才继承）；③ 引号分词→`shlex.split`；④ 唯一前缀缩写→`_resolve_flag`（歧义仍拒） |
| r7 | `codex-r7.md` | fail；P0 0 / P1 2 / P2 2 / P3 2 | ① `--flag=value` 仍消费下一个 token→自带值时不再消费；② 引号值被当注释→引号感知分词；③ `--he` 缩写→允许集合补 `--help`；④ `--` 终止符 |
| r8 | `codex-r8.md` | fail；P0 0 / P1 3 / P2 2 / P3 2 | 五条都出在“doctor 自己重写 argparse 语义”这一层：**不再修边角，整层换掉**——把目标 CLI 的 `main(argv)` 跑到 `parse_args` 截获真实 parser，再用 `parse_known_args` 判 skill 的 argv；静态命令树、`_resolve_flag`、arity 推演全部删除 |
| r9 | `codex-r9.md` | fail；P0 0 / P1 3 / P2 2 / P3 0 | 五条都在词法：① 转义引号→反斜杠转义；② 无条件反引号截断→只截行内代码；③ 围栏里裁标点→围栏内 token 原样；④ `-m codist --help`→按合法 help 接受；⑤ 连接符要独立 token→引号外 `;`/`&`/`|`/`<`/`>` 按字符成边界 |
| r10 | `codex-r10.md` | fail；P0 0 / P1 5 / P2 1 / P3 0 | 六条全是“doctor 模拟 shell”的边界（转义字面量、双引号转义子集、`~~~` 围栏、行内 span、重定向、续行、未闭合引号）→ 改成**明确契约 + fail-closed**：代码范围原样保留；引号外 `;&|<>\\`、续行、未闭合引号一律判漂移，不静默改写 |
| r11 | `codex-r11.md` | fail；P0 0 / P1 3 / P2 1 / P3 0 | 接受契约但实现没跟上：① 代码范围里 `#` 仍当注释→只有散文行才当注释；② 行内 span 只认紧贴命令的反引号→先算整行 span 再定位命令；③ 围栏不匹配类型/长度→记录开围栏字符与长度；④ 单引号套用双引号转义→只有双引号有转义 |
| r12 | `codex-r12.md` | fail；P0 0 / P1 1 / P2 0 / P3 0 | `` ```{python} … ``` `` 被当成开围栏→按 CommonMark，反引号围栏的 info string 不能含反引号，这类行交给行内 span |
| r13 | `codex-r13.md` | fail；P0 0 / P1 0 / P2 1 / P3 0 | 行首孤立反引号吞掉后续合法 span→找不到等长闭合时按普通文本跳过、继续找 span |
| r14 | `codex-r14.md` | fail；P0 0 / P1 1 / P2 0 / P3 0 | 被反斜杠转义的反引号被当分隔符→`_escaped` 判奇偶（开侧） |
| r15 | `codex-r15.md` | fail；P0 0 / P1 1 / P2 0 / P3 0 | span 内的反斜杠被当转义→闭合匹配只看反引号串 |
| r16 | `codex-r16.md` | **pass；P0 0 / P1 0 / P2 0 / P3 0** | 收口：**删掉整层 Markdown 解析**（span/fence/转义反引号），契约收窄为“命令单独一行或包在行内反引号里，短语取到反引号或行尾，token 一律字面量”；r15 复现与 72 条探针全过，真实清单 31 条无误伤 |

## 10. 已知边界 / 没碰的目录 / 没做的事

- **判据是 argparse 本身，不是静态推演**：`doctor --skills` 截获目标 CLI 的 parser 再判
  skill 的命令，所以未知开关、缺值、`--flag=value`、`--`、缩写、`-h/--help`、负数参数都由
  argparse 负责。剩下的边界只有两类：① 某个 CLI 在 `parse_args` 之前就退出/抛异常 →
  截获不到 parser，按“判不了”报 `SKILL_DRIFT`（fail-closed）；② **词法契约收窄**：
  skill 里的命令必须单独一行（围栏里）或包在行内反引号里，命令短语取到反引号或行尾为止，
  token 一律字面量——散文里未包反引号的命令、shell 控制符/重定向/续行/转义、未闭合引号
  都判 `SKILL_DRIFT`（r10–r16 的契约，评审已接受）。
  `--help` 会让 argparse 直接退 0，所以 `X --frobnicate --help` 这种写法**工具本身接受**，
  判据也按接受处理——这是 argparse 的行为，不是放水。
- **red 探针**：见 §2 的合同说明与 `propose.md`；它不证明“实现前真实失败”，实现正确性由
  green 证据承担。
- **`E_RULE_STALE` / `E_SKILL_DRIFT` / `E_PROGRESS_STALE` 未登记**（图 §7）：前两者用状态词
  阻塞；`E_PROGRESS_STALE` 是 `plan.py` 既有用法（本任务新增的围栏拒绝沿用它，BOM 用已登记的
  `E_DOC_BOM`）。不新造码；码表缺口由图纸的 `propose(repair)` 承接。
- 没改 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`reqdiscuss/`；`docs/` 只改
  `docs/capability-baseline.json` 一处（§4 例外 1），`docs/PROGRESS.md` 未动（§5）。
- 没改 `skills/codist-flow/SKILL.md`；`skills/` 只新增五片 + router 并重写 `codist-drawing`。
- **没有对仓库根或任何夹具根跑 `codist.closure check`**（本轮不需要）。
- 没跑 `codist.plan --write`（§5 已说明）。
- 没有 Git 操作（无 add / commit / reset / checkout / clean / stash）。
- 没有 `skipTest`、空断言、删断言；没有把没跑的命令写成已跑；没有手写 `gates.log` 行。
