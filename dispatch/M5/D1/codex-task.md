# DRW-0015 rev1 只读评审任务（第 4 轮）

对象：`dispatch/M5/D1/DRW-0015.candidate.md`、`dispatch/DRW-0015/dry-run.md`。
**只读，不改文件、不写账本、不注册、不 git。** 输出 P0/P1/P2 与结论。

## 第 3 轮 P1 的处置

1. **P1-1 职责合同冲突**：仍未单方解除。T01 只拥有 `next`，T02 只拥有 `next_model`；
   默认阶段逻辑在 T01 CLI，预检纯函数在 T02。候选 §3 与报告 §2.1 已明确标“P1-1 待督导裁决”，
   没有恢复双属主，也没有把它标成已处置。请判是否只能督导裁决。
2. **P1-2 AC-131 真实消费者**：
   - T07 新增 C-06 `{python} -m codist.impact check`（X-04，内容断言“记录可用、候选下限由同一次检查消费”）；
   - T07 `authority_of` 增加 `impact#check`，W-16 `impact#prd_candidates → impact#check`；
   - D-01 写“prd-candidates 生成候选；impact check 分支消费候选并调用 affected_floor”；
   - D-07/C-05/X-03 写“夹具调用 codist.impact check：模块/组件漏项退 2，相等/加宽退 0”；
   - 新增坏夹具 `tests/fixtures/impact/lower-bound-bad/`（D-08/created），W-16 负例绑定该夹具。
3. **P2-1 说明同步**：候选已移除 `forbidden` 含 src/tests 的旧句、T01 machine 测试改为
   `tests.test_next`、EP-02 创建者改为 T04、新建模块列表修复为 `next`/`next_model`；候选 §3
   明写 P1-1 待裁决；dry-run 评审轮次同步到 r3/r4。

## 必答

- P1-2 是否关闭？`impact check` 是否真的成为候选集的消费者，而不是只多一个符号/负例？
- P2-1 是否关闭？还有没有说明与机器块不一致？
- P1-1 是否只能由督导裁决？图内有没有不伪造、不恢复双属主的合法路径？
- 7 条 AC 逐字绑定、DAG、入口/wiring、12 模块端点、T08 七入口覆盖是否仍成立。
- 两个图外阻塞（PRD rev21 首图评审记录、AC-49 实现前严格门）是否仍存在；有没有伪造/stub/
  改 AC/关 strict。

## 输出

```text
P0: <n>
P1: <n>
P2: <n>
结论: ACCEPT / CHANGES_REQUESTED / BLOCKED

[P0-1] 路径:行 — 规则 — 证据 — 修法
```
