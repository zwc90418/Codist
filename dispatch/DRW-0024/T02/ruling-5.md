# 裁定五：三栏作答从哪来、算几次、既有夹具怎么办（2026-11-24T00:20+08:00）

你在第 5 轮提出的问题成立，而且根子在我的裁定四：我只补了**前置条件**（`arch/discipline.json`），
没定**作答从哪来**。AC-18 要求三栏进报告，而既有实现里根本没有产生三栏的那一次调用——所以
"补确认件后旧夹具仍退出 0"不是夹具的错，是我漏定了一条合同。现在一次定死。

## 1. 生产来源（唯一口径）

`review run --type code` 在**预筛通过之后**恰好发起**一次**评审通道调用，题面要求 **JSON-only** 三栏作答：

```json
{"lenses": {"biz": {...}, "break": {...}, "arch": {...}}, "findings": [...]}
```

- **解析位置**：CLI/service 层（`review.py`）。从通道返回体里提取**第一个完整的 JSON 对象**
  （允许前后有说明文字；**禁止**猜字段、禁止补全、禁止从散文里推断结论）。
- **解析失败**（没有 JSON、不是对象、截断）→ 视为**空作答 `{}`**，交给 `review_lenses.evaluate`，
  必然因缺栏被拒。**不要为此新造错误码**——AC-18/c2「缺栏即拒」已经覆盖这个语义。
- `review_lenses` 仍是**纯 domain**：只吃 `(answer_dict, facts)`，不读盘、不调通道、不 import service。
- 报告里的 `rubric.lenses`：作答**原样**进 `rubric.lenses.answer`（可裁剪但不得改值），
  三栏判定结论进 `rubric.lenses.verdict`。字段名你可以定，但要写进回执并在测试里锁定字节形状。

## 2. 次数语义（AC-18/c1 要能复核）

- 预筛红 → 评审通道调用 **0 次**（不变）。
- 正常路径 → 透镜调用**恰好 1 次**。
- `reuse`（历史报告复用）与 `probe`（能力探针）是**既有**的两条独立通道动作，**不计入**评审调用次数。
  回执里给出三个计数（lens / reuse / probe）与断言位置。

## 3. 既有夹具：授权（裁定四的补充）

- 允许改 `tests/test_review_channel.py` 的假通道应答，使其对**透镜调用**返回完整三栏 JSON；
  允许改 `tests/fixtures/**`（新增应答文件或配置项）。
- 允许 `tests/test_code_bundle.py`、`tests/test_worker_contract.py`、`tests/test_review_model.py` 里
  凡是建立"`review run --type code` 成功路径"的夹具，同样在**通道应答这一层**补完整作答。
- 允许把"旧报告不得含 `rubric`"这类**固化了旧合同**的断言改成新合同（`rubric.lenses` 必须存在且三栏齐）。
  回执逐条列出：文件:行、旧断言、新断言、为什么是换合同不是放宽。
- **不许**：替换/打桩 `review_lenses.evaluate`、替换报告组装、替换 `check` 接收、删用例、把断言改成 `skip`。

## 4. 边界不变

- 预筛失败不写报告、不发起评审（AC-27 系列照旧）。
- `review run` 只产运行记录；正式 `@2` 报告由 `check` 接收才生效（T04 的 `review_report` 接管组装）。
- 仍然不许碰 `reviews/**`、`arch/**`、`drawings/**`、`ledger/**`。

## 5. 交付不变

6 条 case（`AC-18/c1–c5`、`AC-19`）+ `tests/test_review_lenses.py` 的 6 个方法名照旧。
回执新增一节「通道协议证据」：题面前 N 行、三个计数值、坏应答（空/截断/非 JSON）各一条被拒证据。
