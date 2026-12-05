# M7B T2-FIX5：关闭 T2-FIX4 r3 的 3 P1 / 2 P2

仓库 `F:\codist`。只读评审原文：`dispatch/M7B/T2-FIX4/review/codex-r4.md`。先读完再改。

写集：`src/codist/slice_digest.py`、`prd_revision.py`、`review_checks.py`、`arch_evidence.py`、`drawing_arch_pin.py`、`tests/test_slice_digest.py`、`tests/test_slice_digest_backfill.py`、`tests/fixtures/slice-digest/**`、`dispatch/M7B/T2-FIX5/**`。禁区：T0/T1/T3 源码、`arch/**`、`drawings/**`、`prd/**`、`ledger/**`、`reviews/**`、Git。

## P1

1. 真实 `DRW-0002.rev23` 的 `EP-09/EP-10` 明钉 `DRW-0001.rev25`，报告给 rev30 时正确 `False`；仅删除两个入口的 `ref`，或仅删除两个 `ref.revision`，重算材料摘要后同一绑定返回 `True` 零 finding；非法 `depends_on=["DRW-0001:T01"]` 被解析成 `([], True)`。按入口形状区分本地入口与引用入口；引用必须有合法 revision；任务依赖复用 `drawing_schema.dependency_ref`。任一项不可解析就从匹配正文恢复，否则拒绝。
2. 被订阅的图纸入口缺必填字段仍等价：真实 `DRW-0002.rev23` 的 `EP-01` 删除 `kind`，订阅该入口并比较两份相同残本，`slice_equal`；`kind` 是 `drawing_schema.py` 的必填字段。组成摘要前按对应版本与入口形状校验订阅行，不用“字段存在才复制”代替校验。
3. 未知 schema 被当已知版本判等：真实 PRD rev34 / ARCH rev25 的 schema 改为 `codist/prd@999` / `codist/arch@999`，相同残本返回 `slice_equal`；ARCH `validate_read` 对同一输入返回 `E_ARCH_SCHEMA`。只分派到明确支持的历史/当前 schema，未知版本返回不可核。

## P2

- 枚举字段错型会中断评审：真实 `REQ-01.origin=[]` 触发 `TypeError: unhashable type: 'list'`，无 `PinVerdict`。`origin`/`role`/`status` 在集合成员判断前先验字符串类型，错型统一 `missing_subscribed_item`。
- 后置否定仍被拆成技术候选：`portalocker; flock/fcntl rejected` 被解析为 `portalocker` 和 `flock`，只订阅 `flock`、只改 reason 仍 `slice_changed`。先识别后置否定覆盖的候选组，再拆 `/`；加该切片负例。

## 验收

`python -m unittest tests.test_slice_digest tests.test_slice_digest_backfill`；`test_m6_review` 的写集外夹具 4 败如实记录。不要跑全量。

回执 `dispatch/M7B/T2-FIX5/report.md`，`STATUS: fixed|partial`。
