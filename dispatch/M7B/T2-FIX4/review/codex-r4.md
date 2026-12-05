**r3 复审不通过。** r2 的原始反例已修复，但真实 `DRW-0002.rev23` 仍能因依赖子字段缺失，把本应拒绝的 rev30 pin 判为通过。

**P0**
- 无。

**P1**
- **消费图仍可丢失跨图 pin。** `src/codist/slice_digest.py:136`、`src/codist/slice_digest.py:139`、`src/codist/review_checks.py:419`。内存复核：原图的 `EP-09`、`EP-10` 明钉 `DRW-0001.rev25`，报告给 rev30 时返回 `False`；仅删除两个入口的 `ref`，或仅删除两个 `ref.revision`，重算材料摘要后，同一绑定均返回 `True`，无 finding。另外，非法 `depends_on=["DRW-0001:T01"]` 也被解析成 `([], True)`。最小修法：按入口形状区分本地入口与引用入口，引用必须有合法 revision；任务依赖复用 `drawing_schema.dependency_ref`。任一项不可解析就从匹配正文恢复，否则拒绝。
- **被订阅的图纸入口缺必填字段仍等价。** `src/codist/slice_digest.py:283`。从真实 `DRW-0002.rev23` 的 `EP-01` 删除 `kind`，订阅该入口并比较两份相同残本，实得 `slice_equal`；`kind` 是 `src/codist/drawing_schema.py:366` 的必填字段。最小修法：组成摘要前，按对应版本及入口形状校验订阅行，不用“字段存在才复制”代替校验。
- **未知 schema 被当作已知版本判等。** `src/codist/slice_digest.py:35`、`src/codist/slice_digest.py:191`、`src/codist/slice_digest.py:193`。将真实 PRD rev34、ARCH rev25 的 schema 分别改为 `codist/prd@999`、`codist/arch@999`，相同残本均返回 `slice_equal`；ARCH 的 `validate_read` 对同一输入返回 `E_ARCH_SCHEMA`。最小修法：只分派到明确支持的历史或当前 schema，未知版本返回不可核。

**P2**
- **枚举字段错型会中断评审，而非返回拒绝判据。** `src/codist/slice_digest.py:206`。真实 `REQ-01.origin=[]` 导致 `TypeError: unhashable type: 'list'`，没有 `PinVerdict`。最小修法：`origin`、`role`、`status` 在集合成员判断前先验字符串类型，错型统一返回 `missing_subscribed_item`。
- **后置否定仍会被拆成技术候选。** `src/codist/slice_digest.py:226`。`portalocker; flock/fcntl rejected` 被解析为 `portalocker` 和 `flock`；仅订阅 `flock`、只改 `reason`，实得 `slice_changed`。最小修法：先识别后置否定所覆盖的候选组，再拆 `/`；加入该切片负例。

**P3**
- 无。

**已核实**
- 已登记消费图的同版 ARCH 路径核对正文身份并重算 hash：`src/codist/drawing_registry.py:433`、`src/codist/review_checks.py:239`。真实 `DRW-0001.rev28` 仅改投影 schema 后，重算 hash 不等于登记值，要求正文时返回 `None`。
- PRD 缺 `origin`、`verify` 为字符串、ARCH 组件 `req_refs=[]` 三个指定反例均实得 `missing_subscribed_item`。整列 `architecture.entrypoints` 缺失且无匹配正文时也已拒绝。两个原技术名负例在 `tests/test_slice_digest.py:1294`，独立复核均为 `slice_equal`。
- **当前树实跑：** `tests.test_slice_digest` 为 **7 ERROR**，`tests.test_slice_digest_backfill` 为 **1 ERROR**，均因只读环境无可写临时目录，不是断言失败。`dispatch/M7B/T2-FIX4/report.md:49` 的 8/8 是 worker 收据，不是本轮结果。未改文件、Git 或生产门禁，未跑全量套件。

P0=0 P1=3 P2=2 P3=0  
CONCLUSION: fail