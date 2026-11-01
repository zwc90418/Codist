# T09 收据：账本封套与缓存等价

> 对象：`dispatch/DRW-0002/T09`，合同 `drawings/DRW-0002.md` rev15（`drawing_hash = 3e0cc28c…`，账本 seq 61），钉 PRD-0001 rev11（现行 rev12 只加术语表）。
> 自审基线：开工时 `git rev-parse HEAD` = `d1e0881fd6f6c2a652e32cba4fbadf9bc4ba8edd`（`d1e0881`）。
> 本轮代码提交：`72a8657`（实现）、`61af07d`（测试与夹具）；收据提交 = 本文件所在提交（`git log -1`）。只本地提交，未 push、未联网、未重启 DSH。

## 0. 结论

- **D-01…D-04 全部交付，C-01…C-05 全绿（退 0）**。`ledger_core.envelope_report` 是纯函数；两个 `verify` 子模式只读；缓存两态（删 HEAD / 改坏 HEAD）在临时副本里与全量回放逐字相同、事件数不变、不追加 `system.recovered`。
- **未改 `ledger_store.py` / `ledger_codes.py` / `docs/**` / `prd/**` / `drawings/**` / `reqdiscuss/**` / 真账本**；D-03 不需要改 store 就能证明，因此**未写 proposal**。
- 全量：修前 **814 tests（10 条既有红）** → 修后 **827 tests（同一批 10 条既有红）**；新增 13 条全绿、0 skip。10 条既有红与本任务无关，见 §6；`accc802` 已归零。
- **R1 修轮（codex 评审后）**：P1「非 JSON 安全值让 CLI 崩」已修（退 2 报 `E_LEDGER_SCHEMA`），P2 收据口径已改；C-01…C-05 复跑全绿，全量 **827 → 829 tests OK / 0 skip / 0 failure**。详见 §9。
- `scope_drift` 自审：`d1e0881..61af07d` **0 条 finding**，退出 0。
- 两个封套码（`E_LEDGER_SCHEMA` / `E_PAYLOAD_TOO_LARGE`）**没有**塞进 T01 的 `ledger_codes.LEDGER_CODES`：它们登记在图纸码表 `drawing_codes.OTHER_CODES`（owner T09），由 `EnvelopeError` 携带、CLI 统一打印。理由与代价见 §8。

## 1. C 表（任务书 §2 原文命令，最终复跑）

`{python}` = `py -3.12`，`PYTHONPATH=F:\codist\src`，`PYTHONIOENCODING=utf-8`，cwd = 仓库根。

| C | 命令 | 退出码 | 首行 / 摘要 |
|---|---|---|---|
| C-01 | `{python} -m unittest tests.test_ledger_schema` | 0 | `Ran 10 tests … OK` |
| C-02 | `{python} -m codist.ledger verify --schema` | 0 | `封套 11 字段 / 31 类 / 63 事件` |
| C-03 | `{python} -m codist.ledger verify --payload-limit` | 0 | `封套 11 字段 / 31 类 / 63 事件；payload 上限 4096 字节` |
| C-04 | `{python} -m unittest tests.test_ledger_head` | 0 | `Ran 3 tests … OK` |
| C-05 | `{python} -m codist.ledger verify --full` | 0 | （无输出，语义与退出码均未变） |

### 1.1 只读证据（真仓库 `ledger/` 在 C-02/03/05 前后逐文件 SHA-256 不变）

```
current.jsonl:A9DAF004A1CBE3F527A4E7A434E5F1D184F6B7397C4BE07F6AFE05B770F42623:44857
HEAD.json:5D0CF0C8EB75299A3BDB09E7DB95F36FCC75A5DAE534124E527EED299936E501:167
ledger_unchanged=True
```

三条命令都不提交事件、不重建 HEAD、不建 `.tmp`、不抢锁；真账本仍是 63 条事件、`system.recovered` 0 条、只有一个当前段（无归档段）。

### 1.2 T10 会复用的两条负例入口（W-18 / W-19，先在本地跑过）

