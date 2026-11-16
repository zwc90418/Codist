# 独立只读评审 r2：DRW-0016 rev5（修 r1 的 1 条 P2）

你是独立评审者，**只读**。不要跑测试套件、不要跑 `codist.*` 命令、不要改任何文件、不要写账本。
仓库根：`F:\codist`。

## 本轮只核对 r1 的 1 条 P2 是否真修，以及有没有新引入的问题

r1 结论在 `dispatch/A3-DRW-0016/codex-r1.md`（P0=0 P1=0 P2=1 P3=0），
finding 是 **F4 部分负例绑定了错误的业务测试**：

1. W-22 声明「缺 macro 被拒」，但 `ArchReview.test_c1` 构造的是缺 micro；
2. W-24 声明「反模式命中却缺对应码」，但 `MilestoneReview.test_c1` 验证的是 `to_state` 不可证；
3. W-25 声明「weak/unverifiable 缺替代验证」，但 `DrawingReview.test_c1` 验证的是 AC 漏覆盖。

## 本轮改动

- W-22 改绑 `tests.review_rubric.arch_macro.probe`：探针内部调用
  `review_rubric.arch_macro`，断言缺 macro 被拒（`E_RUBRIC_ARCH_LINE_MISSING`）并点名
  `/coverage/lines/macro`；同时保留缺 micro 的 `arch_review` 拒绝。
- W-24 改绑 `tests.test_m6_review.MilestoneReview.test_c4`（反模式命中无对应码）。
- W-25 改绑 `tests.test_m6_review.DrawingReview.test_c2`（weak 无替代验证）。
- 三条 `negative_case` 同步写清内部断言与「测试自身退 0」；dry-run 的 G-rev5-04 仍说明
  rubric 私有码未进全仓闭集、wiring 用输入类码。
- 图纸重签：`drawing_hash` 当前应为
  `30f834ac83879eb5b1efe2ded46cfafce4ecb78536c230311e2b1a1dfa73c414`（前 8 位 `30f834ac`）。

## 必查

1. 上述 3 条是否真的进入各自声明的业务判定，而不是换了个同样错的测试；
2. 三条命令与测试方法都存在、且测试内部断言与 `negative_case` 一致；
3. 没有因此新增未登记拒绝码、没有删/改既有断言来迁就；
4. `confirmation` 与重算 `drawing_hash` 一致；`revision`、pin、scope、任务 id、AC/REQ 集合
   没有被这轮改动弄坏；
5. 是否仍有 P0/P1/P2/P3；没有就 pass。

## 输出格式

```
VERDICT: pass|changes-requested
P0=n P1=n P2=n P3=n
## Findings
（没有就写 none）
## r1 三条复核
1. …
2. …
3. …
## 回归核对
- 版本/pin：
- confirmation：
- 冻结面：
- 可验证性：
```
