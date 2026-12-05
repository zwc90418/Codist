# M7B T2-FIX6 + T3-FIX4：关闭 T2 r5 的 1 P1 与 T3 r7 的 1 P2

仓库 `F:\codist`。先读完两篇只读评审原文再改：

- `dispatch/M7B/T2-FIX5/review/codex-r5.md`
- `dispatch/M7B/T3-FIX3/review/codex-r7.md`

## 写集与禁区

写集：`src/codist/{slice_digest,prd_revision,review_checks,arch_evidence,drawing_arch_pin,impact_cone,impact_cone_inputs,impact_points,arch_impact}.py`、`tests/test_slice_digest.py`、`tests/test_slice_digest_backfill.py`、`tests/test_impact_cone.py`、`tests/fixtures/slice-digest/**`、`dispatch/M7B/T2FIX6-T3FIX4/**`。

禁区：`arch/**`（唯一例外：`arch/impacts/PRD-0001.rev36__ARCH-0001.rev27.r2.json` 只许按 `dispatch/M7B/scripts/write_impact36.py` 的证据重生成，不得手改语义）、`drawings/**`、`prd/**`、`ledger/**`、`reviews/**`、`docs/TODO.md`、`drawings/DRW-0016.md`、`dispatch/C10-*`、`dispatch/DRW-0019/**`。

## 过度工程红线（本轮硬约束）

只修评审给出**可在真实仓库对象上复现**的缺陷。对"低概率/理论性/需要新增抽象层"的意见：

1. 先问有没有真实仓内反例。有 → 修，用最小改法；没有 → 不采纳。
2. 不为了防御小概率事件引入新模块、新缓存、新索引、新后台扫描或跨层抽象；不把一次性校验做成框架。
3. 不采纳"顺便加固""统一重构""建议增加一层"这类与 P0/P1 无直接因果的意见；记录为 `rejected-overengineering` 并写理由与代价。
4. 同一 P1 若有两种修法，选改动面更小、能加一条回归用例锁住的那一种。

评审若坚持已拒绝项，不要停：把该项列进回执的"评审分歧"表，其余项全绿即可继续；由督导下一轮裁决。

## P1（T2）：整行删除的投影仍被当成"空依赖"

评审原文 `dispatch/M7B/T2-FIX5/review/codex-r5.md:7`。最小修法：已登记版本在采用投影依赖前，先核对投影原始字节与 `drawing.validated.json_hash`；不匹配时只从与登记 `drawing_hash` 一致的正文恢复，否则拒绝。

落点：`src/codist/review_checks.py:414 _drawing_dependencies`（先试 `_block_for(...)` 非文本投影，再试 `require_text=True`）；`src/codist/slice_digest.py:143 drawing_cross_refs` 无法区分"没有依赖"与"依赖行丢失"。

要求：

1. `_drawing_dependencies` 采用非文本投影前，核 `sha256(投影原始字节) == 该 (id,rev) drawing.validated 事件 payload.json_hash`；事件缺失或无法核时，该投影不可信。
2. 不可信时只允许从正文恢复（`drawing_registry._registered_text_block` 或 `_parse_md_block(..., expected_hash=reg_hash)`），恢复块必须 `drawing_hash == 登记值`。
3. 恢复不了返回 `(None, [])`，`_extra_drawing_pins` 落 `/input/pins` 的 `E_FIELD_MISSING`；不得返回 `([], True)`。
4. 回归：`tests/test_slice_digest.py:1261` 矩阵新增一档"整行删除 `EP-09`/`EP-10` 但保留旧 `drawing_hash`"：重算报告材料摘要后，同一 rev30 绑定必须返回 False 且有 finding；现有删字段/坏 `depends_on` 用例保持。
5. 不用"写死行数/入口数"回避；修的是来源可信，不是形状数量。

## P2（T3）：公开写入口缺少直接拒写断言

评审原文 `dispatch/M7B/T3-FIX3/review/codex-r7.md:14`。