| 命令 | 退出码 | 首行 |
|---|---|---|
| `{python} -m codist.ledger verify --payload-limit --root tests/fixtures/ledger-payload/oversize` | 2 | `E_PAYLOAD_TOO_LARGE: 第 1 条事件 payload 5011 字节超过上限 4096` |
| `{python} -m codist.ledger verify --schema --root tests/fixtures/ledger-payload/bad-envelope` | 2 | `E_LEDGER_SCHEMA: 第 1 条事件的封套字段不完整：缺 ['cause_seq']` |

两条负例 stdout 均为空，跑完夹具目录逐文件字节不变。

## 2. 交付物与写权限

| id | 交付 | 落点 |
|---|---|---|
| D-01 | 纯函数封套报告 | `src/codist/ledger_core.py#envelope_report`（`ENVELOPE_KEYS` / `EVENT_TYPES` / `MAX_PAYLOAD_BYTES` 复用既有常量） |
| D-02 | 两个只读子模式 | `src/codist/ledger.py#main` + `_report`；`--full/--schema/--payload-limit` 互斥且必选其一 |
| D-03 | 缓存等价收据 | `tests/test_ledger_head.py`（删/坏两态在临时副本，含真账本副本；真仓库只读） |
| D-04 | 两份测试 + 两个夹具根 | `tests/test_ledger_schema.py`、`tests/test_ledger_head.py`；`tests/fixtures/ledger-payload/oversize/`、`.../bad-envelope/` |

写权限执行：`authority_of` 只用了 `ledger#main` 与 `ledger_core#envelope_report`；`created` 只新建了两个夹具根、两份测试（外加必需的 `receipt.md`，新文件）。修改的 `src/codist/ledger.py`、`src/codist/ledger_core.py` 是 `HANDOVER` 表里 T09 承接的模块（`ledger`、`ledger_core`），不是 `writes` 越权认领。

## 3. 封套与 31 类闭集的口径复述

- **11 字段**：`v`、`seq`、`event_id`、`type`、`at`、`actor`、`object`、`cause_seq`、`payload`、`prev_hash`、`hash`。判定是**集合相等**（既缺又多也拒），直接调 `ENVELOPE_KEYS`，与 `verify_chain` 同一份常量。
- **31 类闭集**：`EVENT_TYPES` 是 `ledger_core` 的冻结闭集；`envelope_report` 返回的 `type_count` 就是 `len(EVENT_TYPES)`，实现里没有 "31" 字面量。`test_report_counts_come_from_the_closed_sets` 同时锁契约值 11/31 与常量来源。
- **hash 复算**：`hash` 必须等于 `envelope_hash(event)`（除 `hash` 外全部字段的规范化 JSON 的 sha256），与 `verify_chain` 用的是**同一个函数**，不存在第二套口径。
- **payload 上限**：`len(canonical_bytes(payload))` 的 UTF-8 字节数，`MAX_PAYLOAD_BYTES = 4 * 1024`；4096 通过、4097 拒绝（测试按 `MAX_PAYLOAD_BYTES` 反推填充长度，不写死用例数字）。
- **返回值**：`{field_count, type_count, event_count}`，三个值都由传入事件与常量算出；空事件列表返回 `{11, 31, 0}`。
- **纯函数边界**：签名只有 `events` 一个参数，不打开文件、不读 HEAD、不依赖 cwd；`test_report_is_pure_and_takes_only_events` 在 `builtins.open` 与 `Path.read_text` 都被打成断言失败的上下文里调用它，并断言 `root=` 不是合法关键字。
- **两个子模式的判据**：都走 `Ledger.events()` 读**全部段**（结构 + seq 连续性由 store 负责），再交给 `envelope_report`；`HEAD` 只被 `_scan` 用于“段名在账本内且存在”的安全检查，**不拿 `last_seq`/`last_hash` 当判据**。`test_schema_mode_does_not_trust_the_head_cache` 先把 HEAD 的 `last_seq`/`last_hash` 改坏（`verify --full` 因此报 `E_HEAD_MISMATCH`），`--schema` 仍按 3 条全量段退 0。
- **成功输出**：`封套 11 字段 / 31 类 / 63 事件`（payload 模式追加 `；payload 上限 4096 字节`）。失败：stdout 为空，stderr 首行 `{code}: {detail}`，退出 2。

## 4. 缓存等价的两态证据（D-03 / AC-02 机器半）

