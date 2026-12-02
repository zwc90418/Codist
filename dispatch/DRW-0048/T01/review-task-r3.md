# DRW-0048/T01 run4 只读评审（gpt-6.2-astra）

你是独立只读评审。对象：`DRW-0048` rev2 / T01（REQ-201 / AC-227，含 REQ-184 最窄接缝），run4 草稿。
**不跑测试套件、不改任何文件、不写 Git**；只读代码与证据，输出 P0/P1/P2/P3 计数与逐条 finding。

## 事实

- 上一轮你的结论：`dispatch/DRW-0048/T01/astra-r2.md`（fail，P0=0 / P1=4 / P2=1 / P3=1）。本轮是它的修复回执。
- 本轮草稿：`dispatch/DRW-0048/T01/draft.md` 的「run4 修的 astra-r2 findings」一节（`STATUS: draft`，无 `report.md`）。
- 证据：`dispatch/DRW-0048/T01/run/run4-*.out`。
- 写集仍四文件：`src/codist/grant.py`、`src/codist/ledger_shapes.py`、`src/codist/arch_ratchet.py`、`tests/test_m10_grant.py`。
- 督导实测（直跑）：`tests.test_m10_grant` **15/15**、`tests.test_event_payload_shapes` 18/18、`tests.test_arch_ratchet_anchor` 19/19，全退出 0；`git status` 仅上述四路径。
- **P2（`drawings/DRW-0048.md:391` W-10 的 `error_code`）仍由督导修图纸，不在本轮范围**；请只确认 worker 没有为了迁就它去改抛码或在测试里伪造该码。

## 逐条裁定（每条给「已修 / 未修 / 修出新问题」）

1. **P1-1 对象钉死**：`src/codist/arch_ratchet.py:142` 是否真的把 payload 与封套都钉到 `arch / ARCH-0001`、且 rev 自洽？`tests/test_m10_grant.py:195` 的 PRD / 其他 ARCH id / drawing 三例是否分别独立断言（不是一次 `assertIn` 打包）？`_active_grant` 是 `_authorize` 共用的，钉死后旧门 19/19 仍绿是否说明没有回归，还是只是没覆盖到？
2. **P1-2 时点投影**：`src/codist/grant.py:87` 的投影被 `list` 和 `allocation_valid` 共用，`at <= now` 的解析对 `Z` 后缀与 `+08:00` 偏移是否都正确？授权/撤销的「前一微秒 + 等值」边界是否两侧都覆盖？「旧注册门仍读全量事件」是有意保留还是遗漏（会不会让 `_authorize` 与 `allocation_valid` 在同一 `now` 下再次相反）？
3. **P1-3 单目标解析**：`src/codist/grant.py:61` 的解析是否被 `revoke` 写入路径、`list` 投影、`allocation_valid` 三处一致复用？「精确旧引用先于 `cause_seq`」是否与你 r2 观察的 `list` 行为一致？歧义返回「不撤任何一笔」是否在三处都成立（不是只在 `list` 成立）？
4. **P1-4 冲突收敛**：`src/codist/grant.py:174` 的 `historical_ambiguities` 与 `conflicts` 划分是否会**漏报**真实待处理冲突（例如候选仍 active 但被归入历史提示）？`tests/test_m10_grant.py:332` 的「剩一个候选退出 1 / 全撤后退出 0」是否经真实 CLI 与真实账本，而不是直接调内部函数？
5. **回归与诚实性**：15 条用例里有没有为了变绿而删除/放宽 run1–run3 的既有断言（尤其 C-02 真实读侧、W-10 的 `E_ARCH_RATCHET_GROWTH`、C-06 旧授权串唯一/歧义、C-04 `E_FIELD_OUT_OF_RANGE`）？有没有新增假绿、漏断言、只测 `list` 文案的用例？

## 输出格式

```
P0: n
P1: n
P2: n
P3: n

## 逐条裁定
1. P1-1 对象钉死：
2. P1-2 时点投影：
3. P1-3 单目标解析：
4. P1-4 冲突收敛：
5. 回归与诚实性：

## Findings
- [P?] `file:line` — 问题、证据、建议修法
...

## 结论
pass / fail
```

P0=不可复现/假绿；P1=真缺陷或验收不成立；P2=漂移/缺证据；P3=文字。只读，不跑套件。
