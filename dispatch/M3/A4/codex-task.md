# codex 只读评审：A4 ARCH-0001 rev3 + `arch@2`

你是独立评审者。仓库根是 `codex -C` 指向的目录。**只读**：不修改任何文件、不写账本、不写 Git、
不跑 `codist.arch register`。你的结论是评审意见，不是施工动作。

## 背景

A4 的目标（见 `dispatch/M3/ROADMAP-2026-11-04.md` §A4）：

1. `arch/ARCH-0001.md` 升 rev3，schema 升 `codist/arch@2`，加 `prd{id,rev,hash}` 钉 PRD-0001 rev17；
2. `modules` 覆盖现有 **67 个** `src/codist/*.py` 模块 + M3 计划模块（`flow`/`dispatch`/`evaluate` 等），
   每个模块恰好一个组件 + 一个合法层；
3. `current_state` 只对**现状**给 `evidence[{path,line}]`；目标态/差距/迁移切片/退役写清；
4. `arch_schema.py` 支持 `@2` 与 `prd` 必填；`arch check` exit 0；`@1` 只读兼容、`@3` 拒绝；
5. 不跑 `arch register`（写账本由督导做）。

## 必看文件

- `arch/ARCH-0001.md`（正文 + 唯一 `codist-arch` 块）
- `src/codist/arch_schema.py`、`arch_evidence.py`、`arch_register.py`、`arch_model.py`、
  `arch_drivers.py`、`arch_layers.py`、`arch_review.py`、`arch_ratchet.py`
- `tests/test_arch_schema.py`、`test_arch_evidence.py`、`test_arch_register.py`、`test_arch_e2e.py`，
  以及其余 `tests/test_arch_*.py`
- `prd/REGISTRY.json`（PRD rev17 的 `prd_hash`）、`prd/PRD-0001.rev17.json`
- `dispatch/M3/ROADMAP-2026-11-04.md` B2–B5、`docs/TODO.md` §133–134

## 重点（逐条给结论）

1. **67 模块全覆盖**：把 `src/codist/*.py`（不含 `__init__.py`）与块里的 `modules` 逐一对表：
   是否有漏、重复、把目录/测试当模块、把不存在的模块写进去。M3 计划模块是否只多出
   `flow_model`/`flow`/`dispatch`/`note`/`evaluate`（或说明为什么别的模块也应列）；这些是否被明确标成目标态。
2. **组件/层映射**：13 个组件、6 个层是否保持；每个模块的 `component`/`layer` 是否与
   `src/codist/<模块>.py` 的实际依赖相符（domain 不得 import io/cli/pathlib/argparse；service 不得 import cli）。
   正文 §2.1 的 67 行表与机器块是否逐行一致。有没有为了“过”把模块塞进不相干组件/层。
3. **`arch@2` 契约**：`prd` 是否必填且形状恰好 `{id,rev,hash}`；hash 是否等于
   `prd/REGISTRY.json` 里 PRD-0001 rev17 的 `prd_hash`（`fbf19548…`）；是否拒绝“钉旧 rev”；
   `@1` 是否真的只读兼容（`validate_read`），新注册是否拒绝 `@1`；`@3`/未知版本是否拒绝；
   `arch_register` 的 payload 是否真的带 `prd`；`arch check` 是否走同一条校验路径。
4. **现状证据**：`current_state` 每条是否都带至少一条真实 `file+line`；行号是否越界；
   行内容是否支持该断言；有没有把“目标态/计划/迁移”写成现状；有没有用文档/路线图当“已实现”证据
   （只允许它证明“计划存在/缺口存在”）。重点核对：
   `arch_schema.py:24/26/121/126`、`arch_evidence.py:53`、`arch_register.py:30/31/51`、
   `drawing.py:213/805`、`checklist.py:442`、`portability.py:107`、`decision.py:258`、
   `declarations.py:29`、`drawing_audit.py:32`、`prd_revision.py:18`、`plan.py:84`、`ownership.py:1025`。
5. **目标态/差距/切片/退役**：§12 是否把 T1–T7、G-1–G-6、S1–S6 和退役日期写清；owner/到期是否可执行；
   是否把“已达成（本轮）”与“目标态”混为一谈。
6. **ADR/驱动/棘轮**：12 条旧 ADR 是否一条未删；ADR-013 是否五段齐全且 revisit 可证伪；
   驱动是否 priority 唯一、budget 可测；§9 行数是否与实测一致（可自己数 `src/codist/*.py` 行数）；
   有没有把未校准的 D8 预算写成硬门。
