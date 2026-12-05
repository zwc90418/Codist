# 裁定二十：搬迁方向反了，`review_schema` 不动（2026-11-24T05:20+08:00）

你指出的三条都成立，第一条是我的设计错误：

## 1. 方向反过来：`review_schema`（domain）**不打字**，`review_report`（service）**向上复用**

- `review_schema` 是 `domain`，`review_report` 是 `service`；**domain 不得 import service**。我让你把
  `review_schema` 改成"只留常量与转发"，等于让 domain 依赖 service——越层，架构校验器会拦，你是对的。
- **正确分工**：
  - `review_schema.py`：**一行不改**（净 0），继续做纯 `@2` 结构校验（domain 职责）；
  - `review_report.py`（service，≤400）：import `review_schema` 复用纯校验，自己负责**报告绑定**（束/作答/前报的
    path+sha256）、**派生视图**、**`--blast`**（`changed − declared` 与 break 栏覆盖）；
  - code finding 的**闭集码表**放 `codes.py`（余量 +185，它本来就是码表），闭集**判定**放 `review_report`；
  - `review.py`（cli）调 `review_report`，不把逻辑写在 schema 里。
- 这样 `review_schema.py` 净 0 就自然满足，不用删注释凑数。

## 2. 回归命令更正（我写错了模块名）

**不要**跑 `tests.test_review_schema` / `tests.test_review_checks`（当前工作树与 HEAD 都没有这两个模块，是我笔误）。
改用你实跑通过的那组：

```
py -X utf8 -m unittest tests.test_review_report.ReviewReport
py -X utf8 -m unittest tests.test_m6_review.ReviewReport tests.test_m6_review.ReviewInput tests.test_m6_review.ReviewGates
py -X utf8 -m unittest tests.test_review_model tests.test_review_channel tests.test_review_record
```

## 3. C-01 的红是"该修的"，不是环境问题

`E_FIELD_MISSING: --type` 正是 AC-23 要求去掉的入口约束（位置参数 + 从报告推断 type），
所以 C-01 红得对；修完它必须变绿。

## 4. 夹具与其余交付

- 裁定十九仍然有效：允许写 `reviews/RV-0007.json` 与 `dispatch/DRW-9997/**`，正例四条硬判据不变；
- AC-20/21/24/25 与负例、两次校验逐字节一致、失败不写产物，全部照交付清单；
- 额度：`review.py` ≤2102、`codes.py` +185、`review_report.py` ≤400、`review_schema.py` **净 0**；
- 自评审到 **0 P1**，`arch check` exit 0。
