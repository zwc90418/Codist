# T01 派工提示（DRW-0001 rev18）

你是本任务的 worker。只做下面这一件事，做完交回执；不要顺手做别的任务。

工作目录就是执行器 `-C` 指定的**隔离副本根**。副本里没有 `.git`、没有 `dispatch/`；所有命令都在副本根执行。产物与回执里**不要写**任何绝对路径、盘符、主机名。

## 0. 开工前先确认三件事

1. `python -V` 必须报 3.12.x（本机 `python` 就是 3.12.9）。不是就停下，按第 10 节 `propose(fix-only)`。
2. 设 `PYTHONPATH=src`（相对副本根，Windows 也可用 `;` 分隔的等价写法），然后确认 `python -m codist.ledger` 能启动、`python -m unittest discover -s tests -t .` 能跑。
3. 读 `drawings/DRW-0001.md` 里 T01 的机器块与 `drawings/DRW-0001.rev18.json` 作为对照。**合同以本提示为准；两者冲突时按第 10 节 `propose(repair)`，不要自己选一个执行。**

## 1. 任务身份

- 图纸：`DRW-0001` **rev18**，`drawing_hash = 61b0b084dc25dd0788065cc2eb46409f6ae882f4f4759ac5ef2b5c92f42ea74f`
- PRD：`PRD-0001` **rev6**，`prd_hash = 4e3a6f6e9c64eab0a3d27ed87960de18c795ef328627d44f80e00053dffe9c85`
- 任务：`T01`「跨段读取面、切段与 HEAD」，`kind = build`，前置 `prd_registered(PRD-0001,6)`
- scope：`REQ-01`、`REQ-04`、`REQ-47`、`REQ-50`；`AC-01`、`AC-06`、`AC-63`、`AC-66`

## 2. 权威文件与禁区

**只读，一个字都不许改**：`drawings/`、`prd/`、`ledger/`、`docs/`、`AGENTS.md`、`skills/`、`dispatch/`（副本里本来就没有 dispatch）。

**只许改**：
- `src/codist/ledger.py`、`src/codist/ledger_codes.py`、`src/codist/ledger_core.py`、`src/codist/ledger_store.py`
- `tests/` 下本任务交付的测试文件（D-08、D-09、D-10、D-11、D-13）
- `tests/fixtures/replay/`、`tests/fixtures/tampered/`、`tests/fixtures/no-ledger/`

**`import_only`（7 个文件，只许改 import 行，且必须是完整单行）**：
`src/codist/drawing.py`、`src/codist/milestones.py`、`src/codist/prd.py`、`src/codist/prd_consistency.py`、`tests/test_drawing_contract.py`、`tests/test_prd_checks.py`、`tests/test_prd_register.py`

第 8 个 `tests/test_ledger.py` 还要把 HEAD 断言迁到 `last_hash`（含旧格式用例）；它靠“测试文件随模块属主”（REQ-51 rev6）算已声明，但**仍然只许改与 HEAD 断言、import 相关的行**，不许重写整个文件。

**绝对禁止**：
- 改 `plan_model.py`（归 T04）。
- 改任何已归档段的内容；用主机时间或绝对路径决定段号；写后超过 100% 时截断或回滚。
- `ledger.py` 重导出符号，或被任何模块 import；`ledger_core` 依赖 `ledger_store` 或 `ledger`。
- 跑 `git`、联网、`pip install`、改 `AGENTS.md`。
- 用 `|| true`、`; echo`、改 `expect_exit` 等方式把失败“变绿”。

## 3. 模块与边界

| 模块 | 层 | 文件 | 职责 |
|---|---|---|---|
| `ledger` | cli | `src/codist/ledger.py` | 只做 argparse、退出码、`{code}: {detail}` 输出 |
| `ledger_codes` | domain | `src/codist/ledger_codes.py` | 拒绝码闭集与 fix 文案 |
| `ledger_core` | domain | `src/codist/ledger_core.py` | 封套、`EVENT_TYPES`、`allowed_roles`、链校验、切段判定（纯函数） |
| `ledger_store` | io | `src/codist/ledger_store.py` | 段枚举与跨段读取、append、HEAD、归档、rotate |

依赖方向：`cli → {domain, io}`，`io → domain`；**domain 不得依赖 io / cli**。

## 4. 入口与接线

| 入口 | invoke | 超时 |
|---|---|---|
| `EP-01` | `python -m codist.ledger rotate --force [--root PATH]` | 30s |
| `EP-02` | `python -m codist.ledger verify --full [--root PATH]` | 120s |

