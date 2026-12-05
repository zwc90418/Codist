STATUS: blocked

# DRW-0056/T03 阻塞报告（`blocked-r1.md`）

> 角色：worker；提案：`propose(repair)`（图纸/验收判据冲突，未改生产代码、未改测试、未写 Git）。
> 分类：**判据与写集冲突**（非实现问题）。

## 1. 卡在哪条规则 / 哪个对象

**直接矛盾**：T03 要求把 `review run --type <非 code>` 切换至 T02 文档执行面并**在同一交付内彻底退役旧「只探针」路径、不留可回退开关**（`drawings/DRW-0056.md` §T03 / §回填与退役计划 / `must_not`；PRD `REQ-207` / `REQ-209` / `AC-233/c2` / `AC-235/c1,c3`），但本班合同同时要求：

1. **写集严格限定 3 个文件**（合同 §1）：`src/codist/review.py`、`src/codist/review_checks.py`、`tests/test_doc_review_run.py`（多一个算越权），且 **不改既有断言、不删测试**（合同 §3.1）。
2. **既有回归全绿**（合同 §4）：
   - `C-2`：`tests.test_m6_review` **66 OK**
   - `C-3`：`tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` **93 OK**

经逐行核对，**C-2 / C-3 套件内有 7 个既有测试**（以及套件外 1 个测试）**直接断言已退役的旧「只探针 / `fake` / `fixture` / 无机器块桩制品」`review run --type <非 code>` 返回 `exit 0` 并发布正式 `reviews/RV-*.json` 报告**。其中 `Reuse.test_prd_run_ignores_missing_and_drifted_reuse`（`legacy=False`）的输入与 `AC-233/c2`、`AC-235/c1,c3` 完全同构（合法 `codist-prd` 文件 + `.codist/agents.json` 中 `channel: "fake"` + 仅探针无答卷），旧测试断言 `exit_code == 0` 且落正式 `RV-prd-*.json`，而 T03 要求命令非零、`verdict == "fail"` 且不得占用正式报告路径。

在不越出 3 文件写集且不留旧路径回退开关的前提下，**两套判据在逻辑上互斥，无法同时成立**。

## 2. 冲突用例逐条清单（实测证据）

