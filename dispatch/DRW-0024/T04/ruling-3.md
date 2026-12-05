# 裁定二十一：submit 同链授权、旧 RV-0007 字节另存、测试码修正（2026-11-24T05:30+08:00）

三条都成立。第二条是我埋的坑：冻结清单钉住了 `RV-0007` 的**旧字节**，而我又授权你重建它。

## 1. 授权改 `src/codist/submit.py`（单链原则）

`submit.accept_code` 必须与 `review check` 走**同一条链**：同一份 code finding 闭集码表、
同一套作答/前报绑定重验。允许改 `src/codist/submit.py`（基线 690 / 批准 800）与对应离线测试
（`tests/test_submit*.py`）。判据：**两处入口对同一个束与同一份报告给出同一个结论**，
不许一处校验一处放行。回执里给"同一报告在两处入口的结论对照"。

## 2. 旧 `RV-0007` 字节另存（不许改历史）

- 冻结清单 `tests/fixtures/arch-history-45.json` 里 `RV-0007` 的那条**不要改 sha256、不要删**；
- 把旧字节**另存**为 `tests/fixtures/arch-history/RV-0007.json`，清单条目指向这个新路径（字节不变）；
- `reviews/RV-0007.json` 就是**新的非空正例**，不回滚；
- 这样"历史按原字节回放"与"AC-23 非空正例"两件事互不牺牲。回执里写清：旧路径 → 新路径、sha256 未变。

## 3. `tests/test_review_lenses.py:108` 的闭集外测试码

允许修正：闭集外的测试码要能证明"被拒"这件事本身，而不是让测试用了一个**会被拒的输入却断言通过**。
只许改测试输入或新增断言，不许放宽闭集判据。

## 4. 你自评审的 7 项 P1

按你自己的判据全修——**它们是你的 review 给出的，不是我要的**。修完把自评审跑到 **0 P1**
（P2 可留，但要逐条列在回执里）。额度：`review.py` ≤2102、`review_report.py` ≤400、`codes.py` +185、
`review_schema.py` 净 0、`submit.py` ≤800。`arch check` exit 0 且不新增 `E_ARCH_RATCHET*`。

## 5. 写集

图纸 T04 的 created/modified + `src/codist/submit.py` + `tests/test_submit*.py` +
`tests/test_review_lenses.py` + `tests/fixtures/arch-history/RV-0007.json` +
`tests/fixtures/arch-history-45.json` + `reviews/RV-0007.json` + `dispatch/DRW-9997/**` +
`dispatch/DRW-0024/T04/**`。其余照旧禁写。