| 接线 | from → to | 正例 | 负例 |
|---|---|---|---|
| `W-01` | `EP-01 → ledger#main` | `rotate --force --root tests/fixtures/replay` 退 0 | 不带子命令退 3 + `E_USAGE` |
| `W-02` | `ledger#main → ledger_store#rotate` | 同上 | `--root tests/fixtures/no-ledger` 退 2 + `E_LEDGER_MISSING`，不造空段 |
| `W-03` | `EP-02 → ledger#main` | `verify --full` 退 0 | `verify --bogus` 退 3 + `E_USAGE` |
| `W-04` | `ledger#main → ledger_store#verify` | `verify --full` 退 0 | `--root tests/fixtures/tampered` 退 2 + `E_SEGMENT_TAMPERED`，点名段与 seq |
| `W-05` | `ledger_store#verify → ledger_core#verify_chain` | 同上 | 链在同一段内断开退 2 且指出 seq，不许跳过继续 |

## 5. 步骤（严格按顺序，逐条真跑，记录真实退出码）

每条命令把 `{python}` 换成 `python`；不许调换顺序、不许跳过。每一步都记下**实际退出码**与关键输出（尤其 stderr 首行）。

| n | id | 动作 | 命令 | 期望退出 |
|---|---|---|---|---|
| 1 | `C-00` | 落基线：**写任何新测试之前**跑一次全量 discover，把用例 id 排序写进 `tests/baseline-ids.txt` | `python -m unittest discover -s tests -t .` | 0 |
| 2 | `C-01` | 写跨段读取、rotate、HEAD、拒绝码的对抗测试（先红） | `python -m unittest tests.test_ledger_split` | 1 |
| 3 | `C-02` | 实现读取面、rotate、HEAD，并让 CLI 长出来 | `python -m codist.ledger rotate --force --root tests/fixtures/replay` | 0 |
| 4 | `C-03` | 复跑第 2 步那份测试，必须转绿 | `python -m unittest tests.test_ledger_split` | 0 |
| 5 | `C-04` | 实现追加路径的高水位判定并跑水线测试 | `python -m unittest tests.test_watermark` | 0 |
| 6 | `C-05` | 切段后跑一次全量校验 | `python -m codist.ledger verify --full --root tests/fixtures/replay` | 0 |
| 7 | `C-06` | 拿篡改夹具验拒绝路径 | `python -m codist.ledger verify --full --root tests/fixtures/tampered` | 2 |
| 8 | `C-07` | 验分层与导入面 | `python -m unittest tests.test_layers tests.test_ledger_read` | 0 |
| 9 | `C-08` | 全量回归，确认拆分没弄坏既有调用方 | `python -m unittest discover -s tests -t .` | 0 |
| 10 | `C-09` | 不带子命令必须被当成用法错误 | `python -m codist.ledger` | 3 |
| 11 | `C-10` | 未知旗标必须被当成用法错误，且与校验拒绝区分开 | `python -m codist.ledger verify --bogus` | 3 |
| 12 | `C-11` | 对基线：基线里每条 id 都在且通过，比较器负例自测也通过 | `python -m unittest tests.test_baseline_gate` | 0 |

补充判据：

- `C-01` 的红必须来自“功能未实现”，不能是测试文件自身语法错。回执里贴出失败那几行的 traceback，证明点名的是未实现的符号；若你认为这与 `done_when.fail` 的“导入失败也算失败”冲突，按第 10 节 `propose(fix-only)`，不要自己改判据。
- `C-02` 第一次跑时 `tests/fixtures/replay` 的 `current.jsonl` 必须非空（3 条已注册事件），因此必须真的产生新段；**空实现退出 0 但没有新段 = 假绿，不许交**。之后重复执行时 current 可能为空，按 REQ-50 视为幂等。
- `C-06` 的 stderr 首行必须含 `E_SEGMENT_TAMPERED`，并点名段名与 seq。
- `C-09`/`C-10` 的 3 是“用法错误”，必须与校验拒绝的 2 分开；argparse 默认的 2 要改掉。

## 6. 交付物

