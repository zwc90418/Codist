# DRW-0048/T01 run1 只读评审（gpt-6.2-astra）

你是独立只读评审。对象：`DRW-0048` rev1 / T01（REQ-201 / AC-227），run1 草稿。
**不跑测试套件、不改任何文件、不写 Git**；只读代码与证据，输出 P0/P1/P2/P3 计数与逐条 finding。

## 事实

- 图纸：`drawings/DRW-0048.md` 的 T01 机器块；范围 `REQ-201`（`prd/PRD-0001.md:2464`）、`AC-227`（`prd/PRD-0001.md:6808`）。
- 写集（T01 声明）：`src/codist/grant.py`（新建）、`src/codist/ledger_shapes.py`（修改）、`tests/test_m10_grant.py`（新建）。
- run1 草稿：`dispatch/DRW-0048/T01/draft.md`。
- 证据输出：`dispatch/DRW-0048/T01/run/*.out`；写集：`run/11-write-set.out`。
- 当前实测：`python -X utf8 -m unittest tests.test_m10_grant -v` = 7/8，C-02 `test_expiry_listed_and_allocation_invalid` 红；`tests.test_event_payload_shapes` 18/18 绿。

## 核心争议（请先判这一条）

T01 的 C-02 要求「未结算分配在撤销前通过、撤销后由**真实 REQ-184 arch headroom 读侧**拒绝」。run1 的结论是：
- `src/` 里没有 REQ-184 的 `ratchet.allocated` / 未结算分配读侧（0 命中）；
- 现有唯一真实消费者 `src/codist/arch_ratchet.py:142 _active_grant` 只认 `grant.recorded#<seq>` 或 `cause_seq`，不认十进制 `grant_id`；因此撤销后 `_authorize` 仍放行；
- 该消费者不在 T01 写集，run1 拒绝用夹具冒充绿。

请判：
1. 这是不是 T01 的**真阻塞**（契约/依赖缺口），而不是 run1 实现缺陷？
2. 若要让 C-02 真绿，最小正确改动是什么（例如改 `arch_ratchet._active_grant` 识别 `str(seq)`，或补 REQ-184 读侧）？该改动是否必须越出 T01 写集？
3. run1 的测试是否诚实：有没有把未实现/未验证的东西写成绿，或把旧消费者当 REQ-184 验收？有没有假绿、漏断言、过强/过弱断言？

## 其余必读

- `src/codist/grant.py`：四类 `scope.kind` 闭集、`record/list/revoke`、只由 supervisor 写、`grant_id` 十进制 seq、旧 `authorization`/`cause_seq` 只读兼容、重复授权冲突、`list` 只读。
- `src/codist/ledger_shapes.py`：三个可选字段（`grant.recorded.scope`、`drawing.closed.basis`、`task.blocked.block_code_table`）的登记与深验；既有必填集与历史记录不变。
- `tests/test_m10_grant.py`：C-01…C-08 是否逐条对得上 AC-227 c1–c6；是否覆盖未知 scope、缺 `capability_ref`、非 supervisor、按 seq 精确撤销、旧记录可读。
- `draft.md` 的写集声明与「未做」是否与实测一致。

## 输出格式

```
P0: n
P1: n
P2: n
P3: n

## 核心争议裁定
...

## Findings
- [P?] `file:line` — 问题、证据、建议修法
...

## 结论
pass / fail
```

P0=不可复现/假绿；P1=真缺陷或验收不成立；P2=漂移/缺证据；P3=文字。只读，不跑套件。
