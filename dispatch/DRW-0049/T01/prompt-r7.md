# DRW-0049 / T01 第七轮：钉死"批准时成立"（修 1/3/4；修 2 移交 T02）

复审 `dispatch/DRW-0049/T01/astra-r3.md` 判 rejected，反例 A 是硬伤，我认：**写入时不成立的额度，后来能被源码增长"追认"**。根因一句话——**批准事实没有在写入那一刻被量测**。这一轮把量测搬进追加锁内。

## 修 1（AC-210 c2/c3 依据）追加时量测起点

`ratchet.allocated` 追加时（锁内、写事件之前）：

- 读该 `file` 的**当前**行数 `measured_now`（`splitlines()`，与 `arch_ratchet` 同一读取边）；
- 要求 `payload.from == measured_now`，不等就拒，不落事件，错误信息给出两个数；
- 文件不存在就拒。

反例 A 就此死掉：文件 450 行时写 `from=700` 直接拒。回放端保留 `min(from, measured)`（应对写入之后文件变小）。

## 修 3（身份）分配信封必须指向同一 ARCH

`pick_allocation` 与追加校验都要核 `event["object"]` 为 `{"kind": "arch", "id": "ARCH-0001", "rev": <正整数>}`。反例 C：信封写 `ARCH-0002` 的分配不得为 `ARCH-0001` 消除 finding。

## 修 4（占用）只有**成立**的分配才算占用特批

反例 D：首笔匹配意图但金额不成立（如 `from=400, to=900, limit=400`，如实但超硬顶 800）却占了特批，导致后面合法那笔被拒。

- 占用判定改成"该授权名下**已有一条成立**的分配"（成立 = 通过修 1/3 + 上限 + 意图 + 时间序）；
- 追加端与回放端用**同一函数**判断前序分配是否成立；
- 不成立的分配不占位、不授额。

## 修 2（**本轮不做，移交 T02**）

"`limit` 必须等于写入时生效行限"要用到 `agents_config` 解析 `arch` 段——那是 **T02 的写集**（`agents_config.py` 400 → 410 的额度也记在 T02 名下）。所以：

- 本轮**不要**碰 `agents_config.py`，不要在 `ledger_store` 里自己 `json.loads` 那份配置（那是第二个解析权威，复审会打）；
- 回放端的 `min(payload.limit, 注入行限)` 保留不动；
- 在回执里写一句"反例 B（改配置追认）由 T02 的 `limit == 生效行限` 追加校验关闭"，让 T02 接。

## 验收：必须钉"第二次回放"

补两条"写入 → 增长 → 再回放"的用例：

1. **合法额度**：`from` 如实（= 当时实测）、`to` 在常设顶内、文件随后增长到 `to`，回放必须**绿**；且上限定按 `from` 算，不受增长后实测影响；
2. **反例 A 型**：`from` 被人为写大（例如文件 450 写 `from=700`）→ **追加阶段就拒**；若用夹具强行把这类事件塞进事件流，回放必须**红**（不许因为后来长到 900 就变绿）。

## 写集与额度

`arch_headroom`、`ledger_core`、`ledger_shapes`、`arch_ratchet`、`ledger_store`、四个测试文件、`dispatch/DRW-0049/T01/**`。
上限：`arch_headroom ≤400`、`ledger_core ≤1040`、`ledger_shapes ≤580`、`ledger_store ≤520`、`arch_ratchet ≤400`。**`ledger_core` 已 1029/1040**：确实需要更多行就在回执里报"要多少、为什么"，我来记额度，不许先斩后奏。`tests/test_m10_grant.py` 一行不许改。

## 证据（四组全绿）

```
py -X utf8 -m unittest tests.test_m10_ratchet_engine
py -X utf8 -m unittest tests.test_event_payload_shapes tests.test_arch_schema_versions tests.test_ledger_core_closure
py -X utf8 -m unittest tests.test_m10_grant tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
```

回执 `dispatch/DRW-0049/T01/report-r7.md`：修 1/3/4 逐条对照、修 2 的移交说明、两条新用例的实际结果、行数申报。不要写账本、不要改 `arch/`、不要跑 `scripts/review.py`、不要开宿主 Goal。
