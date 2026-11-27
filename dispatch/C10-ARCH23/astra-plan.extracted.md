施工图纸会控制在现有预算内。`arch_register.py` 只接一处门，`arch_schema.py` 与 `ledger_shapes.py` 不动，避免把实现本身推过当前 493/489 行授权上限。
exec
"C:\\WINDOWS\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command "@'
# C10-ARCH23 ratchet 基线可实现方案

## 1. 结论

**不必升级 "'`codist/arch@5`，也不必改变 ledger 事件 schema。**

可行的最小闭合方案是把“基线内容”和“基线授权”拆成两条现有信任链。

- 基线内容使用现有 `arch.registered` 的不可变 ARCH 正文快照。快照正文的散文区增加一条严格机器标记，标记指向一份固定的 ratchet 基线快照，并记录其 SHA-256。
- 注册时使用现有的 `grant.recorded` 事件作为 operator 授权。该事件已有 supervisor-only 能力、对象版本、理由、到期时间和 `authorization`，不新增事件类型，也不改 
`ledger_shapes.py`。
- `arch check` 与 `arch register` 都只信已验证账本中的最新 ARCH 快照。工作区的 `arch/ARCH-0001.md` 只能作为候选输入，不能作为基线事实。
- `arch/ratchet.json` 变化时，必须同时满足基线差异可解释、候选 ARCH 版本带同一份基线摘要、账本中存在针对该 ARCH revision 和目标基线 hash 的有效 `grant.recorded`。单独抬 
`lines` 或自造 `capability_ref` 都不能放行。

只把 ratchet hash 写进工作区 ARCH 草稿，或只比较草稿 hash 与 `arch.registered.snapshot.sha256`，都不够。候选可以同时改草稿与 ratchet，或者伪造一条没有独立授权来源的 
`capability_ref`。因此本方案要求 `arch check` 永远从已注册快照取锚，并要求 baseline 变更有 supervisor-only 的既有授权事件。

## 2. 为什么不需要 @5

当前 `codist/arch@4` 的机器块已经允许稳定的 `current_state` 和散文正文，`arch_snapshot` 也已经把整份正文原子保存并在事件中登记 `snapshot{path,sha256}`。本方案把 
ratchet 标记放在 `codist-arch` JSON 块之外，避免改变 `content_digest` 口径，也避免给 `arch@4` 增加新机器字段。

标记格式固定为单行，示意如下。

```text
<!-- codist-ratchet-baseline@1 path=arch/ratchet-baselines/ARCH-0001.rev23.json sha256=<64 lowercase hex> -->
```

实现必须拒绝缺失、重复、路径越界、非小写 64 位 hash、标记指向的文件不存在、标记 hash 与文件字节不符。已注册 ARCH 快照的 `snapshot.sha256` 再把这条标记钉住，所以候选修改工作区散文不会改变已注册锚。

固定基线文件按 ARCH revision 命名，首份为 `arch/ratchet-baselines/ARCH-0001.rev23.json`。注册后不覆盖同一文件。内容相同的重放可复用，内容不同的覆盖必须拒绝。

`@1` 至 `@4` 继续按现有 `validate_read` 读取。历史的 `arch.registered` 事件继续使用现有 `schema: codist/arch@3` 事件 payload。新注册仍使用当前 
`codist/arch@4` 正文和现有 `arch.registered` payload。

### 不升 @5 的边界

不升版只有在下面两个条件同时成立时才闭合。

1. 新增的 prose marker 被实现为 fail-closed 的机器门，而不是文档约定。
2. ratchet 基线变更的授权必须来自已有 `grant.recorded` 事件，且事件中的规范化 `reason` 绑定目标 ARCH revision、父基线 hash、新基线 hash 和变更摘要。

如果不接受在现有 `grant.recorded.reason` 中增加严格的 ratchet 事实语法，或者要求把这些字段作为独立机器字段暴露，那么必须升级 `arch@5` 或新增 ledger payload schema。只做 
hash 比较而不加这条独立授权链不能通过本债的安全目标。

## 3. 授权事实的复用

不新增 `grant.recorded` 的字段集合。现有 payload 继续满足以下闭集。