| id | 路径 / 名称 | 要求 |
|---|---|---|
| `D-01` | `ledger_store#events / last` | `events()` 按 seq 升序读全部段；seq 空洞、段重名、段缺失一律硬失败并报 `E_SEGMENT_TAMPERED`，不许跳过或吞掉；不校验哈希链。`last()` 返回最后一条或 `None` |
| `D-02` | `codist.ledger rotate --force` | ①`current.jsonl` 改名为 `archive/segment-<首seq，六位零填充>.jsonl` ②新建空 current ③原子替换 HEAD。空 current → 0、不产生新段、不改 HEAD；`ledger/` 不存在或 `current.jsonl` 缺失 → 2（`E_LEDGER_MISSING`），不造空段；崩在①与②之间由 T02 的 recover 补建，rotate 不自作主张 |
| `D-03` | `ledger/HEAD.json` | 固定 5 键 `schema/segment/first_seq/last_seq/last_hash`，键排序、LF、原子替换，无时间戳/主机名/绝对路径。`segment` 是**链尾所在段**的相对路径（通常 `current.jsonl`；rotate 归档后指向 `archive/segment-<首seq六位>.jsonl`），必须真实存在且含 `last_seq/last_hash`。旧格式（`seg/head_hash/snapshot_seq`）与缺键当缓存缺失：静默重建，不写事件 |
| `D-04` | `Ledger.append` 高水位切段 | 追加前若当前段用量已达上限 90%（8 MiB 或 20000 条任一）就先切段再写；写后超 100% 也照常写完，不截断不回滚；跨段后 seq 连续、`prev_hash` 接得上前一段段尾 |
| `D-05` | `codist.ledger verify --full` | 按 seq 升序扫全部段、跨段校验 `prev_hash`；拒绝时 stderr 首行是 `E_SEGMENT_TAMPERED` 或 `E_HEAD_MISMATCH` 加段名与 seq；只读，不写事件 |
| `D-06` | `src/codist/ledger.py` | 只做 argparse 与退出码；不重导出；拒绝时打印 `{code}: {detail}`；用法错误 3，校验拒绝 2。把 `prd.py`、`drawing.py`、`milestones.py`、`prd_consistency.py` 与 4 个测试文件的 import 改到 `ledger_store`/`ledger_core`（`EVENT_TYPES`、`allowed_roles`、`CapabilityError` 的属主是 `ledger_core`）；把 `test_ledger.py` 的 HEAD 断言迁到 `last_hash`（含旧格式用例） |
| `D-07` | `tests/fixtures/replay/`、`tests/fixtures/tampered/`、`tests/fixtures/no-ledger/` | replay：含 3 条已注册事件的账本根，写盘类 CLI 步骤都指向它（重复执行时 current 可能为空，按 REQ-50 视为幂等）。tampered：两个段（current + `archive/segment-000001.jsonl`），归档段里改过一条事件的 `prev_hash`。no-ledger：没有 `ledger/` 的目录，靠 `.gitkeep` 入库 |
| `D-08` | `tests/test_layers.py` | 只查本任务模块：`ledger.py` 不被任何模块 import；`ledger_core` 不 import 文件系统与 `ledger_store`；`ledger_store` 不 import `ledger`；`ledger_codes` 只放码表，除 `__future__` 外不 import 模块；命中 HEAD 时不得退化成全量读取（用计数器断言） |
| `D-09` | `tests/test_ledger_read.py` | 切段前后同一消费者读取结果逐字相同；缺段、重名、seq 空洞三种输入都报 `E_SEGMENT_TAMPERED`；此文件就是 AC-63 的收据 |
| `D-10` | `src/codist/ledger_codes.py` | 登记 `E_LEDGER_MISSING`/`E_SEGMENT_TAMPERED`/`E_HEAD_MISMATCH`/`E_CAPABILITY`，每个带 fix；配 `tests/test_ledger_codes.py`；`E_USAGE` 留 `ledger.py`，不进任何码表；**不要动 PRD 的 `codes.py`** |
| `D-11` | `tests/test_ledger_split.py`、`tests/test_watermark.py` | C-01/C-03 的收据是 `test_ledger_split`（跨段读取、rotate、HEAD、空段幂等、current 缺失为 2、拒绝码），C-04 的收据是 `test_watermark`；都由本任务交付 |
| `D-12` | `tests/baseline-ids.txt` | 写任何新测试**之前**先跑一次全量 discover，把用例 id 排序落进本文件（rev15 登记时的 245 条）。只许新增、不许改名；确需改名的在文件末尾写 `rename: <旧id> -> <新id>` |
| `D-13` | `tests/test_baseline_gate.py` | 只加载并运行基线清单里的 245 个 id（排除自己在内），全部通过才算过；另带负例自测——缺一条 id、或未登记的改名，比较器必须 fail。只读，不许自己写基线 |

## 7. 机器断言

