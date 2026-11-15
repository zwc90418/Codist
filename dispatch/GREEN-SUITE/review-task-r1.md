# GREEN-SUITE 自评审 r1：17 条失败按 A/B/C/D/E 修复后的独立复核

你是只读评审者。请只读 `F:\codist` 的文件，**不要跑测试套件**（会挂死），不要改任何文件。
本轮施工目标是让 `py -m unittest discover -s tests -t .` 全绿，同时不许放宽断言、
不许删测试、不许把 red 改 green；现场事实见 `dispatch/GREEN-SUITE/prompt.md`。

## 需要你点名回答的四个问题

1. **有没有放宽断言**：逐文件核对 `tests/` 的改动，判断是否把判据改弱、删用例、
   用 skip/expectedFailure/`assertTrue(True)` 消音。重点：
   - `tests/test_next_stage.py`（M6 → M7 改名与断言）
   - `tests/test_contract_e2e.py`（EP-02 期望 exit=2、首行改为 `E_PRD_HASH_MISMATCH`）
   - `tests/test_owner_handover.py`（ledger_core 目标图/任务）
   - `tests/test_t12fix2_write_isolation.py`（已知产品缺口 AC-152/c5 的精确放行）
2. **夹具是否真形状**：`tests/test_audit_fixes.py` 的 `@2` 报告是否真绑定了注册字节
   （sha256/bytes_len 从盘上算）、pins/materials/rubric/coverage 是否齐全、P2 是否带
   owner+due；是否仍然用真实注册门而不是直接调用判定函数。
3. **期望值是否有当前输出为据**：`EP-02` 的 exit=2 与首行、`next` 的 M7/DRW-0021/T01、
   `HANDOVER["ledger_core"]` 的 DRW-0021/T06，是否都能用现有命令/注册产物复现；
   报告里是否记录了旧名→新名。
4. **`@2` 读取面是否兼容 legacy**：`tests/test_artifact_review.py` 的
   `review_evidence()` 是否 `@2` 优先、legacy 兜底，placeholder/debt 两条路径是否保留。

## 还必须审的两处范围外改动（请明确接受或拒绝）

- `docs/PORTABILITY-EXEMPTIONS.json`：新增 15 条 review 记录豁免，理由是 `@2`
  评审记录逐字保存 `-C F:\codist` 的评审命令，属于证据快照、记录内容不能改；
  `tests.test_portability` 要求 `check --all` 为 0。prompt 的允许清单没有列这个文件，
  这是为了收绿 portability（基线 17 条之一）而做的 R1 型豁免。请判断：
  这是合理的可审计冻结，还是应当按产品缺陷「应另派」？
- `tests/test_worker_contract.py`：M6 的 AC-152 在 PRD rev33 里把 case 指到
  `tests.test_worker_contract.ReviewEntry`，但该文件在 M7 施工前不存在。本文件只把
  M6 已有的 `ReviewEntry` 原样导出，未复制实现、未改断言。请判断这是合理的兼容面，
  还是伪造 M7 交付物。

## 已知产品缺口（请确认是否应「应另派」而不是硬改绿）

`tests.test_t12fix2_write_isolation.py` 的端到端里，M6 收口只剩一个 gap：
`AC-152/c5`（PRD rev33 要求 `code` 类型走同一 `@2` 契约，但 `review_schema.TYPES`
仍是四类，code 评审归 M9）。测试现在精确允许**只有这一个 gap**，其余 gap 仍红；
写隔离（C-04 不新增 `prd.resigned`、不改夹具 PRD）的断言原样保留。
请判断：这是可接受的「已知产品缺口 + 精确放行」，还是应当让该用例保持红并在
`report.md` 的「应另派」列出？

## 证据与禁令

- 全量运行输出：`run/01-full.out`、`run/02-plan-write.out`、`run/03-plan-check.out`…
- 改动文件：`git status --short`（不要执行 Git 写命令；只读 `git diff` 可以）。
- 严禁改动 `ledger/`、`prd/`、`arch/`、`drawings/`、`reviews/`；本 worker 未 Git 提交。
- 输出请只列 P0/P1/P2，每条给出文件:行与可执行修法；没有就写「无」。