```json
{
  "object": {"kind": "arch", "id": "ARCH-0001", "revision": 23},
  "reason": "<canonical ratchet grant record>",
  "expires_at": "<offset ISO-8601>",
  "authorization": "operator@<time-or-decision>:<reason>"
}
```

`reason` 使用规范化 JSON 字符串，解析后必须严格等于以下结构。

```json
{
  "kind": "ratchet_baseline",
  "format": 1,
  "path": "arch/ratchet-baselines/ARCH-0001.rev23.json",
  "parent_sha256": "<64 lowercase hex or null for bootstrap>",
  "sha256": "<64 lowercase hex>",
  "changes": [
    {"path": "src/codist/example.py", "from": 400, "to": 401}
  ]
}
```

数组按 path 排序，不能重复。`from` 必须等于父基线中该路径的有效额度，`to` 必须等于新基线中的额度，新增路径的 `from` 为 null。`changes` 为空只允许首份建锚或明确的同内容重钉。事件的 
`object` revision 必须等于候选 ARCH revision，`sha256` 必须等于候选基线快照字节 hash，`parent_sha256` 必须等于已注册锚的 hash。授权事件由现有 
`_CAPABILITIES` 的 supervisor-only 规则保护，过期或撤销状态按 fail-closed 处理。

每个超限条目的 `approval.capability_ref` 指向该 `grant.recorded` 的稳定事件引用，例如 `grant.recorded#<seq>`。校验器按事件 seq、对象 revision、目标 
hash 和 path 逐项核对，不能只检查字符串非空。

## 4. 文件级改动清单