比较口径（`tests/test_ledger_head.py`）：

- **读面** = `canonical_bytes({"events": events(), "verified": verified_events()})`；`last()` 单独断言返回值；
- **全量回放** = 全部段文件（`archive/*.jsonl` 按 seq + 当前段）**原始字节按序拼接**；再与读面事件的规范化逐行字节比对；
- **事件数不变** = `len(events())` 与期望条数比较（夹具 3 条、真账本副本 `count`）；段文件逐字节不变，且 `full_replay` 与读面逐行规范化字节相等（已含行数一致）；
- **不追加** = 段文件 SHA/字节逐文件不变，且 `system.recovered` 计数前后相等（夹具与真账本副本都是 0）。

| 态 | 怎么造 | 证据 |
|---|---|---|
| 删掉 HEAD | 夹具 `seed(split=True)` 先**显式写出** HEAD（断言文件在），再 `head_path.unlink()` | 读面/全量回放逐字相同、3 条不变、`verify()` 仍退 0 且**不重建** HEAD（目录快照逐文件不变）；随后 `last()` 显式重建，HEAD = `{schema, segment=尾段名, first_seq=1, last_seq=3, last_hash=链尾}`，事件流逐字节不变 |
| 改坏 HEAD | 同上，把 HEAD 的 `last_seq` 改 2、`last_hash` 改 `f*64`、`first_seq` 改 2（三个 subTest） | 先断言 `verify --full` 报 `E_HEAD_MISMATCH`（证明缓存**真的**与链尾不符，且该命令只读）；读面/全量回放仍逐字相同、事件数与段字节不变、`system.recovered` 仍 0；`last()` 重建后 `last_seq`/`last_hash` 回到链尾 |
| 真账本副本 | `shutil.copytree(repo/ledger → temp/ledger)`（63 条、HEAD last_seq 63），两态都在副本里做；干净 checkout 无 HEAD 时先 `last()` 显式重建 | 两种态下读面与全量回放逐字相同、63 条不变、`system.recovered` 条数不变；删 HEAD 后 `verify()` 退 0 且不重建副本的缓存 |

## 5. 自审：scope_drift（§6 配方）

基线 `d1e0881` → worker 提交 `61af07d`（代码 + 测试 + 夹具，共 6 files / +486 / -4）。

```powershell
git worktree add F:\codist-t09-base d1e0881
git diff --output=F:\codist-t09-base\t09.diff d1e0881 HEAD
cd F:\codist-t09-base
py -3.12 -m codist.scope_drift check --diff t09.diff --drawing drawings/DRW-0002.md --task T09 --root .
git worktree remove F:\codist-t09-base --force
```

结果：**退出 0，0 条 finding**（diff 31480 bytes；自审后已移除 worktree）。

- 两个 `src/codist/*.py` 改动由 `HANDOVER`（`ledger` / `ledger_core` → `DRW-0002/T09`）承接；
- 两份 `tests/test_ledger_*.py` 由“模块测试最长前缀”派生到 `ledger`（T09）；
- 两份夹具由本任务 `created` 目录认领；`receipt.md` 是 `dispatch/` 下新文件，按 `judge_file` 的新增分支放行，不进代码自审 diff。

## 6. 全量测试：修前 / 修后

- 修前（开工基线 `d1e0881`，未改任何文件时先跑）：`Ran 814 tests … FAILED (failures=10)`，0 skip。
- 修后（含本轮 13 条新测试）：`Ran 827 tests … FAILED (failures=10)`，0 skip；**新增 13 条全部通过**（schema 10、head 3），失败集合与修前**逐条相同**。
- 10 条既有红**不是本任务引入**，全在 PRD rev12 / 里程碑草稿 / 代签记录一侧（按任务书 §3 禁止修改的范围）：
  - `tests.test_cli_exit.CliExitTest` 5 条（`codist.milestones confirm/check` 报 `E_MS_PRD_MISMATCH`，因为 `docs/MILESTONES.draft.md` 仍钉 rev11）；
  - `tests.test_milestones_propose_prd.ProposeWithPrdFlagTest` 2 条（期望输出 `rev11`，PRD 已 rev12）；
  - `tests.test_ledger_busy.BusyCodeTest.test_milestones_returns_4_with_code`、`tests.test_ledger_busy_real.RealLockTest.test_write_entries_exit_4_under_real_lock`（milestones 先报 PRD 不匹配，到不了抢锁分支）；
  - `tests.test_contract_checklist.ManualRecordTest.test_real_file_has_twelve_records_with_valid_status`（`d1e0881` 把 AC-57 代签，真实 `dispatch/M1/manual.jsonl` 的 pending 从 3 条变 2 条）。
  - 这些属于 supervisor / T10 的 PRD rev12 收口，worker 未改其测试或产物。