| # | 归属门禁 | 用例位置 | 调用方式与夹具特征 | 与 T03 的直接冲突 |
|---|---|---|---|---|
| 1 | C-2 | `tests/test_m6_review.py:145-163` `TestM6Review.test_c2` | `review.main(["run", "--type", "drawing", "--artifact", "tests/fixtures/review/drawing/DRW-9901.md", "--root", relative_root])`，仅 mock `import_module` 返回 `probe`/`reuse` | `DRW-9901.md` 是 43 字节纯文本桩（无 `codist-drawing` 机器块）；空目录无配置/runner；断言 `code == 0` 且在 `reviews/` 下写出 1 个正式 `.json` |
| 2 | C-2 | `tests/test_m6_review.py:199-229` `TestM6Review.test_c3` | `review.main(["run", "--type", "prd", "--artifact", "tests/fixtures/review/readonly/PRD-9901.md", "--root", str(swapped_root)])`，仅 mock `import_module` 与 `rename_no_clobber` | `PRD-9901.md` 是 47 字节纯文本桩（无 `codist-prd` 机器块）；无配置/runner；断言 `swapped["done"] is True`，要求走到 `reviews/*.json` 正式报告发布阶段 |
| 3 | C-3 | `tests/test_review_channel.py:299-314` `Channel.test_c4_actual_group_recorded` | `review.main(["run", "--type", "drawing", "--artifact", "tests/fixtures/review-channel/drawing.md", "--root", str(root)])` | `drawing.md` 是 186 字节纯文本桩（明确注明“不解析任何机器块”）；旧 `reviewers.json` 为 `kind: "fixture"` 只探针；断言 `code == 0`、正式 `RV-*.json`、`rubric.run_channel.probe.actual_group.name == "c2"`、`reuse == {"type": "drawing"}` |
| 4 | C-3 | `tests/test_review_channel.py:336-348` `Channel.test_c4_probe_before_request` | `review.main(["run", "--type", "drawing", "--artifact", "tests/fixtures/review-channel/drawing.md", "--root", str(ok_root)])` | 同上：无机器块桩 + `kind: "fixture"` 只探针；断言 `code == 0` 且新增 1 份正式 `RV-*.json` |
| 5 | C-3 | `tests/test_review_channel.py:547-589` `Reuse.test_prd_run_ignores_missing_and_drifted_reuse` | `review.main(["run", "--type", "prd", "--artifact", "tests/fixtures/prd-review/prd/PRD-9201.md", "--root", str(root), "--at", ...])`，覆盖 `legacy=False`（`.codist/agents.json` 中 `channel: "fake"`）与 `legacy=True`（`kind: "fixture"`），仅 mock `review_channel.TRANSPORT` | **最直接的同构冲突**：合法 `PRD-9201.md` + `.codist/agents.json` `channel: "fake"` + 仅探针无答卷；断言 `exit_code == 0`、正式 `RV-*.json`、`rubric.run_channel.reuse == {"type": "prd"}`、`input.materials.channel == sha256(channel)`。与 `AC-233/c2`、`AC-235/c1,c3`（仅探针/生产 fake 必须 fail 且命令非零、不写正式报告）完全相反 |
| 6 | C-3 | `tests/test_review_channel.py:646-689` `Reuse.test_c3_code_review_via_unified_entry` | 同一 `root` 先跑 `--type code` 再跑 `--type drawing`（`drawing.md`），mock `channel_adapter._default = FakeAdapter(baseline_answer())` | 断言 `drawing` 返回 `code == 0`、产正式 `RV-*.json`、`reuse == {"type": "drawing"}`，且**显式断言 `len(adapter.calls) == 1`**（明确禁止 `drawing` 调用 `channel_adapter.execute`） |
| 7 | C-3 | `tests/test_review_model.py:232-244` `test_c5_registered_rev1_unchanged_stays_baseline` | 直接调用 `review._run_report(args, review.artifact_digest(artifact), {"probe": "fixture"})`（`type="drawing"`, `bundle=None`） | 直接依赖 `review._run_report` 的旧非 code 只探针分支在无配置、无执行的情况下返回 `document["input"]["artifact"]["rev"] == 1` |
| (8) | C-2/C-3 外（全量回归提醒） | `tests/test_m8_review_formal_guard.py:62-77` `FormalGuard.test_formal_run_accepts_valid_legacy_and_grouped_prd_agents` | `review run --type prd` + `PRD-9201.md` + `channel: "fake"` / `kind: "fixture"` + `TRANSPORT` mock | 同 #5：断言 `exit_code == 0`、正式 `RV-*.json`、`rubric.run_channel.reuse == {"type": "prd"}` |

## 3. 已验证过的事实（试过什么）

1. 跑 `python -X utf8 -m codist.next` 与 `git log -1` / `git status`：确认 HEAD 为 `302e0a21e370abfb5d5eb2e6874fc683660f5bc4`，工作树干净，当前任务为 `DRW-0056/T03`。
2. 逐行审读 `drawings/DRW-0056.md`（T03 正文、`steps[]` C-01…C-08、回填与退役计划）、`src/codist/review.py`（2090 行）、`src/codist/review_checks.py`（1805 行）、`src/codist/doc_review.py`（400 行）、`src/codist/doc_receipt_binding.py`（394 行）、`src/codist/review_record_gate.py`、`src/codist/review_schema.py`、`tests/test_doc_review_run.py`（69 项）。
3. 实跑基线 `C-2`（66 OK）与 `C-3`（93 OK），并静态扫描全部 6 个回归测试文件及全仓 `_run_report` 调用点，确认上述 7 (+1) 条用例为全部受影响点。
4. 核对可行性：试图保留任何面向 `fake` / `fixture` / 缺机器块 / mock `import_module` 的旧分支都会构成“可回退到旧放行逻辑的开关”，直接违背 `DRW-0056.md` `must_not` 与 `AC-233/c2`、`AC-235/c1,c3`；而直接修改那 3–4 个测试文件则违反合同 §1（3 文件写集）与 §3.1（不改既有断言）。因此未动代码，按 `docs/roles/WORKER.md` §7 与合同 §3.5 停手提交 `blocked-r1.md`。