| 文件 | 函数或区域 | 设计改动 | 失败码与兼容口径 |
|---|---|---|---|
| `src/codist/arch_ratchet.py` | `check`、`_valid_approval`、`check_repository`，当前约第 12–54 行 | 增加 raw UTF-8 hash、marker 
解析、固定基线快照读取、已注册 ARCH 快照选择、`grant.recorded` 解析和父子 ratchet 差异判定。`check_repository` 内部读取 
`Ledger(root).verified_events()`，不把工作区 ARCH 当锚。保持现有 `check(entries, measured, current_rev)` 的纯行数判定和 warning 文案 | 新增 `E_
ARCH_RATCHET_ANCHOR_MISSING`、`E_ARCH_RATCHET_ANCHOR_INVALID`、`E_ARCH_RATCHET_ANCHOR_HASH`、`E_ARCH_RATCHET_AUTH_MISSING`
、`E_ARCH_RATCHET_AUTH_INVALID`。旧的 `E_ARCH_RATCHET_GROWTH` 与 `W_ARCH_RATCHET_APPROVED` 保留。历史最新 ARCH 没有 marker 
时只允许已注册版本的旧读路径和一次受授权的 rev23 bootstrap |
| `src/codist/arch_register.py` | `check_block` 第 207–224 行，`register_file` 第 384–464 行 | `check_block` 继续调用 ratchet 
统一判定。`register_file` 在快照写入前增加一次 `arch_ratchet.check_registration(...)`，复用已读的 verified events。所有新逻辑放进 
`arch_ratchet.py`，这里只接线，避免越过当前 `arch_register.py` 的 493 行审批上限 | 注册与检查共享同一判据。检查失败不写快照，不追加 `arch.registered`。同 
`(arch_id, revision, arch_hash)` 重放仍返回原事件，不能重写基线快照 |
| `src/codist/arch_snapshot.py` | `_verified_block` 第 97–138 行，`registry_document` 第 141–215 行 | 保持现有 ARCH 快照字节 
hash、路径、id、revision 和 `arch_hash` 校验。若实现需要复用读取结果，只增加一个小的只读 helper，不改变 payload | 
`E_ARCH_SNAPSHOT_MISSING`、`E_ARCH_SNAPSHOT_HASH` 及 legacy `@1–@3` 行为不变 |
| `src/codist/arch_schema.py` | `SCHEMA` 第 29–39 行，`validate_read` 约第 430–459 行 | 不增加 schema，不增加顶层字段，不改变 
`content_digest`。只保留 `codist/arch@4` 为当前注册版本，`@1–@4` 仍只读兼容 | 不新增 `E_ARCH_SCHEMA` 分支。marker 语法属于 ratchet 注册门，不属于 ARCH 
JSON schema |
| `src/codist/ledger_shapes.py` | `arch.registered` 第 320–331 行、`grant.recorded` 第 274–278 行 | 不改 required/optional 
集合。使用已有 `grant.recorded` payload 闭集 | ledger payload 未知键仍拒绝。`grant.recorded.reason` 仍是字符串，ratchet 语法由 arch ratchet 
消费者做二次严格解析 |
| `src/codist/ledger_core.py` | `_CAPABILITIES` 第 110–150 行、`_validate_review_fact_payload` 第 428–456 行 | 
不改事件类型、能力表或深校验。复用 supervisor-only `grant.recorded` 和现有 offset 时间检查 | 旧 grant/review 事实照旧。非 ratchet 的 `grant.recorded` 
不被 ratchet 门误认成授权 |
| `arch/ratchet-baselines/ARCH-0001.rev23.json` | 新增首份固定快照 | 写入当前 `arch/ratchet.json` 的完整 UTF-8 字节，首份应为 46 条、5 条已有 
operator approval。快照 hash 以实际文件字节计算，不在代码中硬编码 | 同名不同字节拒绝。缺文件或 hash 不符阻塞，不使用今天的 `arch/ratchet.json` 猜历史 |
| `arch/ARCH-0001.md` 与 `arch/ARCH-0001.rev23.md` | ARCH 正文散文区 | 在 rev23 候选与注册快照中加入唯一 marker。机器块保持 rev22 的 @4 
设计内容不变，只按现有注册规则更新 revision 和 confirmation | 不用 `current_state` 扩展字段，避免改变 `arch_hash` 和评审 scope。快照 SHA 仍因散文 marker 被固定 |
| `docs/TODO.md` | C8 债务段约第 977–982、1038 行 | 实施和验收完成后，把 `D-C8-RATCHET-BASELINE` 从未做改为已清，写入 
anchor、grant、拒绝与重放证据路径。保留原始问题描述，不删除历史锚点 | 未完成实施前不改债务状态 |
| `tests/test_arch_review.py` | 现有 `check_ratchet` 表驱动测试附近 | 增加父基线差异、有效 grant、伪造 capability、过期 grant、错误 revision、错误 
hash 和旧 warning 复现 | 纯判定测试不读工作区锚以外的未登记事实 |
| `tests/test_arch_register.py` | 注册门和幂等测试附近 | 增加 bootstrap、同 revision 改内容、同内容重放、基线文件篡改、候选 ARCH marker 篡改、无 grant 注册和 
grant 绑定错误 | 拒绝路径断言账本无新增 `arch.registered` |
| `tests/test_arch_snapshot.py` | 快照验证与 rebuild 测试附近 | 增加 registered ARCH 快照 marker 缺失、快照 SHA 被改、ratchet baseline 
文件被改和孤儿快照 | 现有 snapshot 错误码与 registry rebuild fail-closed 行为不变 |
| `tests/test_arch_v4_gates.py` | ARCH 注册门反例附近 | 增加同一改动同时改 ratchet、ARCH 草稿和 marker 的反例，验证 `check` 与 `register` 
都拒绝。增加并发父版本和重复发布夹具 | 目标是证明候选不能自行取得更高额度 |
| `tests/test_arch_schema_versions.py` | schema 兼容测试附近 | 锁住 `SCHEMA == codist/arch@4`、历史 @1–@3 可读、新 marker 不改变 JSON 
schema 判定 | 不增加 @5 fixture |
| `tests/test_event_payload_shapes.py` | 现有事件闭集回归 | 只增加 ratchet grant 的合法/非法 `reason` 作为 arch 消费者测试时，不改变 
`grant.recorded` 的 shape 断言 | 全部既有事件 payload 仍逐条通过 |

实现逻辑集中在 `arch_ratchet.py` 可以把 `arch_register.py` 控制在现有 operator approval 493 行以内。预计 `arch_ratchet.py` 约 180–260 行，仍低于 
400 行阈值且不需要新增 ratchet 条目。`arch_schema.py` 保持现有 489 行，`ledger_shapes.py` 保持现有 409 行。若实现把 marker 或 grant 规则塞进 
`arch_register.py`，预计会超过 493 行，应视为设计退化并拒绝该实现。

