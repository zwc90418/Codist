# PRE-M6 T03 修补收据（A1 / A2 / A3）

## 结论

- **A1 成立**：`tests.test_review_record` 由 1 failed / 14 转为 14 OK；失败项
  `test_real_root_with_real_record_has_zero_findings` 恢复 0 finding、机器 8/8。
- **A2 成立**：checklist 与 manual 的编号位宽与 `prd_schema` 同口径；`AC-101` /
  `REQ-100` / `DEC-16` 可解析，`AC-1` / `AC-1234` / `AC-abc` 仍判悬空；解析判据未放宽。
- **A3 成立**：`skills/codist-flow/SKILL.md:143` 已改成与冻结代码一致的描述。
- 全量：`2497 tests, 0 failures`（基线 2494 + 新增 3 条 A2 case）。条数变化恰为 3：
  A1 只改测试内部实现、未增删 case；A3 只改文档；没有动到别的测试。
- codex r1 为 FAIL（P1 + P2）；P2 已修，P1 按任务边界不采纳并获 r2 确认；**r2 为 PASS，
  P0/P1/P2/P3 均无**。

## 逐条命令与退出码

| # | 命令 | 退出码 | 结果 |
|---|---|---|---|
| 1 | `py -m unittest tests.test_review_record -v` | 0 | 14 tests OK |
| 2 | `py -m unittest tests.test_contract_checklist -v` | 0 | 40 tests OK（原 37 + 3） |
| 3 | `py -m unittest tests.test_m5c_rules -v` | 0 | 17 tests OK |
| 4 | `py -m codist.drawing check drawings/DRW-0018.md` | 0 | 输出 `pass` |
| 5 | `py -m unittest discover -s tests -t .` | 0 | 2497 tests OK（0 失败，289.975s） |

环境说明：本机未安装 `codist` 包，直接 `py -m codist.drawing` 会
`ModuleNotFoundError`；第 4 条是在 `PYTHONPATH=src` 下跑的（测试包自身也会把 `src`
放进 `sys.path`，所以第 1–3、5 条不需要）。这不是代码问题，但字面命令在本机不能直接
复现，故在此记明。

修复前基线（HEAD `bd9ebf8`）已复现：`tests.test_review_record` 为
`Ran 14 tests ... FAILED (failures=1)`，失败点正是
`report["machine"]["failed"]` 的 `1 != 0`。

## A1：rev17 评审记录夹具（P0）

### 改动

- `tests/test_review_record.py:80` 新增 `_ignore_drawings_after_rev17(directory, names)`：
  在 `shutil.copytree` 的 ignore 回调里逐份解析候选 `DRW-*.md`，只排除
  `block["prd"]["rev"] > 17` 的图。
- `tests/test_review_record.py:277` 把原来的文件名 `ignore_patterns(...)` 换成该回调。

### 判据与理由

- **为什么按事实过滤**：该测试的命题是“真实记录 + 它绑定的 rev17 PRD 跑全链”。
  pin `prd.rev > 17` 的图（当前 14→19、15→22、16→28、17→29、18→30）在 rev17 世界里
  本来就不存在；按 pin 过滤不会漏掉 rev17 世界应覆盖的图，也不会随下一张新图继续维护
  文件名列表。
- **fail-closed**：解析失败、缺 pin 或 pin 不是整数的图**不会**被 ignore，仍会被复制进
  临时根并由 `run_chain` 报错；不会把“坏图”静默排除。
- 未改 `codist.evaluate`、`drawings/`、`prd/`、`ledger/`、`REVIEW-DEBT.json`；
  `assertEqual(report["machine"]["failed"], 0)` 原样保留。
- 事实过滤没有牵连注册表/hash/文件数断言：测试仍断言 `machine.passed == 8`、
  `pending == []`、能力清单恰为三条；`drawings/REGISTRY.json` 原样复制，pin 校验
  `drawing.prd_pin` 仍包含在 8 项内。

## A2：三位编号被误判悬空（P1）

### 改动

- `src/codist/checklist.py:34` 引入 `prd_schema.AC_ID_PATTERN`（别名 `AC_ID_SOURCE`）与
  `prd_schema.REQ_ID_PATTERN`。
- `src/codist/checklist.py:43` 的 `AC_ID_PATTERN` 改为 `re.compile(AC_ID_SOURCE)`，
  与 `prd_schema` 共用同一个模式串（R4）。