7. **测试与边界**：新增/修改的 `test_arch_*` 是否是有效断言；有没有改旧期望来放行、有没有放宽
   `arch check`、有没有删证据/组件/层/模块；是否确定性地跑 `arch check`（可用
   `$env:PYTHONDONTWRITEBYTECODE=1; $env:PYTHONPATH=src; py -m codist.arch check arch/ARCH-0001.md`
   只读验证，失败就按读代码判断，不要写 `__pycache__`）；有没有改 `drawings/**`、`prd/**`、
   `reqdiscuss/**`、账本、Git；有没有跑 `arch register`。

## 输出格式

先给一行：`P0=n / P1=n / P2=n`。

然后逐条：

```
[P0|P1|P2] 文件:行 问题（一句话） → 最小修法
```

判定口径：

- **P0**：会让 rev3 不能注册 / 校验结论错误 / 违反硬边界（写了账本、Git、drawings、prd、reqdiscuss、
  放宽检查、删证据）；
- **P1**：契约或证据有实质缺口，注册前必须修（漏模块、错 hash、@1 兼容破、现状证据不真实、
  目标态冒充现状）；
- **P2**：可改进但不阻断（措辞、可读性、可后续轮次处理的口径问题）。

最后明确写：`未发现未处置 P0/P1` 或 `存在阻断项：...`。不要复述背景，不要修改文件。

## 第二轮复核（上一轮 4 P1 / 2 P2 的处置）

上一轮评审（`dispatch/M3/A4/codex.round1.md`）给出 `P0=0 / P1=4 / P2=2`。本轮已改，请逐条复核，
**并重新扫一遍修复是否引入新问题**（尤其是 `current_state` 数量、表格/机器块一致性、驱动优先级）：

1. **P1 证据缺 line**：`current_state` 的 `dispatch/M1/manual.jsonl` 已补 `line: 1`；
   `arch_evidence.check` 现在**强制**每条证据带 `line`（缺 line 报 `E_ARCH_EVIDENCE`），
   新增 `test_evidence_requires_line`。请确认没有残留无行号证据。
2. **P1 驱动 scenario/budget 对不上**：块里的 D1–D10 已按 §1 正文表的 **ID/场景/预算**逐行重写，
   `priority` 按正文优先级 `D1>D2>D7>D6>D3>D5>D4>D8>D9>D10` 设为 1–10；D8 正文去掉了
   backtick/bold 以与块逐字一致。请复核 10 行没有第二套契约。
3. **P1 `drawing_checks` 层**：已从 `domain` 重分类为 `service`（它编排检查器、读盘并 import
   `ownership`）；§2.1 第 16 行与机器块一致。相应地把 V6 扩到 `checklist/decision/plan_model/
   drawing_relations` 的 pathlib，把 V7 扩到 `closure/milestones/prd_revision/scope_drift` 的 argparse。
   请确认没有未列入 allowlist 的 domain→io/service/cli 或 service→cli。
4. **P1 TODO 当实现证据**：已从 `current_state` 与 §11 删除“rev2 只覆盖 42 模块”这条历史断言
   （它不是现状）；缺口保留在 §12 G-6 与报告里。请确认 `current_state` 只剩现状事实。
5. **P2 未接线 drivers/layers/ADR/棘轮**：§4 新增“本轮的明确延期项”，G-2 保留；没有声称已接线。
6. **P2 `arch_model` docstring 仍写 42**：已改成“每个模块恰好一个组件与一个合法层”。

如果上述都成立，请明确写“未发现未处置 P0/P1”；如果修复本身有问题，按同一格式给新的 P0/P1/P2。

## 第三轮复核（上一轮 2 P1 的处置）

上一轮（`dispatch/M3/A4/codex.round2.md`）给 `P0=0 / P1=2 / P2=0`。本轮已改：

1. **V12/证据行号**：V12 行、§11 第 13 行、机器块 `current_state` 里指向 `arch_evidence.py:46`
   的三处全部改为 `arch_evidence.py:49`（该行是 `target.read_text(...)`，即证据文件的实际读取行；
   `:61` 是 registry 读取行，不属于“证据读盘”）。请复核不再有 `:46` 残留。
2. **M3 现状断言**：`current_state` 与 §11 第 10 行已收窄为“已列入路线图 B2–B5（实现状态归 §12
   T7/G-6）”，不再用路线图证明“尚未实现”。请复核没有把计划/缺口冒充成实现状态。

请做最后一轮只读复核：如果无新的 P0/P1，直接写 `未发现未处置 P0/P1`；如果发现，按格式列出。