## 5. 首次建锚

### 5.1 建锚输入

以当前工作区实际字节为准，不以设计文档中的 hash 代替命令输出。

当前只读观察值如下。

- `arch/ratchet.json` 共 46 条
- 其中 5 条有 operator approval
- 5 条 approval 上限依次为 493、489、727、808、948
- 当前文件字节数为 4793
- 当前 UTF-8 字节 SHA-256 为 `c1fc5ccf76d74b502dd02ab692a580f895a32150a2ba3c1d01ef4143a856bba4`

施工时先复制当前文件为 `arch/ratchet-baselines/ARCH-0001.rev23.json`，再计算该快照 hash。复制必须保留 UTF-8 字节和 LF 换行。首份 grant 的 
`parent_sha256` 为 null，`sha256` 为这份固定快照的实际 hash，`changes` 为空，`object` 指向 `ARCH-0001` rev23，`expires_at` 至少覆盖 rev23 
注册窗口。

### 5.2 签署和事件顺序

首份授权由 operator 通过现有 supervisor-only `grant.recorded` 写入账本。事件 payload 的 `reason` 绑定首份固定快照 hash，授权字符串写明这是 C10-ARCH23 的 
ratchet bootstrap。然后准备 ARCH rev23 候选，在散文区加入 marker，并让 marker 的 path 和 hash 与 grant 完全一致。

注册顺序如下。

1. 校验当前账本链和现有 ARCH rev22 快照。
2. 写入首份固定 ratchet 快照，若同路径已有不同字节则立即拒绝。
3. 由 supervisor 写入 bootstrap `grant.recorded`。
4. `arch check` 校验候选 marker、固定快照、grant 和当前 ratchet 字节。
5. `arch register` 原子写 `arch/ARCH-0001.rev23.md`，再追加现有形状的 `arch.registered`。
6. 用 verified events 重建 `arch/REGISTRY.json`，再重复 `arch check`。

事件必须在快照与 grant 都已经可验证后才追加。注册失败不能留下新的 `arch.registered`。固定 ratchet 快照留下的孤儿按现有 snapshot 规则只报告，不删除。

### 5.3 warning 保持

首份建锚不改变 `arch/ratchet.json` 的 46 条内容，也不改变 5 条 approval。因此 `check_ratchet` 的旧 warning 数量和 message 内容必须保持当前观察值。现有实现报告的 4 
条 `W_ARCH_RATCHET_APPROVED` 继续保留，建锚自身不新增 warning。

若实际 `arch check` 输出与上述 4 条不一致，以固定输入下的命令输出为准，并在施工收据中记录差异原因。不能通过抬 `lines`、删除条目或保留空行来凑 warning 数。

## 6. 拒绝、授权与重放

| 场景 | 期望结果 |
|---|---|
| 只把同一条 `lines` 从 400 改为 401，没有新 grant | `E_ARCH_RATCHET_GROWTH` 或更具体的 `E_ARCH_RATCHET_AUTH_MISSING`，`check` 和 
`register` 都阻塞 |
| 新增或修改 `approval.capability_ref`，引用不存在、非 `grant.recorded`、错误 ARCH revision、错误 hash、错误 path、过期或已撤销授权 | 
`E_ARCH_RATCHET_AUTH_INVALID`，不能降成 warning |
| 删除基线文件，再同名重建为 401 行，当前 ratchet hash 或固定快照 hash 不匹配 | `E_ARCH_RATCHET_ANCHOR_HASH` 或 `E_ARCH_RATCHET_GROWTH`，不能复用旧额度 |
| 同时改 `arch/ratchet.json`、工作区 ARCH 草稿和 marker，未追加 supervisor grant | 仍从已注册 ARCH 快照取父锚，拒绝候选，不信工作区 marker |
| 合法 bootstrap，包含当前 46 条和 5 条审批 | 注册成功，原有 4 条 warning 的 code、path、message 不变 |
| 合法 baseline growth，grant 绑定父 hash、新 hash、revision 和 changes | 只允许 changes 中的额度变化，实际代码超过新额度仍按原规则判定 |
| 注册同一 revision、同一 `arch_hash`、同一 snapshot | 返回已有事件，`already: true`，不重写 ARCH 快照或 ratchet baseline |
| 注册同一 revision、不同 `arch_hash` 或不同 snapshot | `E_ARCH_REVISION_REWRITTEN` 或 snapshot hash 错误，账本不追加 |
| 两个发布者并发提交同一 revision | ledger lock 保证最多一个事件。相同内容走幂等，不同内容只有一个成功，另一个拒绝 |
| 父 revision 已在读取后推进 | 在追加前重新读取 verified events。父锚不匹配时拒绝，不能丢额度或覆盖固定快照 |
| 已注册 ARCH snapshot 被改，或固定 baseline 文件被改 | `E_ARCH_SNAPSHOT_HASH` 或 `E_ARCH_RATCHET_ANCHOR_HASH`，registry rebuild 失败 |