- **R1 时点**：supervisor 已在 `accc802` 对齐 rev12 漂移（里程碑草稿钉 rev12、propose 断言、manual pending），上表 10 条红归零；R1 开工实跑 **827 tests OK / 0 skip**，修后见 §9。

## 7. 提交（小步，信息带 C）

| commit | 内容 |
|---|---|
| `72a8657` | T09 D-01/D-02：`envelope_report` 与 `verify --schema` / `--payload-limit` |
| `61af07d` | T09 D-04/C-01/C-04：两份收据测试与两份 `ledger-payload` 夹具 |
| `b256416` | T09 收据：C 表、口径复述、缓存两态证据、scope_drift 自审（首版） |
| `ae50d54` | T09 R1/C-01：非 JSON 安全值归 `E_LEDGER_SCHEMA`（P1）+ 两条回归 |
| `51943cc` | T09 R1 收据：P1/P2 处理、R1 复跑与全量条数（本文件） |
| 本提交 | T09 R1 收据补记：整段 scope 的声明缺口（本文件） |

## 8. 风险与债务

1. **两个封套码不在 T01 的 `LEDGER_CODES` 里**：`E_LEDGER_SCHEMA` / `E_PAYLOAD_TOO_LARGE` 已登记在 `drawing_codes.OTHER_CODES`（owner T09），但 `ledger_codes.LEDGER_CODES` 被 `tests/test_ledger_codes.py` 的“恰好 5 个码”断言锁死，且那份码表归 T01。所以 `EnvelopeError` 是独立异常（不是 `LedgerError` 子类），由 CLI 单独接住。若未来要求账本错误只有一个层级，需要 T01 扩闭集并同步改测试，属跨任务协调，不在 T09 权限内。
2. **两个子模式共用同一个报告函数**：`--schema` 也会拒超限 payload，`--payload-limit` 也会拒封套/type/hash 错。两份夹具各自只违反自己的维度，所以 W-18/W-19 的负例仍报预期码；若合同后续要求“模式严格分离”，需要给 `envelope_report` 加开关（会改 D-01 签名），属新契约。
3. **`--schema` 仍会读 HEAD 的 `segment` 字段**：那是 `Ledger._scan` 的段名安全检查；HEAD 的 `last_seq`/`last_hash` 不参与封套判定（已用改坏的 HEAD 测过）。如果 `HEAD.segment` 被改成账本外路径，`--schema` 会先报 `E_HEAD_MISMATCH` 而不是 `E_LEDGER_SCHEMA`——这是 T01 的纵深防御，未在本任务改动。
4. **CLI 调了私有 `Ledger._require_current()`**：仅为让 `--schema`/`--payload-limit` 在缺账本时与 `--full` 同报 `E_LEDGER_MISSING`（而不是“0 事件通过”）。加公开只读校验口需要改 `ledger_store`（T01），本任务不改。
5. **夹具单行约 5.3 KB**：`oversize` 事件的 payload 是 5000 个 `x`，Git 无问题；若将来把 payload 上限改小，需要同步重生成夹具（夹具的 hash 由当前口径算出）。
6. **`test_ledger_head` 依赖真账本副本**：只复制、不修改真仓库；真账本涨到多少条测试都不写死，只证明“读面 == 全量回放、条数不变、无新增 recovery”。若 `ledger/` 被整体删除，该测试会失败（仓库恒有账本，属可接受前提）。
7. **基线本身是红的（T09 首轮）**：见 §6，10 条既有失败与本任务无关，但会污染“全量绿”的收口口径；R1 时已由 `accc802` 归零（见 §9）。

