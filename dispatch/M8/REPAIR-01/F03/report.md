**结论**：F03 已修复。四项钉子与影响记录的当前头全等时，本图不再因受影响而被要求重钉或走 `--reason align`；旧钉、缺钉和不可核验的钉子仍按原规则拦截。不合规影响记录和全局 major 阻塞不变。

**红证据**
- 用 `py -X utf8 -` 将 `git show HEAD:<path>` 读出的旧门禁模块载入内存，运行下列成对 amend 测试。钉头用例失败，原文：
  `{'code': 'E_IMPACT_HOLD', 'severity': 'block', 'path': '/drawing_register', 'message': '图纸 DRW-0001 受影响，必须升版重钉'}`
  同轮还报 `E_ALIGNMENT_REQUIRED /architecture/modules: 既有图纸 DRW-0001 涉及待对齐模块 ['alpha']，必须走 drawing amend --reason align`；旧钉用例通过，证实两项旧拦截都在。
- 窄修前运行 `py -X utf8 -m unittest tests.test_alignment_flow.PinnedHeadAlignmentTest.test_minor_v1_public_dispatch_requires_verified_current_pin`，只有钉头子用例误拦。原文：
  `E_IMPACT_HOLD /dispatch_request: PRD-0001.rev19__ARCH-0001.rev4 的影响面是 minor：图纸 DRW-0001 受影响，必须升版重钉`

**判定与用例**
- `rg -n 'pinned_at_head\(' src/codist/alignment.py src/codist/impact_points.py`：唯一实现 `src/codist/alignment.py:24`；对齐调用在 `src/codist/alignment.py:227`、`src/codist/alignment.py:243`，影响门调用在 `src/codist/impact_points.py:185`、`src/codist/impact_points.py:361`。`src/codist/arch_impact.py:1344` 仅给无候选的 `@1` 派工传已核验注册块；`@2` 仍用锥快照。
- `test_amend_repair_allowed_when_drawing_pinned_at_head`：PRD 37 / ARCH 29 全等，即使图和模块都在受影响集合中，repair 也无 hold、无 align 要求。
- `test_amend_repair_still_held_when_drawing_pins_old_head`：PRD 36 / ARCH 28 修前修后均报 `E_IMPACT_HOLD` 与 `E_ALIGNMENT_REQUIRED`，证明没有拆掉旧拦截。
- `test_dispatch_request_allowed_only_for_pinned_head`：同一派工点，当前钉放行、旧钉拦截。
- `test_pinned_judgement_ignores_missing_arch_pin`：缺或不全的 ARCH 钉子不豁免。另有四字段逐项匹配及不合规 `@2` 的回归。
- 公开 `@1` 派工回归（`tests/test_alignment_flow.py:926`）：已核验的当前钉放行，旧钉及无法以注册哈希核验的当前钉仍报 `E_IMPACT_HOLD`。

**绿证据**：六个指定套件共 123 条通过。
- `py -X utf8 -m unittest tests.test_alignment_flow`：31 条通过。
- `py -X utf8 -m unittest tests.test_arch_impact_gate tests.test_impact_cone tests.test_impact_matrix`：41 条通过。
- `py -X utf8 -m unittest tests.test_drawing_amend tests.test_drawing_arch_pin`：51 条通过。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md`：退出 0，零阻塞，仅告警。`src/codist/impact_points.py:185` 所在文件实测 396 行；以基线 400 + 8 − 12 复算亦为 396，未改棘轮。`git diff --check -- src tests` 通过。

**既有断言迁移**：仅 `tests/test_impact_cone.py:798`。保留钉头候选退出 2，要求独立的 `E_ALIGNMENT_REQUIRED /scope`，并明确禁止 `E_IMPACT_HOLD`；后续派工和里程碑的 hold 断言不改。`tests/test_arch_impact_gate.py:1` 无改动。

**自评审**：R1 的写集问题已解决；R2 的 `@1` 派工 P1 和锥断言阻塞按督导裁定处理。R3（`dispatch/M8/REPAIR-01/F03/review-r3.json:1`）只读评审 `pass`，P0/P1/P2 均为 0。

**未做／不确定项**：未在真实 DRW-0024 上升版，未跑全量施工门；未暂存、提交或写入仓库账本。本单验收无遗留阻塞。

STATUS: done