1. 正常基线写用例改走公开 `impact_cone.write_record`（如 `tests/test_impact_cone.py:417`）；`_write_record_unchecked` 只留给故意坏记录/历史快照。
2. 新增两条直接断言：缺省 `ledger_seq`、`r2@306 → r3@304`，直接调用 `write_record`，分别断言异常码（`E_IMPACT_SHAPE` / `E_IMPACT_CONE_MISMATCH`）与原子写函数 `assert_not_called()`（`unittest.mock.patch` 目标写函数）。
3. `tests/test_impact_cone.py:945`、`:1253` 的校验器断言保留并补入口拒写断言，不改弱。

## P3（T3，只改回执）

`dispatch/M7B/T2FIX6-T3FIX4/report.md` 写本轮实测行数/净增/pair check 结果，不沿用旧数字。

## 验收（必须实跑，贴命令与退出码）

仓库根 `F:\codist`，PowerShell 用 `py -3.12`（无裸 `python`），`$env:PYTHONPATH='src'`：

- `py -3.12 -m unittest tests.test_slice_digest tests.test_slice_digest_backfill tests.test_impact_cone -v`
- `py -3.12 -m codist.impact_cone check --pair PRD-0001.rev36__ARCH-0001.rev27`
- `py -3.12 -m codist.drawing check --id DRW-0022 --stage full`
- `py -3.12 -m codist.arch check`
- `py -3.12 -m unittest tests.test_code_capability_trace`

不要跑全量。

## 独立评审（自己发起，不可省）

评审者只读、不跑测试套件：

```
codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M7B/T2FIX6-T3FIX4/review/codex-r1.md - < dispatch/M7B/T2FIX6-T3FIX4/review-task-r1.md
```

`review-task-r1.md` 写清：只审本轮 diff 与两篇旧评审的 P1/P2 是否真关；要求 `P0=n P1=n P2=n P3=n` 与 `CONCLUSION:` 结论行；按上面的过度工程红线判断，不采纳的意见由你记录。

有 P0/P1/P2 就修→复审（r2、r3…），直到 `P0=0 P1=0 P2=0`。最多 4 轮；若只剩被拒绝的过度工程项，写"评审分歧"并继续提交。评审原文落 `dispatch/M7B/T2FIX6-T3FIX4/review/`。

## 提交（评审 P0/P1/P2=0，或仅剩过度工程分歧）

只暂存这些精确路径，一次提交：

```
src/codist/slice_digest.py src/codist/prd_revision.py src/codist/review_checks.py src/codist/arch_evidence.py src/codist/drawing_arch_pin.py
src/codist/impact_cone.py src/codist/impact_cone_inputs.py src/codist/impact_points.py src/codist/arch_impact.py
tests/test_slice_digest.py tests/test_slice_digest_backfill.py tests/test_impact_cone.py tests/fixtures/slice-digest
docs/capability-baseline.json tests/test_code_capability_trace.py
arch/impacts/PRD-0001.rev36__ARCH-0001.rev27.r2.json dispatch/M7B/T2FIX6-T3FIX4
```

并处理 `arch/impacts/PRD-0001.rev36__ARCH-0001.rev27.json` 的删除（已被 `.r2.json` 取代；用 `git rm --cached` 或 `git add -u`，先确认删除是预期）。不得 `git add -A`；不得动 `docs/TODO.md`、`drawings/DRW-0016.md`、其他 `dispatch/` 目录。

提交信息：`M7B T2+T3：切片摘要与影响锥关闭 r5/r7 复审（astra P0/P1/P2=0）`

## 回执

`dispatch/M7B/T2FIX6-T3FIX4/report.md`：`STATUS: fixed|partial`；每条 P 的验证结果、实跑命令与退出码、行数/净增、最终评审结论行、提交哈希、`rejected-overengineering` 与"评审分歧"表（逐条写理由）、未决项。