- `src/codist/checklist.py:44` 的 `REF_TOKEN` 改为复用上述两个模式串，DEC 沿用
  同样的 2–3 位：`(?:REQ-\d{2,3}|AC-\d{2,3}|DEC-\d{2,3})`。
- `src/codist/checklist.py:1181` 的 manual `ac_id` 报错文案同步为
  “AC-02 或 AC-101 形式”。
- `tests/test_contract_checklist.py` 新增 3 条 case（37 → 40）：
  - `:185` 正例：`AC-101 / REQ-100 / DEC-16` 能解析，不报
    `E_CHECKLIST_DANGLING`；
  - `:195` 反例：`AC-1` / `AC-1234` / `AC-abc` 仍被拒；
  - `:410` manual 记录用 `AC-101` 合法，`manual_status` 判为 `unverified`。

### 判据与“未放宽解析”

- `_dangling_refs` 仍先 `REF_TOKEN.fullmatch(part)`，再要求 token 出现在
  `scope`（REQ/AC）或 `decision_ids`（DEC）；只改了 token 的形状位宽，没有改归属判定。
- 新增反例先把非法 token 也追加进 `scope.ac_refs`，再断言仍悬空。这样若正则退化成
  `AC-\d+`，`AC-1` / `AC-1234` 会解析成功而让用例变红；单纯“不在 scope”不再能蒙混。
- 两次一次性 monkeypatch 验证（不改仓库文件）：
  - 把 `REF_TOKEN` 与 `AC_ID_PATTERN` 回退为两位：两个新增正例 **2 failures**；
  - 把 `REF_TOKEN` 放宽为 `(?:REQ|AC|DEC)-\d+`：加强后的反例 **2 failures**
    （`AC-1`、`AC-1234` 两个 subTest）。
- `AC-800` 这类三位但不在 scope 的引用仍判悬空：旧 F9 边界测试原样通过。

### 关于 r1 的 P1（`decision.py` 的 `DEC-\d{2}`）

**不采纳**，理由：

1. 任务 A2 明确只要求 `REF_TOKEN` 与 `checklist.py:1177` 的 manual `AC_ID_PATTERN`；
   改 `decision.py` 是任务边界外的另一件事。
2. DEC 的既有契约就是两位：`decision.py` 文档写 `DEC-01`，
   `tests/test_decision_record.py:116` 明确把 `DEC-001` 列为必须拒绝的非法 id；
   改成 2–3 位会直接判红这条既有契约测试。
3. 没有放宽解析：三位 DEC 只有在真的存在一条 `DEC-101` 决策记录时才能解析，而
   `decision.py` 会拒绝该记录；`REF_TOKEN` 只是形状预筛，不是解析权威。
4. 这是既有的前向不对称，不是 A2 引入的回归。若未来引入三位 DEC，正确顺序是先改
   `decision.py` 的权威常量，再由 checklist 复用。

codex r2 已复核并接受这一范围判断（`codex-r2.md`：P1 无）。

## A3：skill 对 `full` 的描述（P2，文档）

- `skills/codist-flow/SKILL.md:143` 由
  “`full` 会跑证据命令并通过后才落产物”
  改为
  “`full` 校验结构、签名、六项检查器与注册门通过后落产物，但**不执行证据命令**——
  证据命令的执行与逐 case 留痕属于收口。”
- 与代码核对：`drawing.validate_machine(stage="full")` 只多做
  `check_confirmation`；证据执行在 `closure.py` 的 `_run_evidence` 收口路径。未重写整节。

## 自评审

| 轮次 | 文件 | 结论 | 处置 |
|---|---|---|---|
| r1 | `codex-r1.md` | FAIL | P1（decision.py DEC 位宽）+ P2（反例不区分正则退化） |
| r2 | `codex-r2.md` | PASS | P2 已修；P1 按任务边界不采纳并获确认；P0/P1/P2/P3 均无 |

评审者只读、未运行测试套件。r1 的 P3：无。

## 未能证明的事项

- codex 评审按约束未运行测试套件；运行时退出码与条数由本收据中的本人执行结果证明。
- 第 4 条证据命令需要 `PYTHONPATH=src`（本机未安装包），字面命令的可复现性依赖环境。
- A1 的 ignore 回调会读候选图文件；非 UTF-8 或读取失败会让 `copytree` 抛错而不是静默
  跳过。仓库内现有图均为 UTF-8，本轮未构造该边界。
- 未执行 `git commit`（按任务要求）。
