# 统一四处注册门的 `codist/review@2` 判定（arch / milestones / drawing 还认不出）

## 现象（2026-11-16 已复现）

PRD 那处已经修好并注册成功（commit `4bd3c89`）。**同一个缺陷还留在另外三处**：`arch`、`milestones`、`drawing` 的注册门只认 legacy 评审记录/占位，遇到 `codist/review@2` 报告会把 `input.artifact` 当 legacy 记录读，报 `E_REVIEW_RECORD_INCOMPLETE`（`artifact 必须恰好是 ['hash','id','kind','rev']`）+「缺 `scope`」。

这一点马上会被撞到：今晚 ARCH rev18、MILESTONES 新版、M7 图纸都要走**真实 codex 评审**（不再用占位），三处门都在这条路上。

出处（可复核）：

- `src/codist/review_placeholder.py::require_record`：只读 `<id>.rev<n>.placeholder.json` 或 legacy `<id>.rev<n>.review.json`；`validate_review_record` 要求 `artifact{hash,id,kind,rev}` + `scope`。
- 三处调用面：`src/codist/arch_register.py:233`（`_placeholder_findings`）、`src/codist/milestones.py:591`（`_review_gate`）、`src/codist/drawing_arch_pin.py:547`。
- 已修好的样板：`src/codist/prd.py` 的 `_review_gate` → `_review_artifact` / `_review_checks_gate`（`review_checks.gates` 单一判定）。
- `review_checks.gates(root, report=..., artifact=..., now=...)` 是**唯一的 P0–P3 / stale 判定**；`_artifact_mismatch` 负责核对报告 `input.artifact` 与实际绑定。

## 要做的改动（一处判定，四处接线）

1. **抽出共享模块** `src/codist/review_record_gate.py`（新文件），单一入口：
   `gate(root, *, kind, artifact_id, revision, path=None, snapshot=None, now=None) -> list[dict]`
   - 若 `reviews/<id>.rev<rev>.review.json` 存在且 `schema == "codist/review@2"`：用 `path`/`snapshot` 造本次注册对象的独立 artifact（`kind/id/rev/label/path/sha256/bytes_len/scope`，`sha256` 取**锁内首次读入的字节**，`snapshot` 给出时不再二次读盘），调 `review_checks.gates(root, report=..., artifact=..., now=...)`，取 `registration`：
     - `verdict in review_schema.PASSING_CONCLUSIONS` → `[]`；
     - 否则原样返回该 gate 的 findings（不改码、不改文案）。
   - 否则（legacy 记录 / 占位 / 都没有）→ 原样走 `review_placeholder.require_record(...)`，行为不许变。
   - 拿不到仓库相对路径或读不到字节 → fail-closed 返回 finding，不许静默放行、不许回退 basename。
2. `prd.py` 改为调用这个共享模块；`tests/test_prd_register_review_gate.py` 的 t1–t7 **断言一个字不许改**，必须继续全绿（这证明抽取没有改语义）。
3. `arch_register.py::_placeholder_findings`：传入被注册文件路径与该文件的字节快照。`arch_register.register_file` 里已经有读盘处，用同一份字节。
4. `milestones.py::_review_gate`：同样接线；`path` 用**实际被注册的那份文档**（去 `milestones` 注册入口读，别猜路径）。拿不到就 fail-closed 报 finding，不许跳过门。
5. `drawing_arch_pin.py:547` 那处：同样接线（`kind="drawing"`）。
6. 不许在 `review_record_gate.py` 之外再写一张 P0–P3 表或第二种 stale 判定；不许把 `@2` 硬改成 legacy 形状去骗过 `require_record`。

## 测试（必须真跑；放 `tests/test_review_record_gate.py`）

用临时根 + 假账本/假 registry，**不碰**真实 `ledger/`、`prd/REGISTRY.json`、`reviews/`、`arch/`、`drawings/`。

- t1 arch：`@2` `conclusion=pass` → `arch register` 成功（临时根里恰好多一条 `arch.registered`）。
- t2 arch：`@2` 带未闭环 P1 → 拒绝，码来自 `gates`（不是 `E_REVIEW_RECORD_INCOMPLETE`），无事件。
- t3 arch：`@2` 的 `input.artifact.sha256` 与文件字节不符（stale）→ 拒绝，无事件。
- t4 milestones：`@2` pass → `milestones` 注册/确认路径放行；P1 → 拒绝。
- t5 drawing：`@2` pass → drawing 门的 `_placeholder_findings` 等价位放行；P1 → 拒绝。
- t6 legacy 不回归：只有 `.placeholder.json` → 放行；legacy `@1` 记录 → 放行；并证明这两条**没有**调用 `review_checks.gates`。
- t7 共享性：`@2` 路径下 `review_checks.gates` 恰好被调用一次（monkeypatch 计数），证明没有第二套判定。

## 验收命令

```
{py} -m unittest tests.test_review_record_gate
{py} -m unittest tests.test_prd_register_review_gate tests.test_prd_register tests.test_prd_register_baseline
{py} -m unittest tests.test_artifact_review tests.test_review_placeholder tests.test_prd_review_waiver tests.test_review_record
{py} -m unittest tests.test_milestone_arch_gate tests.test_milestones tests.test_milestones_confirm
{py} -m unittest discover -s tests -t .          # 全量；失败逐条归因
{py} -m codist.doctor --skills
```

`arch register` / `milestones` 注册 / 图纸注册的**真实仓库调用由督导跑**，worker 不要跑；只在临时根里跑。

## 现场说明

1. 仓库现在处于 **ARCH 钉 PRD rev31、PRD 已注册 rev32** 的中间态：`py -m codist.arch check arch/ARCH-0001.md` 现在报 `E_ARCH_PRD_NOT_LATEST`（exit 2）。这是**下一个任务**（ARCH rev18）要解决的，本轮**不许**改 `arch/ARCH-0001.md` 去消它，也不许用临时 pin 让测试变绿。全量套件里因这个中间态失败的用例分开归因，不得为绿放宽断言。
2. 图纸门里还有 `hold` / 授权之类的判定，别动它们；只换「评审记录」这一段的判定来源。
3. 只改上面点名的 5 个 src 文件（含新增 1 个）+ 新增测试；不 Git、不动账本。

## 自评审（必须，评审未落盘不得写 done）

题目写 `dispatch/FIX-REVIEW-GATE-ALL/review-task-r1.md`，只读、不跑测试套件：

```bat
Get-Content dispatch/FIX-REVIEW-GATE-ALL/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/FIX-REVIEW-GATE-ALL/codex-r1.md -
```

P0/P1/P2 修完再复审（`codex-r2.md`），直到 findings 归零。P3 记录不改。

## 回执

`report.md`（首行 `STATUS: done`）写：改了哪几行（file:line）、t1–t7 结果、定向用例结果、全量套件 tests/失败数与逐条归因、评审计数与落盘文件对应关系、明确没碰的目录与「没 Git」。评审没跑完只写 `blocked.md`。