## 4. 顺带一并请督导确认的两项 T03 边界（避免二次往返）

1. **`review.py` 行数预算（2090/2090，净增 ≤0）**：
   - `review.py` 现状 2090 行与锚点持平；退役非 code 只探针分支只能释放约 15–20 行（`_invoke_channel` / `_load_channel` / `_channel_refusal` 仍由 `code` 与 `tick` 及 `test_m6_review.test_c3` 消费），而把 `review run --type <非 code>` 接通 `document_receipt_inputs` + `doc_review.run_document_review` + 账本作者解析 + `reviews/attempts/` 逐次失败落盘 + 正式发布预计需新增约 55–85 行（不压行、不删 docstring/注释）。
   - 同时 `review_checks.py` 现状 1805（相对 1817 锚点有 12 行余量，但合同 §1 要求相对 1805 净增 ≤0）。
   - 请裁定：若通过 `DRW-0056` repair 修订 T03，是否允许拆分一个独立薄协调模块（或放宽 `review_checks.py` 至硬锚 1817），还是坚持在 `review.py` 内部做等价重构把行数压回 ≤2090？
2. **CLI `review run --type <非 code>` 的作者通道与消费门入口**：
   - 作者通道：拟从已验账本 `dispatch.requested(kind="worker")` + `dispatch.started(runner)` 解析（优先 `--dispatch-id`，其次唯一匹配目标制品的 worker 派发）；账本无匹配时 `author_channel=None`，由 `doc_review` 标 `independence_declared=False`（满足 AC-235/c1“作者不明不得声明独立”）。
   - 消费门：`review_record_gate.py` 不在写集内；`review_checks.gates` 已提供 `policy: EffectivePolicy` + `trusted_exec_sha256` + `author_channel` + `now` 接缝。请确认 T03 是否保持 `review_record_gate.py` 不动，由 `review_checks.gates` 承担共享消费门复核，并保留 `test_r51_positive_default_gate_passes_when_receipt_and_exec_readable_and_consistent` 的默认入口行为。

## 5. 建议方案（`propose(repair)`）

- **方案 A（推荐）**：督导对 `DRW-0056` 做一次 repair 修订，把受退役直接影响的 4 个历史测试文件（`tests/test_m6_review.py`、`tests/test_review_channel.py`、`tests/test_review_model.py`、`tests/test_m8_review_formal_guard.py`）纳入 T03 写集，明确各条历史用例的迁移口径：
  - 测试路径解析/防覆盖/统一入口复用的用例（#1、#2、#6）：改为 `--type code`（已有完整 `code` 离线夹具）或提供真实文档 runner 替身；
  - 测试探针/选组/退避/复用的用例（#3、#4、#5、#8）：与 T03「探针只留诊断、旧只探针放行路径退役」对齐，对 `review_channel.probe` / `reuse` 诊断面断言，并对 `review run --type prd/drawing` 仅探针 / `fake` 改为断言非零失败且不占正式报告路径；
  - #7（`test_review_model.test_c5`）：改为核对 `review_checks.document_receipt_inputs` / `review_model.candidate_axes` 的 rev=1 定位，不再直接调已退役的非 code `_run_report` 分支。
- **方案 B**：不改旧测试文件，由督导裁定临时调整 T03 合同中的 `C-2` / `C-3` 判据（剔除上述 7 条已退役用例）并另单清理——**不推荐**，会导致全量测试套件长期挂红。

## 6. 工作区核对

- 修改的跟踪文件：**0 个**（未改 `src/`、未改 `tests/`、未碰账本/图纸/ARCH/`reviews/`/`arch/REGISTRY.json`、未执行任何 Git 写操作）。
- 仅新增本阻塞报告：`dispatch/DRW-0056/T03/blocked-r1.md`。