`W_ARCH_RATCHET_APPROVED` 只表示已核的合法授权仍使现行行数判定通过。它不能成为新基线变化的授权替代物。

## 7. 验收命令和预期

当前环境没有可用的 Python 解释器，所以本轮只做静态设计，未执行命令和测试套件。施工时使用仓库约定的 Python 3.12 解释器执行以下命令。

```text
python -m codist.arch check arch/ARCH-0001.md --root . --json
python -m codist.arch register arch/ARCH-0001.md --root . --json
python -m codist.arch rebuild --root . --dry-run
python -m unittest tests.test_arch_review tests.test_arch_register tests.test_arch_snapshot tests.test_arch_v4_gates 
tests.test_arch_schema_versions tests.test_event_payload_shapes
python -m unittest discover -s tests -t .
python -m codist.ledger verify --full
python -m codist.impact check --root .
python -m codist.milestones check --root .
```

`arch check` 和 `arch register` 都必须使用同一份 ratchet 判定。注册失败时事件数量和最后一个 `arch.registered` seq 不变。注册成功后 `arch rebuild 
--dry-run` 必须能只凭 verified `arch.registered` 和 ARCH 快照重建 registry，并能再次验证 marker 指向的 ratchet baseline。

全量套件的基线预期是 3186 tests OK。ratchet 相关新增回归会使数量增加，具体增长以施工收据为准。现有 4 条 `W_ARCH_RATCHET_APPROVED` 的固定 bootstrap fixture 
必须逐字复现，当前源码的 warning 数则按实际 measured 值判定。

## 8. PRD、图纸、里程碑和 impact

本路线不改变 ARCH JSON schema，不改变 PRD pin，不改变任何模块、层、驱动、目标状态或迁移契约。首份 ARCH rev23 只增加注册快照散文 marker 和固定基线快照，机器块的 `arch_hash` 可以与 
rev22 相同。

因此不需要重签 PRD，不需要给现有图纸逐张升 revision，也不需要重钉里程碑的 ARCH pin。现有图纸的 stale 判定按已有 `drawing_arch_pin._same_content` 口径，rev22 与 
rev23 的机器内容相同时不因这次 prose-only anchor 单独产生 stale。

impact 仍要在注册前后按现有门检查。若当前 `arch_impact` 对 `(latest PRD, ARCH rev23)` 要求一条记录，写一条 `level: none` 的可复核记录，`verified_content` 
证明 rev22 与 rev23 的机器 `arch_hash` 相同，`affected.drawings`、`affected.milestones` 和 `affected.modules` 为空。不能用 `major` 或 
`minor` 记录掩盖这次没有契约变化的事实。

若后续 ratchet growth 同时改了 ARCH 机器块、模块集合、层集合或驱动约束，则按现有 `_review_scope`、impact 和下游 pin 规则处理。单纯改变 ratchet 基线且机器块 hash 
不变，不自动扩大下游影响面。

## 9. 风险和回滚

