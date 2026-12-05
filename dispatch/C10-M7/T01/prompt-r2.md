# C10-M7 · DRW-0020/T01 r2：解除 doctor 兼容阻塞

## 0. 现状

r1 的 T01 合同测试与 8 条 AC 已绿（`dispatch/C10-M7/T01/receipt.md`），但 `doctor` 的新 `skill_drift` 把“仓库根缺 `worker/requirements.md` / `arch.md` / `management.md`”和“旧 skills 夹具没有 `worker/` 目录”都判成漂移，导致 8 条既有 doctor/skills 回归红（`run/05-existing-doctor.out`）。

r2 只修这个兼容面，不改 T01 的业务判据。

## 1. 语义修正

`worker_config.skill_drift(root)`：

- 若 `<root>/worker/` **目录不存在**：返回 `[]`。`worker/<type>.md` 是可选的（REQ-147），没有配置目录不等于漂移。
- 若目录存在：读取其中 `*.md` 的类型名；再读 `<root>/skills/codist-prd/SKILL.md` 的类型描述。
  - skill 文件不存在：返回 `[]`（旧 skills 夹具没有 PRD skill，不应被 worker 配置检查误伤）。
  - skill 存在但不可读/格式坏：仍报漂移（fail-closed）。
- 目录存在时仍要求“映射表 / 目录 / skill 描述”三者一致；缺一个类型就是漂移。这样真实仓库（补全四类 md 后）和 `tests/fixtures/worker/config/` 的三种漂移反例都仍成立。

## 2. 必改文件（在 r1 允许清单上新增）

1. `src/codist/worker_config.py`：按 §1 改 `skill_drift`；不要放宽 `type_map` / `write_authority` / `load_type_md` 的判据。
2. 新增 `worker/requirements.md`、`worker/arch.md`、`worker/management.md`：与 `worker/code.md` 同风格的简短类型 md（写权边界、三件事/不自裁；各自类型的制品范围）。让真实仓库四类齐全。
3. 不改 `tests/test_worker_contract.py` 的断言（若 `Types.test_c4` 依赖目录缺失行为，可改夹具，但必须仍证明三种漂移）。
4. 不改 `tests/fixtures/skills/**`、`tests/test_skills_inventory.py`、`tests/test_m6_review.py` 的断言；只让 `skill_drift` 不再误伤没有 `worker/` 的旧夹具。
5. 更新 `dispatch/C10-M7/T01/receipt.md` 的 r2 段：新文件 sha256、`skill_drift` 语义、回归命令与退出码。

## 3. 验证

- `python -m unittest tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs` → 0
- `python -m unittest tests.test_skills_inventory tests.test_m6_review` → 0（r1 的 8 条红全部转绿）
- `python -m unittest tests.worker_config.type_map.probe` → 1（红探针保持预期红，不要“修绿”它）
- 8 条 AC case 逐条 → 0
- 不跑全量；不跑 `arch check`（行数棘轮由督导单独处理）

证据落 `dispatch/C10-M7/T01/run/06-r2-*.out` 起，不覆盖 r1 文件。

## 4. 边界

- 不写 Git；不注册；不碰 `drawings/`、`prd/`、`arch/`、`ledger/`、`reviews/`、`docs/`。
- 只改上述文件；旧测试断言不改。
- 若仍红，写清具体断言与最小修法到 `blocked.md`，不要扩大改动。
- 末尾 `STATUS: done|blocked`。
