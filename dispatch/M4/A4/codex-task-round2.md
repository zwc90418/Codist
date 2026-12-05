# A4 只读复评（第 2 轮）：P2 处置后的增量复核

> 只读；不得改文件、不得跑写命令。仓库根 `F:\codist`。
> 第 1 轮结论 `P0=0 / P1=0 / P2=2`（见 `dispatch/M4/A4/codex-round1.md`）。本轮只核两处 P2
> 的处置有没有引入新问题，并给最终一行 `P0/P1/P2`。

## 1 变更

1. **P2-1（W-12 / W-33 的 negative 证明不了断线）**：两条 wiring 的 `negative` 都改成真实的
   坏图反例
   `{python} -m codist.drawing check --stage list tests/fixtures/capability-trace/bad/drawings/DRW-9001.md --root tests/fixtures/capability-trace/bad`
   并断言 `expect_exit: 2`（原来跑的是只查码表的 `tests.test_drawing_codes_have_fix`，不经过
   `drawing#check_file`）。
2. **P2-2（ceilings.method_lines=80 与实际不符）**：候选里的 `architecture.ceilings.method_lines`
   改为 **220**（实测最长顶层函数 `drawing.main` 205 行、`impact.main` 173 行，
   `dispatch/M4/A4/tools/measure_ceilings.py` 可复跑）；`file_lines` 仍 2000（实测最长文件
   `drawing.py` 1848 行）；`type_members` 仍 20。

## 2 必核

1. `dispatch/M4/A4/DRW-0014.candidate.md` 的 `/architecture/wiring` 里 W-12、W-33 的
   `negative` 是否是真实可执行命令、`expect_exit` 是否为 2，且 `negative_case` 与命令语义一致。
2. `architecture.ceilings` 的三个值是否 ≥ 本图 22 个模块的实测值（可跑
   `py -3 dispatch/M4/A4/tools/measure_ceilings.py`）。
3. 这两处修改有没有破坏别的东西：`confirmation.drawing_hash` 是否等于重算值；机器块是否仍能
   过 `drawing check --stage list`（除 `blocked.md` 记录的 PRD rev19 评审门外应无新增 finding）；
   17 条 AC / 12 条 REQ 的认领是否原样。
4. 若发现新 P0/P1，给文件:行号与修法；若只有 P2，逐条列出。

## 3 输出

先一行 `P0=<n> P1=<n> P2=<n>`，再逐条证据，最后一句 `blocked-confirmed` 或 `needs-fix`
（PRD rev19 评审门仍是外部阻塞，不算图纸缺陷）。