## 9. R1 修轮（codex 评审：1 P1 + 1 P2）

评审结论：稳定版 codex（gpt-6-astra / high）只读评审判「不能收」；R1 只改评审点名的范围（`src/codist/ledger_core.py`、`tests/test_ledger_schema.py`、本收据），未碰 `ledger_store.py` / `ledger_codes.py` / prd / drawings / reqdiscuss / 真账本。

### 9.1 P1（阻断）非 JSON 安全值让 CLI 崩 → 已修

- **复现**：`payload` 含 `1e400`（`json.loads` 得 `inf`）或 JSON 转义的孤立代理 `\ud800` 时，`canonical_bytes` 的 `json.dumps(allow_nan=False)` / UTF-8 编码抛异常，`verify --schema` 与 `--payload-limit` 退 **1 + traceback**。
- **修法**：`envelope_report` 在 hash 复算与 payload 度量两处，把 `(TypeError, ValueError)` 转成 `EnvelopeError(code="E_LEDGER_SCHEMA")`（不写 `except Exception`；`UnicodeEncodeError` 是 `ValueError` 的子类，两处都能接住）。`--full` 路径未改：`_verify_scanned` 仍把同一份坏值归为 `E_SEGMENT_TAMPERED`。
- **回归**（`tests/test_ledger_schema.py` 新增 2 条，各覆盖两个新模式）：
  - `test_infinite_number_is_a_coded_refusal_not_a_crash`：`1e400`；
  - `test_lone_surrogate_is_a_coded_refusal_not_a_crash`：`\ud800`；
  - 每条断言 `--schema` / `--payload-limit` 均退 2、stdout 为空、无 traceback、首行 `E_LEDGER_SCHEMA: …`；同一份输入上 `--full` 仍退 2 且首行 `E_SEGMENT_TAMPERED:`。
- 四种既有坏输入（缺字段 / 未知 type / hash 不复算 / 超限 payload）与 4096/4097 边界全部保留通过（C-01 12 tests OK）。

### 9.2 P2（不阻断）收据口径与测试不符 → 已修

§4 原写「事件数不变 = 原始行数、`len(events())` 两处都断言」，与测试实际不符。实际断言是：`len(events())` 与期望条数（夹具 3 条 / 真账本副本 `count`）比较、段文件逐字节不变、`full_replay` 与读面逐行规范化字节相等；已按实际改写 §4。

### 9.3 R1 复跑

| C | 退出码 | 首行 / 摘要 |
|---|---|---|
| C-01 | 0 | `Ran 12 tests … OK`（原 10 + R1 两条） |
| C-02 | 0 | `封套 11 字段 / 31 类 / 63 事件` |
| C-03 | 0 | `封套 11 字段 / 31 类 / 63 事件；payload 上限 4096 字节` |
| C-04 | 0 | `Ran 3 tests … OK` |
| C-05 | 0 | 无输出（语义与退出码未变） |

- **全量**：R1 开工基线（`accc802`）**827 tests OK / 0 skip**；修后 **829 tests OK / 0 skip / 0 failure**（+2，即 R1 两条回归）。
- **只读**：C-02/03/05 前后真仓库 `ledger/` 逐文件 SHA-256 不变。
- **scope_drift**：代码+测试范围 `accc802..ae50d54`（5052 bytes）退出 0、0 条 finding；worktree 已移除。
- **整段口径（含收据提交）**：`accc802..51943cc`（含本文件，13102 bytes）会多 1 条 `E_OWNER_UNKNOWN dispatch/DRW-0002/T09/receipt.md`——收据在基线 `accc802` 里已存在（首版 `b256416`），而 `dispatch/**` 收据没有声明属主：首版走“新增文件”分支放行，改成修改后只能由 `created/writes/generated` 派生，T09 声明里没有收据路径（图纸不可改）。该文件由 R1 任务书明确授权，属**声明缺口**而非越界；代码与测试的全部改动仍是 0 条，登记为风险由 supervisor / 图纸修订处理。
- **提交**：`ae50d54`（R1/C-01 修复 + 回归）、`51943cc`（收据 R1 修轮）、本提交（收据补记整段 scope 口径）。

T09 回执结束。
