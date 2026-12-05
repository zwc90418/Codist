# DRW-0056/T02 修复 R21：关闭 R20 的 4 P1 + 3 P2

先读 `dispatch/DRW-0056/T02/astra-r20.md`。只改 `src/codist/review_checks.py`、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。**行数上限放宽到 2000**（现 1807；操作员已批 50% 棘轮，ARCH 升版统一结算）——把判据写清楚，不要再压成一行。

## 共同根因（4 条 P1 都在这）

证据绑定必须**只从评审实际看见的范围**派生，并且逐跳要求「同一次可见命中」仍可见；任何一跳无法证明可见性 → `unverifiable`，不得退回 `_line_ctx` 放行。

## P1（必须关闭）

1. **散文引文移入索引失败的机器块后仍可继承。** 来源 `state="prose"`、目标 `ok=False` 时，逐跳检查排除了 prose，只比旧行上下文。修法：每跳重新确认散文命中仍在围栏外；命中已进入机器块且目标索引失败 → `unverifiable`；混合命中里的 prose 绑定同样检查。
2. **上游摘录第 160 字符处的引文可绑定到没展示的位置。** 上游每行只展示前 160 字符；来源归一化用完整行找命中，可能绑到被截掉的位置（如行末逗号）。修法：把已验证摘录的**可见字符区间**传入归一化；一次展示命中若跨过被截掉的字符，记 `unverifiable`。
3. **历史正文读取折叠换行。** `_registered_text` / `_reg_material` 用 `read_text()`，CRLF/裸 CR 被转成 LF，导致同一双行引文 `LF→CRLF→LF` 放行、三版全 CRLF 却 `mid_changed`。修法：两处都按字节读、UTF-8 解码后交给 `_text_info`，保留原始换行。
4. **重复 `id` 反例只进 `delta_missing`，没进 `delta_current`。** 要求：全局索引失败时仍保留该判定，但对**无歧义的 M1 引文**做局部核验——能独立证明字段互换（原文中目标字段已无该引文）→ `delta_current`；确实无法定位 → 保留 `prior_evidence_unverifiable`。两个出口都要有回归断言，并证明 `delta_current` 真的会被送去本轮评审（`doc_review` 分流）。

## P2（能关就关）

1. 同一物理行跨分片时，归一化枚举了整行、绑到未展示的另一处（M1/M2 两名都含 `QMARK`）。改用重放已验证的分片索引与 `start_byte/end_byte`，只枚举该分片展示范围内的候选；范围内多次命中仍要求全部保留。
2. `_slice_spans` 的 `ok=True` 不能证明所有已索引集合有效（如 PRD `requirements:[null,{...}]` 静默跳过 `null` 仍 `ok=True`）。构造区间前校验参与索引的数组元素形状，错误统一 `bad`；合法无标签对象仍 `ok=True`。
3. 短引文多次命中同一字段有平方级重建（256 个 `Z`、引文 `Z`）。按快照缓存每个物理词元的 `_str_units`，各次命中复用。

## 回归要求

- R18 四例、R20 的 4 条 P1 反例（散文迁移、截断绑定、CRLF 折叠、重复 `id` 进 current）全部真实入口正反双向断言；
- 保留：`prefixABC ↔ prefix\u0041BC` 双向、U+2028/U+2029、非 BMP、宽引文、`PLAN_SCHEMA` 中间版双路径；
- `tests.test_doc_review_run` 16 项 + 159 项回归全绿、`git diff --check` 0、行数 ≤2000。

## 收据

不 commit、不改图纸/账本/PRD/ARCH/reviews、不自发评审。写 `dispatch/DRW-0056/T02/report-r21.md`（`STATUS: done`）：逐条 P1/P2 改动位置 + 断言名、行数、命令退出码；放不下则 `blocked-r21.md` 写清缺口，不许删断言/放宽判据。
