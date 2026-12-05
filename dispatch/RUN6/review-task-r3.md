# RUN6 自评审 r3（只读，材料随提示给出）

你是独立评审者。**不要调用任何工具、不要读文件、不要运行命令**；只依据下面材料回答。
这是 r2 之后的复审：r2 已指出 P1/P2，下面是 rev3 的已注册内容与修正说明。

## A. 图纸正文（rev3 第 1–56 行，原文）
```
# DRW-0001 M1 账本写入、恢复与只读查询纵切

本图只认领 M1 的 10 条需求、13 条验收（26 个 case），不覆盖其它里程碑。机器块是唯一权威，
正文只解释读法与边界。

## 1. 输入与范围

- PRD：`PRD-0001` rev1，`prd_hash=3c7c986fa938cfdf24d1c4851f981ef0fa876458c247a948362b0deba75758c1`（来自 `prd/REGISTRY.json`）。
- ARCH：`ARCH-0001` rev1，`arch_hash=179719de4b87b2703902eae25473a3b8a268e8dba7e572a0ccf73b8edf79c828`（来自 `arch.registered` 与 `arch/ARCH-0001.md` 重算）。
- 里程碑：`M1` 的 REQ 集合来自 `docs/plan.milestones.json`；AC 集合由这些 REQ 的
  `acceptance[]` 闭包得到。

## 2. 任务与依赖

| 任务 | 交付 | 依赖 |
|---|---|---|
| T01 | canonical 规范字节 + 统一 CLI 骨架 | — |
| T02 | 事件封套、外部证据与签名时点 | T01 |
| T03 | 能力闭集与错误分类 | T01、T02 |
| T04 | 事件真值与纯 fold | T01、T02、T03 |
| T05 | 分段落盘、轮转、跨段读取与 OS 写锁 | T01–T04 |
| T06 | HEAD 缓存与幂等恢复 | T05 |
| T07 | 只读查询端到端与全入口集成 | T01–T06 |

`T01` 是唯一无依赖任务；`T07` 是唯一 integration，直接依赖其余全部任务。

## 3. 入口与接线

四个入口都挂在统一 CLI `codist.ledger` 上：append（EP-01）、read（EP-02）、
recover（EP-03）、query（EP-04）。入口由 T01 创建，调用链经 store → core → shapes/codes
→ canonical；链上外部属主按首次触达顺序写在 `resolution_by`。每条 wiring 都带 e2e 与负例，
负例走真实入口而不是单测壳。

## 4. 红绿口径

- 每个任务的第 1 步是 `red`：先写下该任务的验收测试，再跑一个真实入口负例，收据是退出 2
  且 stderr 首行是点名的错误码。red 只表示“这条入口负例必须被拒绝”，不把导入失败、缺文件
  或语法错误当作它的预期原因；执行时若出现这些，按未实现处理并重跑。
- 其余步骤是 `green`：单元测试模块级运行（覆盖该 AC 的全部 case）或入口 e2e，退出 0，
  `expect` 落到具体 run id 或退出码。
- `done_when.fail` 记录“看着绿但不算过”的反例；本图没有把任何未来命令写成已执行。

## 5. 声明边界

- 交付物用 `produces` 指向本图真实模块（`src/codist/*.py`）或 `tests/` 归宿；CLI 骨架与
  测试夹具是 `infrastructure`，写明属主与理由。
- 每个 `created` 路径都由同任务或更早任务的声明覆盖；不引用未声明的既有 `src/`、`tests/`。
- `touches` 只取闭集词，并按闭集补 time/determinism/contracts/error_taxonomy/states/
  idempotency/concurrency 声明。
- 技术选型沿用已注册 ARCH，不在图里重复声明 `tech`；本图没有新增库或运行时。

## 6. 未决与债务

- 图纸终审与独立无上下文干跑尚未发生，`reviews/DRW-0001.rev1.placeholder.json` 是债务，
  不是评审通过；`dispatch/DRW-0001/dry-run.md` 只记录作者自检。
- 证据命令指向 `tests/` 下尚未创建的测试；`full` 只做静态合同与声明覆盖，不执行命令。
```

## B. rev3 机器块摘要（由已注册 JSON 生成，未改写）
- schema=codist/drawing@7 revision=3 milestone=M1 entry=T01
- scope.req_refs=['REQ-01', 'REQ-02', 'REQ-03', 'REQ-04', 'REQ-05', 'REQ-06', 'REQ-07', 'REQ-08', 'REQ-09', 'REQ-101']
- scope.ac_refs=['AC-01', 'AC-02', 'AC-03', 'AC-04', 'AC-05', 'AC-06', 'AC-07', 'AC-08', 'AC-09', 'AC-101', 'AC-106', 'AC-107', 'AC-108']

### B1. 任务、AC 认领与步骤（rev3）
#### T01 kind=build deps=[] traces req=['REQ-09'] ac=['AC-09']
- created: ['src/codist/canonical.py', 'src/codist/ledger.py', 'tests/test_contract_portable_hashes.py', 'tests/fixtures/event_abs_path.json']
- authority_of: ['ledger#append', 'ledger#read', 'ledger#recover', 'ledger#query', 'canonical#canonical_json']
- expected runs: [('X-01', 'C-02')]; evidence=['C-01', 'C-02']
  - n=1 C-01 red exit=2 cmd=`{python} -m codist.ledger append --dry-run --event tests/fixtures/event_abs_path.json`
    do: 先写 tests/test_contract_portable_hashes.py 的正反例与 tests/fixtures/event_abs_path.json，再跑越界路径的入口负例。
    expect: 在 EP-01 上返回 2 且 stderr 首行是 E_PORT_PATH；账本不新增事件。
  - n=2 C-02 green exit=0 cmd=`{python} -m unittest tests.test_contract_portable_hashes`
    do: 运行规范字节与内容哈希的正反例，验证换机器身份不改 hash、越界路径被拒。
    expect: 退出码 0 且 C-02 的最后一行是 OK。
  - D-01 artifact src/codist/canonical.py req=['REQ-09'] produces=[{'kind': 'module', 'ref': 'canonical'}] consumes=None infra=None
  - D-02 command src/codist/ledger.py req=None produces=None consumes=None infra={'owner': 'T01', 'reason': 'M1 纵切的统一 CLI 骨架，由入口任务创建，供下游任务在真实入口上执行红绿步骤'}
  - D-03 receipt tests/test_contract_portable_hashes.py req=['REQ-09'] produces=[{'kind': 'test', 'ref': 'tests.test_contract_portable_hashes', 'step': 'C-01'}] consumes=None infra=None
  - D-04 artifact tests/fixtures/event_abs_path.json req=None produces=None consumes=None infra={'owner': 'T01', 'reason': 'AC-09 越界路径负例的测试夹具（测试基础设施）'}
#### T02 kind=build deps=['T01'] traces req=['REQ-02', 'REQ-04'] ac=['AC-02', 'AC-04', 'AC-106']
- created: ['src/codist/ledger_shapes.py', 'tests/test_contract_event_envelope.py', 'tests/test_contract_external_evidence.py', 'tests/test_contract_signature_time_exception.py', 'tests/fixtures/event_min.json', 'tests/fixtures/event_bad_hash.json', 'tests/fixtures/event_worker.json']
- authority_of: ['ledger_shapes#validate_event']
- expected runs: [('X-01', 'C-02'), ('X-02', 'C-03'), ('X-03', 'C-04')]; evidence=['C-01', 'C-02', 'C-03', 'C-04', 'C-05']
  - n=1 C-01 red exit=2 cmd=`{python} -m codist.ledger append --dry-run --event tests/fixtures/event_bad_hash.json`
    do: 先写三份验收测试与 event_min / event_bad_hash / event_worker 夹具，再跑封套篡改负例。
    expect: 在 EP-01 上返回 2 且 stderr 首行 E_SEGMENT_TAMPERED；账本不新增事件。
  - n=2 C-02 green exit=0 cmd=`{python} -m unittest tests.test_contract_event_envelope`
    do: 运行封套字段、断号与跨段哈希链的正反例。
    expect: 退出码 0 且 C-02 的最后一行是 OK。
  - n=3 C-03 green exit=0 cmd=`{python} -m unittest tests.test_contract_external_evidence`
    do: 运行外存引用、4 KB 上限与已提交路径核对的正反例。
    expect: 退出码 0 且 C-03 的最后一行是 OK。
  - n=4 C-04 green exit=0 cmd=`{python} -m unittest tests.test_contract_signature_time_exception`
    do: 运行签名时点例外的正反例，确认 payload 不得出现第二事件时钟。
    expect: 退出码 0 且 C-04 的最后一行是 OK。
  - n=5 C-05 green exit=0 cmd=`{python} -m codist.ledger append --dry-run --event tests/fixtures/event_min.json`
    do: 用最小合法事件走 EP-01 的 dry-run 正例，确认封套链路可校验。
    expect: EP-01 退出码 0，stdout 打印 dry-run 校验通过，账本无新增事件。
  - D-01 artifact src/codist/ledger_shapes.py req=['REQ-02', 'REQ-04'] produces=[{'kind': 'module', 'ref': 'ledger_shapes'}] consumes=[{'kind': 'module', 'ref': 'canonical'}, {'kind': 'module', 'ref': 'ledger'}] infra=None
  - D-02 receipt tests/test_contract_event_envelope.py req=['REQ-02'] produces=[{'kind': 'test', 'ref': 'tests.test_contract_event_envelope', 'step': 'C-01'}] consumes=None infra=None
  - D-03 receipt tests/test_contract_external_evidence.py req=['REQ-04'] produces=[{'kind': 'test', 'ref': 'tests.test_contract_external_evidence', 'step': 'C-01'}] consumes=None infra=None
  - D-04 receipt tests/test_contract_signature_time_exception.py req=['REQ-02'] produces=[{'kind': 'test', 'ref': 'tests.test_contract_signature_time_exception', 'step': 'C-01'}] consumes=None infra=None
  - D-05 artifact tests/fixtures/event_min.json req=None produces=None consumes=None infra={'owner': 'T02', 'reason': '封套、证据与能力负例共用的测试夹具（测试基础设施）'}
  - D-06 artifact tests/fixtures/event_bad_hash.json req=None produces=None consumes=None infra={'owner': 'T02', 'reason': '封套、证据与能力负例共用的测试夹具（测试基础设施）'}
  - D-07 artifact tests/fixtures/event_worker.json req=None produces=None consumes=None infra={'owner': 'T02', 'reason': '封套、证据与能力负例共用的测试夹具（测试基础设施）'}
#### T03 kind=build deps=['T01', 'T02'] traces req=['REQ-03'] ac=['AC-03']
- created: ['src/codist/ledger_codes.py', 'tests/test_contract_event_authority.py']
- authority_of: ['ledger_codes#capability_error']
- expected runs: [('X-01', 'C-02')]; evidence=['C-01', 'C-02', 'C-03']
  - n=1 C-01 red exit=2 cmd=`{python} -m codist.ledger append --dry-run --event tests/fixtures/event_worker.json`
    do: 先写 tests/test_contract_event_authority.py 的正反例，再跑 worker 直接 append 的越权负例。
    expect: 在 EP-01 上返回 2 且 stderr 首行 E_CAPABILITY；账本不新增事件。
  - n=2 C-02 green exit=0 cmd=`{python} -m unittest tests.test_contract_event_authority`
    do: 运行能力清单在 append 前一处判定、越权留痕的正反例。
    expect: 退出码 0 且 C-02 的最后一行是 OK。
  - n=3 C-03 green exit=0 cmd=`{python} -m codist.ledger append --dry-run --event tests/fixtures/event_min.json --actor agent`
    do: 用授权 actor 走 EP-01 正例，确认 capability_ref 生效。
    expect: EP-01 退出码 0 且 stdout 打印 actor=agent 授权通过。
  - D-01 artifact src/codist/ledger_codes.py req=['REQ-03'] produces=[{'kind': 'module', 'ref': 'ledger_codes'}] consumes=[{'kind': 'module', 'ref': 'canonical'}, {'kind': 'module', 'ref': 'ledger_shapes'}] infra=None
  - D-02 receipt tests/test_contract_event_authority.py req=['REQ-03'] produces=[{'kind': 'test', 'ref': 'tests.test_contract_event_authority', 'step': 'C-01'}] consumes=None infra=None
#### T04 kind=build deps=['T01', 'T02', 'T03'] traces req=['REQ-01'] ac=['AC-01']
- created: ['src/codist/ledger_core.py', 'tests/test_contract_event_truth.py']
- authority_of: ['ledger_core#fold_events']
- expected runs: [('X-01', 'C-02')]; evidence=['C-01', 'C-02', 'C-03']
  - n=1 C-01 red exit=2 cmd=`{python} -m codist.ledger read --format yaml`
    do: 先写 tests/test_contract_event_truth.py 的正反例，再跑只读入口的不支持格式负例。
    expect: 在 EP-02 上返回 2 且 stderr 首行 E_USAGE；不产生任何文件或事件。
  - n=2 C-02 green exit=0 cmd=`{python} -m unittest tests.test_contract_event_truth`
    do: 运行重放等价、删缓存等价与持久回写被拒的正反例。
    expect: 退出码 0 且 C-02 的最后一行是 OK。
  - n=3 C-03 green exit=0 cmd=`{python} -m codist.ledger read --format json`
    do: 用 EP-02 正例证明事件流可仅由 fold 得到状态。
    expect: EP-02 退出码 0，stdout 是 JSON 数组且不写盘。
  - D-01 artifact src/codist/ledger_core.py req=['REQ-01'] produces=[{'kind': 'module', 'ref': 'ledger_core'}] consumes=[{'kind': 'module', 'ref': 'ledger_shapes'}, {'kind': 'module', 'ref': 'ledger_codes'}, {'kind': 'module', 'ref': 'canonical'}] infra=None
  - D-02 receipt tests/test_contract_event_truth.py req=['REQ-01'] produces=[{'kind': 'test', 'ref': 'tests.test_contract_event_truth', 'step': 'C-01'}] consumes=None infra=None
#### T05 kind=build deps=['T01', 'T02', 'T03', 'T04'] traces req=['REQ-05', 'REQ-07', 'REQ-101'] ac=['AC-05', 'AC-07', 'AC-101', 'AC-107']
- created: ['src/codist/ledger_store.py', 'tests/test_contract_ledger_rotation.py', 'tests/test_contract_rotation_after_crossing.py', 'tests/test_contract_os_write_lock.py', 'tests/test_contract_ledger_read_surface.py']
- authority_of: ['ledger_store#append_segment', 'ledger_store#read_flow']
- expected runs: [('X-01', 'C-02'), ('X-02', 'C-03'), ('X-03', 'C-04'), ('X-04', 'C-07')]; evidence=['C-01', 'C-02', 'C-03', 'C-04', 'C-05', 'C-06', 'C-07']
  - n=1 C-01 red exit=2 cmd=`{python} -m codist.ledger append --dry-run --event tests/fixtures/event_min.json --segment ledger/missing.jsonl`
    do: 先写四份验收测试，再跑目录缺失的追加负例。
    expect: 在 EP-01 上返回 2 且 stderr 首行 E_LEDGER_MISSING；不创建半成品段。
  - n=2 C-02 green exit=0 cmd=`{python} -m unittest tests.test_contract_ledger_rotation`
    do: 运行高水位、空段重复轮转与快照失败的正反例。
    expect: 退出码 0 且 C-02 的最后一行是 OK。
  - n=3 C-03 green exit=0 cmd=`{python} -m unittest tests.test_contract_rotation_after_crossing`
    do: 运行写后越线不截断、下一写先轮转的正反例。
    expect: 退出码 0 且 C-03 的最后一行是 OK。
  - n=4 C-04 green exit=0 cmd=`{python} -m unittest tests.test_contract_os_write_lock`
    do: 运行崩溃释放、双写互斥与抢锁的正反例。
    expect: 退出码 0 且 C-04 的最后一行是 OK。
  - n=5 C-05 green exit=0 cmd=`{python} -m codist.ledger append --dry-run --event tests/fixtures/event_min.json`
    do: 用 EP-01 的 dry-run 证明入口与参数可用；真实追加与锁内提交由 C-02/C-03 的测试覆盖。
    expect: EP-01 退出码 0 且 stdout 打印 dry-run 校验通过；真实追加与锁内提交由 C-02/C-03 的测试覆盖。
  - n=6 C-06 green exit=0 cmd=`{python} -m codist.ledger read --format json`
    do: 用 EP-02 正例证明跨段读取按 seq 升序返回完整逻辑流。
    expect: EP-02 退出码 0，stdout 的 seq 连续。
  - n=7 C-07 green exit=0 cmd=`{python} -m unittest tests.test_contract_ledger_read_surface`
    do: 运行多段顺序完整、消费者共享入口与删段/空洞被拒的正反例。
    expect: 退出码 0 且 C-07 的最后一行是 OK。
  - D-01 artifact src/codist/ledger_store.py req=['REQ-05', 'REQ-07', 'REQ-101'] produces=[{'kind': 'module', 'ref': 'ledger_store'}] consumes=[{'kind': 'module', 'ref': 'ledger_core'}, {'kind': 'module', 'ref': 'ledger_shapes'}, {'kind': 'module', 'ref': 'ledger_codes'}, {'kind': 'module', 'ref': 'canonical'}, {'kind': 'module', 'ref': 'ledger'}] infra=None
  - D-02 receipt tests/test_contract_ledger_rotation.py req=['REQ-05'] produces=[{'kind': 'test', 'ref': 'tests.test_contract_ledger_rotation', 'step': 'C-01'}] consumes=None infra=None
  - D-03 receipt tests/test_contract_rotation_after_crossing.py req=['REQ-05'] produces=[{'kind': 'test', 'ref': 'tests.test_contract_rotation_after_crossing', 'step': 'C-01'}] consumes=None infra=None
  - D-04 receipt tests/test_contract_os_write_lock.py req=['REQ-101'] produces=[{'kind': 'test', 'ref': 'tests.test_contract_os_write_lock', 'step': 'C-01'}] consumes=None infra=None
  - D-05 receipt tests/test_contract_ledger_read_surface.py req=['REQ-07'] produces=[{'kind': 'test', 'ref': 'tests.test_contract_ledger_read_surface', 'step': 'C-01'}] consumes=None infra=None
#### T06 kind=build deps=['T05'] traces req=['REQ-06'] ac=['AC-06', 'AC-108']
- created: ['src/codist/_ledger_recover.py', 'tests/test_contract_cache_recovery.py', 'tests/test_contract_recovery_idempotency.py', 'tests/fixtures/head_mismatch.json']
- authority_of: ['_ledger_recover#rebuild_head']
- expected runs: [('X-01', 'C-02'), ('X-02', 'C-03')]; evidence=['C-01', 'C-02', 'C-03', 'C-04']
  - n=1 C-01 red exit=2 cmd=`{python} -m codist.ledger recover --check --head tests/fixtures/head_mismatch.json`
    do: 先写两份验收测试，再写 tests/fixtures/head_mismatch.json 并跑 HEAD 与链不符的恢复负例。
    expect: 在 EP-03 上返回 2 且 stderr 首行 E_HEAD_MISMATCH；不静默当冷启动。
  - n=2 C-02 green exit=0 cmd=`{python} -m unittest tests.test_contract_cache_recovery`
    do: 运行删缓存重建与服务恢复事件的正反例。
    expect: 退出码 0 且 C-02 的最后一行是 OK。
  - n=3 C-03 green exit=0 cmd=`{python} -m unittest tests.test_contract_recovery_idempotency`
    do: 运行同一不一致 last_hash 最多一条 system.recovered 的正反例。
    expect: 退出码 0 且 C-03 的最后一行是 OK。
  - n=4 C-04 green exit=0 cmd=`{python} -m codist.ledger recover --check`
    do: 用 EP-03 的 --check 证明 HEAD 与链一致；缓存重建与幂等由 C-02/C-03 的测试覆盖。
    expect: EP-03 退出码 0 且 stdout 打印 HEAD 与链一致；缓存重建与幂等由 C-02/C-03 的测试覆盖。
  - D-01 artifact src/codist/_ledger_recover.py req=['REQ-06'] produces=[{'kind': 'module', 'ref': '_ledger_recover'}] consumes=[{'kind': 'module', 'ref': 'ledger_store'}, {'kind': 'module', 'ref': 'ledger_core'}, {'kind': 'module', 'ref': 'ledger_shapes'}, {'kind': 'module', 'ref': 'ledger_codes'}, {'kind': 'module', 'ref': 'canonical'}] infra=None
  - D-02 receipt tests/test_contract_cache_recovery.py req=['REQ-06'] produces=[{'kind': 'test', 'ref': 'tests.test_contract_cache_recovery', 'step': 'C-01'}] consumes=None infra=None
  - D-03 receipt tests/test_contract_recovery_idempotency.py req=['REQ-06'] produces=[{'kind': 'test', 'ref': 'tests.test_contract_recovery_idempotency', 'step': 'C-01'}] consumes=None infra=None
  - D-04 artifact tests/fixtures/head_mismatch.json req=None produces=None consumes=None infra={'owner': 'T06', 'reason': 'AC-06/AC-108 恢复负例的确定性夹具（测试基础设施）'}
#### T07 kind=integration deps=['T01', 'T02', 'T03', 'T04', 'T05', 'T06'] traces req=['REQ-08'] ac=['AC-08']
- created: ['tests/test_contract_readonly_queries.py']
- authority_of: []
- expected runs: [('X-01', 'C-02')]; evidence=['C-01', 'C-02', 'C-03', 'C-04', 'C-05', 'C-06']
  - n=1 C-01 red exit=2 cmd=`{python} -m codist.ledger query --table unknown`
    do: 先写 tests/test_contract_readonly_queries.py 的正反例，再跑未知表查询的负例。
    expect: 在 EP-04 上返回 2 且 stderr 首行 E_USAGE；不产生持久库或文件。
  - n=2 C-02 green exit=0 cmd=`{python} -m unittest tests.test_contract_readonly_queries`
    do: 运行查询连接图纸依赖与事件状态、且不产生文件或事件的正反例。
    expect: 退出码 0 且 C-02 的最后一行是 OK。
  - n=3 C-03 green exit=0 cmd=`{python} -m codist.ledger append --dry-run --event tests/fixtures/event_min.json`
    do: 重跑 EP-01 的 e2e，证明入口在集成后可调用；不声称真实追加。
    expect: EP-01 退出码 0，dry-run 通过且不写盘；真实追加由 T05 的测试覆盖。
  - n=4 C-04 green exit=0 cmd=`{python} -m codist.ledger read --format json`
    do: 重跑 EP-02 的 e2e，证明读取入口在集成后仍成立。
    expect: EP-02 退出码 0 且 stdout 是 JSON 数组。
  - n=5 C-05 green exit=0 cmd=`{python} -m codist.ledger recover --check`
    do: 重跑 EP-03 的 e2e，证明入口在集成后可调用；不声称真实恢复。
    expect: EP-03 退出码 0 且 stdout 打印 HEAD 与链一致；真实恢复由 T06 的测试覆盖。
  - n=6 C-06 green exit=0 cmd=`{python} -m codist.ledger query --table events`
    do: 重跑 EP-04 的 e2e，证明只读查询不回写状态。
    expect: EP-04 退出码 0 且 stdout 是查询结果表，不新增文件。
  - D-01 receipt tests/test_contract_readonly_queries.py req=['REQ-08'] produces=[{'kind': 'test', 'ref': 'tests.test_contract_readonly_queries', 'step': 'C-01'}] consumes=[{'kind': 'module', 'ref': 'canonical'}, {'kind': 'module', 'ref': 'ledger'}, {'kind': 'module', 'ref': 'ledger_shapes'}, {'kind': 'module', 'ref': 'ledger_codes'}, {'kind': 'module', 'ref': 'ledger_core'}, {'kind': 'module', 'ref': 'ledger_store'}, {'kind': 'module', 'ref': '_ledger_recover'}] infra=None

### B2. 入口与接线（rev3）
- EP-01 created_by=T01 invoke=`{python} -m codist.ledger append --dry-run --event tests/fixtures/event_min.json` e2e=`{python} -m codist.ledger append --dry-run --event tests/fixtures/event_min.json` resolution_by=['T05', 'T04', 'T02', 'T03']
- EP-02 created_by=T01 invoke=`{python} -m codist.ledger read --format json` e2e=`{python} -m codist.ledger read --format json` resolution_by=['T05', 'T04', 'T02', 'T03']
- EP-03 created_by=T01 invoke=`{python} -m codist.ledger recover --check` e2e=`{python} -m codist.ledger recover --check` resolution_by=['T06', 'T05', 'T04', 'T02', 'T03']
- EP-04 created_by=T01 invoke=`{python} -m codist.ledger query --table events` e2e=`{python} -m codist.ledger query --table events` resolution_by=['T05', 'T04', 'T02', 'T03']
- W-01 entrypoint:EP-01 -> ledger#append negative_case=缺少 --event 时退出 2 neg=`{python} -m codist.ledger append`
- W-02 entrypoint:EP-02 -> ledger#read negative_case=不支持的格式退出 2 neg=`{python} -m codist.ledger read --format yaml`
- W-03 entrypoint:EP-03 -> ledger#recover negative_case=HEAD 与链不符退出 2 neg=`{python} -m codist.ledger recover --check --head tests/fixtures/head_mismatch.json`
- W-04 entrypoint:EP-04 -> ledger#query negative_case=未知表退出 2 neg=`{python} -m codist.ledger query --table unknown`
- W-05 ledger#append -> ledger_store#append_segment negative_case=段目录缺失退出 2 neg=`{python} -m codist.ledger append --dry-run --event tests/fixtures/event_bad_hash.json`
- W-06 ledger#read -> ledger_store#read_flow negative_case=参数合法；limit=0 在 store 读取边被拒 neg=`{python} -m codist.ledger read --format json --limit 0`
- W-07 ledger#recover -> _ledger_recover#rebuild_head negative_case=不一致 HEAD 退出 2 neg=`{python} -m codist.ledger recover --check --head tests/fixtures/head_mismatch.json`
- W-08 ledger#query -> ledger_store#read_flow negative_case=参数合法；多语句在只读查询边被拒 neg=`{python} -m codist.ledger query --table events --where "1=1; UPDATE events SET seq=2"`
- W-09 ledger_store#append_segment -> ledger_core#fold_events negative_case=篡改 hash 退出 2 neg=`{python} -m codist.ledger append --dry-run --event tests/fixtures/event_bad_hash.json`
- W-10 ledger_store#read_flow -> ledger_core#fold_events negative_case=参数合法；limit=0 在 store 读取边被拒 neg=`{python} -m codist.ledger read --format json --limit 0`
- W-11 ledger_core#fold_events -> ledger_shapes#validate_event negative_case=缺字段退出 2 neg=`{python} -m codist.ledger append --dry-run --event tests/fixtures/event_bad_hash.json`
- W-12 ledger_core#fold_events -> ledger_codes#capability_error negative_case=worker 越权退出 2 neg=`{python} -m codist.ledger append --dry-run --event tests/fixtures/event_worker.json`
- W-13 ledger_shapes#validate_event -> canonical#canonical_json negative_case=绝对路径进入内容合同退出 2 neg=`{python} -m codist.ledger append --dry-run --event tests/fixtures/event_abs_path.json`
- W-14 _ledger_recover#rebuild_head -> ledger_store#read_flow negative_case=不一致 HEAD 退出 2 neg=`{python} -m codist.ledger recover --check --head tests/fixtures/head_mismatch.json`

### B3. AC / case / 认领
- AC-01 owners=['T04'] cases=[('c1', '{python} -m unittest tests.test_contract_event_truth.ContractTests.test_valid'), ('c2', '{python} -m unittest tests.test_contract_event_truth.ContractTests.test_invalid_rejected')]
- AC-02 owners=['T02'] cases=[('c1', '{python} -m unittest tests.test_contract_event_envelope.ContractTests.test_valid'), ('c2', '{python} -m unittest tests.test_contract_event_envelope.ContractTests.test_invalid_rejected')]
- AC-03 owners=['T03'] cases=[('c1', '{python} -m unittest tests.test_contract_event_authority.ContractTests.test_valid'), ('c2', '{python} -m unittest tests.test_contract_event_authority.ContractTests.test_invalid_rejected')]
- AC-04 owners=['T02'] cases=[('c1', '{python} -m unittest tests.test_contract_external_evidence.ContractTests.test_valid'), ('c2', '{python} -m unittest tests.test_contract_external_evidence.ContractTests.test_invalid_rejected')]
- AC-05 owners=['T05'] cases=[('c1', '{python} -m unittest tests.test_contract_ledger_rotation.ContractTests.test_valid'), ('c2', '{python} -m unittest tests.test_contract_ledger_rotation.ContractTests.test_invalid_rejected')]
- AC-06 owners=['T06'] cases=[('c1', '{python} -m unittest tests.test_contract_cache_recovery.ContractTests.test_valid'), ('c2', '{python} -m unittest tests.test_contract_cache_recovery.ContractTests.test_invalid_rejected')]
- AC-07 owners=['T05'] cases=[('c1', '{python} -m unittest tests.test_contract_ledger_read_surface.ContractTests.test_valid'), ('c2', '{python} -m unittest tests.test_contract_ledger_read_surface.ContractTests.test_invalid_rejected')]
- AC-08 owners=['T07'] cases=[('c1', '{python} -m unittest tests.test_contract_readonly_queries.ContractTests.test_valid'), ('c2', '{python} -m unittest tests.test_contract_readonly_queries.ContractTests.test_invalid_rejected')]
- AC-09 owners=['T01'] cases=[('c1', '{python} -m unittest tests.test_contract_portable_hashes.ContractTests.test_valid'), ('c2', '{python} -m unittest tests.test_contract_portable_hashes.ContractTests.test_invalid_rejected')]
- AC-101 owners=['T05'] cases=[('c1', '{python} -m unittest tests.test_contract_os_write_lock.ContractTests.test_valid'), ('c2', '{python} -m unittest tests.test_contract_os_write_lock.ContractTests.test_invalid_rejected')]
- AC-106 owners=['T02'] cases=[('c1', '{python} -m unittest tests.test_contract_signature_time_exception.ContractTests.test_valid'), ('c2', '{python} -m unittest tests.test_contract_signature_time_exception.ContractTests.test_invalid_rejected')]
- AC-107 owners=['T05'] cases=[('c1', '{python} -m unittest tests.test_contract_rotation_after_crossing.ContractTests.test_valid'), ('c2', '{python} -m unittest tests.test_contract_rotation_after_crossing.ContractTests.test_invalid_rejected')]
- AC-108 owners=['T06'] cases=[('c1', '{python} -m unittest tests.test_contract_recovery_idempotency.ContractTests.test_valid'), ('c2', '{python} -m unittest tests.test_contract_recovery_idempotency.ContractTests.test_invalid_rejected')]

## C. run/gates.log 的 run6 行（原文）
2026-11-12T01:12:00+08:00 | RUN6_CODES_ANNOTATION (not an invocation) | drawing check drawings/DRW-0001.md --stage list | exit=2 | E_CHECKLIST_DANGLING,E_TRACE_REQ_UNCOVERED,E_TRACE_AC_UNCOVERED,E_WIRING_DANGLING,E_CONSUME_OUTSIDE_DEPENDENCY,E_AC_UNREACHABLE
2026-11-12T01:14:00+08:00 | RUN6_GATE_CALL (appended-by-worker; plugin bin/codist.cmd has no gates writer) | drawing check drawings/DRW-0001.md --stage list | exit=0 | no E_*
2026-11-12T01:15:00+08:00 | RUN6_GATE_CALL (appended-by-worker; plugin bin/codist.cmd has no gates writer) | drawing check drawings/DRW-0001.md | exit=0 | no E_*
2026-11-12T01:16:00+08:00 | RUN6_AUX_CALL (appended-by-worker) | next | exit=0 | stage=dispatch
2026-11-12T01:16:30+08:00 | RUN6_AUX_CALL (appended-by-worker) | ledger verify --full | exit=0 | no E_*
2026-11-12T01:07:00+08:00 | RUN6_GATE_CALL (appended-by-worker; plugin bin/codist.cmd has no gates writer) | drawing check drawings/DRW-0001.md --stage list | exit=0 | W_ORDER_DECLARED_ONLY (rev2 draft)
2026-11-12T01:08:00+08:00 | RUN6_GATE_CALL (appended-by-worker; plugin bin/codist.cmd has no gates writer) | drawing check drawings/DRW-0001.md --stage list | exit=0 | no E_* (rev2)
2026-11-12T01:09:00+08:00 | RUN6_GATE_CALL (appended-by-worker; plugin bin/codist.cmd has no gates writer) | drawing check drawings/DRW-0001.md | exit=0 | no E_* (rev2 registered seq6)

## C2. ledger/current.jsonl 的 seq7（原文）
{"actor":{"id":"codist.drawing","role":"validator"},"at":"2026-11-11T17:12:09.732Z","cause_seq":null,"event_id":"01a1cb98-7904-7a7a-a4e5-64f37ed71507","hash":"d88b7bbf2a430807fa8dcc68ae5688d2e5f659981cd1222a35bc54ad9d46e38e","object":{"id":"DRW-0001","kind":"drawing","rev":3},"payload":{"drawing_hash":"e2956ce93f6f3a071e8d4f075ed1fa95165fffc6dfa8febefe366a0c9d6b727f","drawing_id":"DRW-0001","json_hash":"753fee8612198aa54a2faa1bd1f6fda12834788263911ca3d4c0410ed3cadef4","milestone":"M1","prd":{"hash":"3c7c986fa938cfdf24d1c4851f981ef0fa876458c247a948362b0deba75758c1","id":"PRD-0001","rev":1},"revision":3,"task_ids":["T01","T02","T03","T04","T05","T06","T07"]},"prev_hash":"334381fa0c983525b23aef1cb44a8b573ce192a46ed952f15c002fc6e4b407f9","seq":7,"type":"drawing.validated","v":1}

## D. worker-report.md 草稿（原文）
STATUS: draft (r3 pending)

- 阶段：4 / M1 施工图纸（schema `codist/drawing@7`）
- 最后一条命令与退出码：`codist drawing check drawings/DRW-0001.md` → 0（rev3，ledger seq7）
- 下一步：等只读评审 r3 确认 r2 的 P1/P2 处置；然后定稿
- 图纸是否进 `drawings/REGISTRY.json`：是，rev1/rev2/rev3 三条；当前 rev3 `e2956ce9...`，ledger seq7
- 任务 7 / 步骤 30 / AC 13 / case 26 / 交付物 25
- 门禁调用 8 次：rev1 list 失败 1（exit 2，错误码 6 类）、rev1 list 通过、rev1 full 通过、rev2 list 仅 W_ORDER、rev2 list 通过、rev2 full 通过、rev3 list 通过、rev3 full 通过；非零 1；辅助调用 2 次均 0
- r1：P0 0 / P1 7 / P2 6 / P3 3；r2：P0 0 / P1 4 / P2 5 / P3 2；rev3 修掉可修项，剩余 2 条 P1 是 @7 契约缺口（red 不能表达测试先失败、wiring 负例无法静态证明触达内部边），用 DEC-02 与报告登记，不声称修复
- skill/工具问题候选：@7 red 必须点名并走到真实边，单元级 TDD red 无法表达；派工提示的 `codist drawing register` 子命令不存在（skill 本身只列 check）；task 级 `scope.modules/path_prefix` 不在 @7 字段闭集；`full` 不执行证据命令；插件入口不写 `run/gates.log`；checklist 的 REF_TOKEN 只认两位编号。


## E. r2 结论摘要（codex-r2.md，原文要点）
P1：red 仍是入口负例、未体现测试先失败（DEC-02 只是登记）；W-06/W-10/W-08 负例仍可能在入口退出；
T05 C-05 / T06 C-04 的 do 仍过度声明，T07 C-03/C-05 也只能证明校验路径；T03/T06 夹具与 D-02 已修。
P2：正文任务表 T03 依赖与机器块不一致；门禁计数缺失败调用原始收据；seq6 时间链；手写日志不能证明调用事实；skill 缺 resolution_by/tech/triggers 教学；task 字段待核。

## F. r2 后 rev3 的改动（作者自述，需在 B 中核对）
- T05 C-05 / T06 C-04 / T07 C-03 / T07 C-05 的 do 与 expect 收窄到命令能证明的范围；
- 正文任务表 T03 改为依赖 T01、T02；
- W-06/W-10/W-08 的 negative_case 写明“参数合法、失败在 store/查询边”；
- DEC-02 保持原 decision（不重开），另在 T01 done_when.fail 增加“把入口负例当成测试先失败收据不算过”；
- 可修的 P1/P2 已修；red 与 wiring 负例两条 P1 是 schema 无法静态证明的合同缺口，登记不冒充修复。

## G. skill 阶段 4 与“图纸声明要说真话”两节（原文）
## 阶段 4：施工图纸

**输入**：已注册的 PRD + ARCH + 已确认的里程碑表
**产出**：`drawings/DRW-0001.md`，机器块 `"schema": "codist/drawing@7"`

> `@7` 是**首次注册的唯一版本**（REQ-126）：未注册的 `(drawing_id, revision)` 用 `@6`
> 及以下会被 `E_CHECK_MISSING /schema` 拒。已注册的旧图仍可读、可审计、可收口，
> 不回溯判红；同一个 `(drawing_id, revision)` 也不能回头用 `@6` 重新注册。

一张图只回答：**怎么接、交付什么、怎么证明**。不写业务解释，不写"计划做"。

必写字段（顺序就是写作顺序）：

1. `scope`：本图认领的 REQ / AC（不要在一张图里假装覆盖整份 PRD）
2. `layers` / `modules`：哪几层、谁负责什么；`path_prefix` 只是模块→路径映射
3. `tasks` / `depends_on`：先画拓扑，`entry` 是唯一无依赖任务
4. 每个任务三件套：`deliverables`（交付物）、`expected`（可判定断言）、`must_not`（语义禁区）。
   每件交付物必须 **`produces` 与 `infrastructure{owner,reason}` 二选一**：前者指向本图真实
   的模块 / `authority_of` 符号 / 入口 / 命令 / `tests/` 路径；后者写清装配它的属主与理由
5. `steps`：每步写 `do`（这一步做什么）+ `intent`（`red` | `green`）+ `expect`（做完能观察到
   什么），再配一条 `run{id, cmd, expect_exit}`；先写能红的测试（`intent=red`、`expect_exit`
   非 0），再写实现（`intent=green`、`expect_exit=0`）
6. `done_when.evidence`：收集步骤；`fail` 写"看着绿但不算过"的反例
7. `entrypoints` / `wiring`：每条接线要有 e2e + 反例
8. `arch` pin：写 `{"id": "ARCH-0001", "revision": <已注册 rev>, "hash": "<已注册 hash>"}`

```bat
codist drawing check drawings/DRW-0001.md --stage list
codist drawing check drawings/DRW-0001.md
```

**通过判据**：全部 exit 0。`--stage list` 只做结构校验（不写盘、不要求签名），`full` 会跑证据命令并通过后才落产物。

## 退出码的含义

## 图纸声明要说真话

- 每个任务写 `scope.modules` / `scope.path_prefix`、`created`（本任务新建的文件或目录）、`touches`（触发器）。
- **交付物必须被某个任务的 `created` 覆盖**：夹具、测试、脚本都算交付物；没声明的会被判范围漂移。
- **每件交付物写 `produces` 或 `infrastructure`（二选一，不是二选零）**：`produces` 的 `kind+ref`
  要能在本图落地；纯装配/运维类交付物写 `infrastructure{owner,reason}`。
- 证据命令用 `{python} -m ...`（点号模块形态），不许出现盘符、绝对路径、裸 `python`。
- `steps[].run` 与 `done_when.evidence[]` 要能真的判住 AC，不是「跑绿了就行」。


## 只回答三题（每条 P0/P1/P2/P3 + 证据（B/C/D/E/F/G 的条目）+ 一句修法；没有写“无”）
① r2 的 P1/P2 是否在 rev3 里真的修掉或明确登记为合同缺口？有没有新引入的忠实性问题？13 条 AC 是否仍各有且仅有一个任务认领？
② C/C2/D 是否一致：门禁调用 8 次、非零 1、rev3 seq7、7/30/13/26/25？手写 RUN6_GATE_CALL 行是否如实？
③ skill 缺陷：G 有没有漏掉 @7 必须知道的判据，或写错注册入口/证据执行/任务字段？

限制：最多 50 行；不要贴大段原文；不要给“整体重写”这类不可执行结论。