| id | 断言 | 由哪步证明 |
|---|---|---|
| `X-01` | rotate 后 archive 多 1 段且段名含首 seq、HEAD 的 `last_seq/last_hash` 不变、空段再 rotate 为 0 且不新增段；ledger 缺失为 2，ledger 在而 current 缺失也为 2（`E_LEDGER_MISSING`）且不造空段 | `C-03` |
| `X-02` | 段用量到 90% 后下一次 append 落进新段，旧段字节数不再增长；写后超过 100% 的事件完整落在段尾 | `C-04` |
| `X-03` | 篡改夹具被拒，退出 2 且 stderr 首行含 `E_SEGMENT_TAMPERED` | `C-06` |
| `X-04` | 分层与导入面断言全部通过；D-09 的三种缺段输入都被拒并带 `E_SEGMENT_TAMPERED` | `C-07` |
| `X-05` | `C-11` 退出 0：基线 id 全部在场且通过；删一条、或改名不登记，`C-11` 必须退出 1 | `C-11` |
| `X-06` | 用法错误退出 3，与校验拒绝的 2 区分得开；`C-10` 的未知旗标同为 3 | `C-09` |

## 8. 出现下列情况即视为任务未完成

- `C-01` 退出 1 但原因是测试本身写错或导入失败。
- current 非空时 `C-02` 退出 0 却没有新段（空实现假绿）；current 为空时不许因此判失败。
- `C-04` 通过但写后超过 100% 时发生截断或回滚。
- `C-06` 退出 2 但 stderr 没有 `E_SEGMENT_TAMPERED`。
- `C-08` 出现拆分前就通过、拆分后失败的用例。
- `C-11` 退出 0 但基线里少了一条 id（比对器被改成永远 0）。

## 9. 三处最容易误读（照这个理解，别自己发挥）

1. **`HEAD.segment` 是“链尾所在段”**，相对 `ledger/`：通常是 `current.jsonl`，rotate 归档后指向 `archive/segment-000007.jsonl`。它不是 `current` 这个目录名，也不是“下一个段”。
2. **空 current ≠ 缺 current**：`rotate --force` 遇到空 current 退 0、不产生新段、不改 HEAD（幂等）；`ledger/` 不存在或 `current.jsonl` 缺失退 2（`E_LEDGER_MISSING`），**不造空段**。
3. **`recover` 是 T02 的活**：本任务不许顺手实现或改它。T02 的语义是“先验链，再判 HEAD 首尾，任一侧对不上退 2；只有同 seq hash 不一致才写 `system.recovered`”。

## 10. 纪律：只申请，不自裁

- 遇到合同缺口、歧义、跑不起来的命令：**只写 `propose(repair | fix-only | continue)` + 证据**（哪条规则、哪条命令、什么输出），然后停下等指令；不要改 `drawings/`、`prd/`、`plan_model.py` 来“绕过”，也不要自己判断“这个缺口可以忽略、继续做”。
- 不确定就 propose；沉默不等于同意。
- 保持确定性：夹具事件内容固定（固定 `event_id`/`at`/hash），集合显式排序，输出 LF + UTF-8，不取墙钟、不写绝对路径。
- 每步的命令、实际退出码、关键输出都要进回执；**回执里不许出现“应该”“大概”“可能通过”**。
- 完成后不要自评 `accepted`；你只交回执，评审是下一 tick 的事。

## 11. 回执格式（用 Markdown 写到执行器 `-o` 指定的文件）

```markdown
# T01 worker 回执（DRW-0001 rev18）

- 执行器 / 模型：
- 副本根（相对描述即可，不写盘符）：
- 开始 / 结束（真实时间）：
- 开工前 / 收工后 图纸 hash、PRD rev+hash：
- 结论：completed / blocked

## 步骤表

| n | id | 命令（原样，{python}→python） | 期望退出 | 实际退出 | 通过 | 关键输出 / 备注 |
|---|---|---|---|---|---|---|

## 交付物

| id | 路径 | 状态（done/missing/partial） | 证据（测试名、命令输出摘要） |
|---|---|---|---|

## 机器断言

| id | 结果 | 证据 |
|---|---|---|

## 改动清单（相对副本根）

| 路径 | 新增/修改 | 归属（哪个 D） |
|---|---|---|

## 基线

- 全量用例数（C-00 / C-08）：
- baseline-ids.txt 条数：
- 新增测试文件与用例数：

## 提议（没有就写“无”）

- `propose(...)`：规则 / 证据 / 建议

## 未解缺口与风险

- （没有就写“无”）
```

最后一行必须是：`T01 回执结束。`