| 风险 | 处置 |
|---|---|
| prose marker 不是 JSON schema 字段，解析器写松后可能退化为文档约定 | marker 使用唯一正则、严格字段集合、路径边界和 hash 校验。缺失或重复一律 block |
| 复用 `grant.recorded.reason` 容易变成自由文本 | 只接受规范化 JSON 字符串。字段、类型、排序、父 hash、目标 hash、changes 和目标 revision 全部严格校验 |
| 候选修改工作区 ARCH 后冒充新锚 | check/register 先从 verified ledger 找父锚。新锚必须有 supervisor-only grant 绑定 exact hash，工作区 marker 
单独不能放行 |
| 固定 baseline 快照被删除或篡改 | 已注册 ARCH snapshot 的 marker hash 和 baseline 文件 hash 双重校验。缺失即拒绝 rebuild 和 register |
| 实现塞进 `arch_register.py` 造成自举越过 493 行授权上限 | 所有解析、差异和授权逻辑留在 `arch_ratchet.py`，注册入口只加一处调用 |
| rev23 失败但已经写出快照 | 快照先写是现有契约。孤儿只报告不删除，事件不追加。修复后同内容可重放 |

回滚采用现有 ARCH revision 机制，不删除任何已注册事件或 baseline 文件。

- rev23 注册失败时，保留 rev22 作为最新有效 ARCH，删除只存在于工作区的未提交候选和未被事件引用的 baseline 孤儿由 rebuild 报告。
- rev23 已注册但需要撤回时，新增 rev24，带现有 `rollback_of: 23`，机器块恢复到目标历史内容，散文区保留一个指向已存在历史 baseline 的合法 marker。`arch.registered` 
仍按现有 snapshot 规则追加。
- `@1–@4` 的读取路径永远保留。不能通过删除 marker 或覆盖历史 snapshot 回滚，因为那会破坏 append-only 事实。
- 若必须回到实施前代码，代码回滚属于发布操作，账本和 ARCH 历史仍保持只读事实。重新启用该门前应先完成 bootstrap，不能把缺 anchor 当作合法增长。

## 10. 工作量

| worker 轮次 | 内容 | 估计 |
|---|---|---:|
| R1 | `arch_ratchet` marker、baseline 快照、grant 语法和父子差异实现 | 20–40 分钟 |
| R2 | `arch_register` 接线、注册顺序、幂等和并发父版本门 | 20–40 分钟 |
| R3 | ARCH snapshot、ledger grant、ratchet 篡改与重放夹具 | 20–40 分钟 |
| R4 | bootstrap 收据、rev23 注册、impact 复核、定向测试和评审收口 | 20–40 分钟 |

预计 4 轮，80–160 分钟，不含等待 operator 写入首份 grant 和实际账本注册窗口。若现有 review gate 要求对 prose-only rev23 增加额外评审记录，计入 R4，不改变 schema 结论。

## 11. TODO 对照

| 待办或缺口 | 本设计处置 |
|---|---|
| `D-C8-RATCHET-BASELINE` 的工作区直读漏洞 | 覆盖。ratchet 读取、固定 baseline、已注册 ARCH snapshot 和 grant 授权均进入同一判定 |
| `arch@5` 版本升级 | 明确不做。现有 @4 JSON 契约足以承载 prose marker，历史 @1–@4 只读路径保留 |
| ledger 新事件或 payload schema | 明确不做。复用既有 `grant.recorded`，只对 `reason` 做 ratchet 专用严格解析 |
| 五模块读盘债 | 不属于本轮。C10 已完成，不能重新打开 |
| naive clock 债 | 不属于本轮。C10-D4 已清，不能混入 ratchet 方案 |
| ARCH rev23 前清债 | 覆盖。首份 baseline、grant、rev23 snapshot、拒绝回归和 full-suite 收据齐全后关闭 |

PLAN: done
'"'@ | Set-Content -Encoding utf8 -NoNewline dispatch/C10-ARCH23/astra-plan.md" in F:\codist
 exited 1 in 129ms:
Set-Content : ��·����F:\codist\dispatch\C10-ARCH23\astra-plan.md���ķ��ʱ��ܾ���
����λ�� ��:222 �ַ�: 6
+ '@ | Set-Content -Encoding utf8 -NoNewline dispatch/C10-ARCH23/astra- ...
+      ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: (:) [Set-Content], UnauthorizedAccessException
