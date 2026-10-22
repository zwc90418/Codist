# T01 派工提示（DRW-0001 rev21，主路径实现）

你是本任务的 worker。**直接在仓库根实现**，不要复制到隔离目录，不要另起 dry-run 副本。只做 T01，不要顺手做 T02/T04/T05/T06/T07/T03。

## 0. 开工前

1. `python -V` 必须是 3.12.x（本机为 3.12.9）。
2. `PYTHONPATH=src`；在仓库根执行所有命令。
3. 基线：`python -m unittest discover -s tests -t .` 应为 **245 条通过**、退出 0。
4. 可以读 `drawings/DRW-0001.md` / `drawings/DRW-0001.rev21.json` 对照，但**合同以本提示为准**；冲突时按第 12 节 `propose(repair)`，不要自己选一个执行。
5. 不要跑 `git`、不要 commit、不要联网、不要 `pip install`。

## 1. 任务身份

- 图纸：`DRW-0001` **rev21**，`drawing_hash = 9b893d82ef2d491104d3354ab516af5d0d1b569b0c2321686a3cce7d5b7b85cb`
- PRD：`PRD-0001` **rev8**，`prd_hash = 38f4e15cec7505876f3051e16eae72594a5c0ad18ddfad6a2717b60549aeed9e`
- 任务：`T01`「跨段读取面、切段与 HEAD」，`kind = build`，前置 `prd_registered(PRD-0001,8)`
- scope：`REQ-01`、`REQ-04`、`REQ-47`、`REQ-50`、`REQ-54`、`REQ-51`；`AC-01`、`AC-06`、`AC-63`、`AC-66`、`AC-70`、`AC-67`
- 本任务 **14 项交付 / 13 步（C-00…C-12）**

## 2. 权限与禁区

**`authority_of`（可按符号改）**：
`ledger#main`、`ledger_store#rotate`、`ledger_store#verify`、`ledger_store#events`、`ledger_core#verify_chain`、`ledger_core#allowed_roles`、`prd#main`、`prd#_full`、`ledger_codes#spec`

**`import_only`（只许改 import 行，且必须是完整单行）**：
`src/codist/drawing.py`、`src/codist/milestones.py`、`src/codist/prd_consistency.py`、`tests/test_drawing_contract.py`

**测试文件按“测试文件的属主是模块属主”算已声明**（`tests/test_<模块>_*.py` 按最长模块名前缀认）：
- `tests/test_ledger.py`（归 `ledger`）：可改 import 行 + 把 HEAD 断言从 `head_hash` 迁到 `last_hash`；旧格式用例落在 `test_ledger_split`。
- `tests/test_prd_checks.py`（归 `prd`）：**只改 import 行**。
- `tests/test_prd_register.py`（归 `prd`）：可改 import 行；按 D-14 改“空账本”夹具并补半账本断言。

**绝对禁止**：
- 改 `drawings/`、`prd/`、`docs/`、`ledger/`（仓库真实账本）、`skills/`、`AGENTS.md`。
- 改 `plan_model.py`（归 T04）、`plan.py`（归 T04）、`scope_drift.py`（归 T05）、`dsh_bridge.py`（归 T07）。
- 改任何已归档段的内容；用主机时间/绝对路径决定段号；写后超过 100% 时截断或回滚。
- 在 `ledger.py` 里重导出符号；任何模块 import `ledger`；`ledger_core` 依赖 `ledger_store` 或 `ledger`。
- 改 `src/codist/codes.py`（PRD 码表有计数测试）。
- 用 `|| true`、`; echo`、改 `expect_exit` 等方式把失败“变绿”。

## 3. 模块与边界

| 模块 | 层 | 文件 | 职责 |
|---|---|---|---|
| `ledger` | cli | `src/codist/ledger.py` | 只做 argparse、退出码、`{code}: {detail}` 输出 |
| `ledger_codes` | domain | `src/codist/ledger_codes.py` | 拒绝码闭集与 fix 文案 |
| `ledger_core` | domain | `src/codist/ledger_core.py` | 封套、`EVENT_TYPES`、`allowed_roles`、链校验、切段判定（纯函数） |
| `ledger_store` | io | `src/codist/ledger_store.py` | 段枚举与跨段读取、append、HEAD、归档、rotate |

依赖方向：`cli → {domain, io}`，`io → domain`；**domain 不得依赖 io / cli**。
四个旧符号 `Ledger`、`LedgerBusy`、`LedgerError`、`verify_events` 必须原样继续导出（新家 `ledger_store` / `ledger_core`），不许改名，否则“只改 import 行”的前提破掉。

## 4. 入口与接线

| 入口 | invoke | 超时 |
|---|---|---|
| `EP-01` | `python -m codist.ledger rotate --force [--root PATH]` | 30s |
| `EP-02` | `python -m codist.ledger verify --full [--root PATH]` | 120s |
| `EP-07` | `python -m codist.prd check prd/PRD-0001.md` | — |

| 接线 | from → to | 正例 | 负例 |
|---|---|---|---|
| `W-01` | `EP-01 → ledger#main` | `rotate --force --root tests/fixtures/replay` 退 0 | 不带子命令退 3 + `E_USAGE` |
| `W-02` | `ledger#main → ledger_store#rotate` | 同上 | `--root tests/fixtures/no-ledger` 退 2 + `E_LEDGER_MISSING`，不造空段 |
| `W-03` | `EP-02 → ledger#main` | `verify --full` 退 0 | `verify --bogus` 退 3 + `E_USAGE` |
| `W-04` | `ledger#main → ledger_store#verify` | 同上 | `--root tests/fixtures/tampered` 退 2 + `E_SEGMENT_TAMPERED`，点名段与 seq |
| `W-05` | `ledger_store#verify → ledger_core#verify_chain` | 同上 | 链在同一段内断开退 2 且指出 seq |
| `W-23` | `ledger_store#events → ledger_codes#spec` | 正常读取 | `verify --full --root tests/fixtures/no-ledger` 退 2 |

## 5. 步骤（严格按顺序，逐条真跑，记录真实退出码）

每条命令把 `{python}` 换成 `python`；不许调换顺序、不许跳过。

| n | id | 动作 | 命令 | 期望退出 |
|---|---|---|---|---|
| 1 | `C-00` | 落基线：**写任何新测试之前**跑一次全量 discover，把用例 id 排序写进 `tests/baseline-ids.txt` | `python -m unittest discover -s tests -t .` | 0 |
| 2 | `C-01` | 写跨段读取、rotate、HEAD 与拒绝码的对抗测试（先红） | `python -m unittest tests.test_ledger_split` | 1 |
| 3 | `C-02` | 实现读取面、rotate 与 HEAD，并让 CLI 长出来（含 prd 拒绝出口与空账本夹具，见 D-14） | `python -m codist.ledger rotate --force --root tests/fixtures/replay` | 0 |
| 4 | `C-03` | 复跑第 2 步那份测试，必须转绿 | `python -m unittest tests.test_ledger_split` | 0 |
| 5 | `C-04` | 实现追加路径的高水位判定并跑水线测试 | `python -m unittest tests.test_watermark` | 0 |
| 6 | `C-05` | 切段后跑一次全量校验 | `python -m codist.ledger verify --full --root tests/fixtures/replay` | 0 |
| 7 | `C-06` | 拿篡改夹具验拒绝路径 | `python -m codist.ledger verify --full --root tests/fixtures/tampered` | 2 |
| 8 | `C-07` | 验分层与导入面 | `python -m unittest tests.test_layers tests.test_ledger_read` | 0 |
| 9 | `C-08` | 全量回归，确认拆分没弄坏既有调用方 | `python -m unittest discover -s tests -t .` | 0 |
| 10 | `C-09` | 不带子命令必须被当成用法错误 | `python -m codist.ledger` | 3 |
| 11 | `C-10` | 未知旗标必须被当成用法错误，且与校验拒绝区分开 | `python -m codist.ledger verify --bogus` | 3 |
| 12 | `C-11` | 对基线：基线里每条 id 都在且通过，比较器负例自测也通过 | `python -m unittest tests.test_baseline_gate` | 0 |
| 13 | `C-12` | 账本结构损坏时 prd check 必须是带码拒绝，空账本仍按缓存重建 | `python -m unittest tests.test_prd_register` | 0 |

补充判据：

- `C-01` 的红必须来自“功能未实现”，不能是测试文件语法错。回执里贴 traceback，证明点名的是未实现的符号（`ledger_store.rotate/events/last/verify`、`ledger_core.verify_chain` 等）；若你认为这与“导入失败也算失败”冲突，按第 12 节 `propose(fix-only)`，不要改判据。
- `C-02` 第一次跑时 `tests/fixtures/replay` 的 `current.jsonl` 必须非空（3 条已注册事件），必须真的产生新段；空实现退出 0 但没有新段 = 假绿。之后重复执行 current 可能为空，按 REQ-50 视为幂等。
- `C-06` 的 stderr 首行必须含 `E_SEGMENT_TAMPERED`，并点名段名与 seq。
- `C-12` 必须同时覆盖：**半账本**（`ledger/` 在、`HEAD.json` 在、`current.jsonl` 缺失）→ `python -m codist.prd check ...` 退出 **2**、stderr 首行带 `E_SEGMENT_TAMPERED`，不是 traceback、不是 3；**空账本**（整个 `ledger/` 删除）→ PRD 登记事件可重建，`check` 返回 `E_REGISTRY_MISMATCH` 后重新注册成功。
- 旧 `test_missing_ledger_event_is_rebuilt` 的夹具按 D-14 改成删整个 `ledger/`（不是只删 current），保留用例 id；另补半账本断言。

## 6. 交付物

| id | 路径 / 名称 | 要求 |
|---|---|---|
| `D-01` | `ledger_store#events / last` | `events()` 按 seq 升序读全部段；seq 空洞、段重名、段缺失一律硬失败并报 `E_SEGMENT_TAMPERED`，不许跳过或吞掉；**`ledger/` 整个不存在按零事件返回**（不是缺段，否则重建路径永远走不通）；不校验哈希链。`last()` 返回最后一条或 `None` |
| `D-02` | `codist.ledger rotate --force` | ①`current.jsonl` 改名为 `archive/segment-<首seq，六位零填充>.jsonl` ②新建空 current ③原子替换 HEAD。空 current → 0、不产生新段、不改 HEAD；`ledger/` 不存在或 `current.jsonl` 缺失 → 2（`E_LEDGER_MISSING`），不造空段；崩在①与②之间由 T02 的 recover 补建，rotate 不自作主张 |
| `D-03` | `ledger/HEAD.json` | 固定 5 键 `schema/segment/first_seq/last_seq/last_hash`，键排序、LF、原子替换，无时间戳/主机名/绝对路径。`segment` 是**链尾所在段**的相对路径（通常 `current.jsonl`；rotate 归档后指向 `archive/segment-<首seq六位>.jsonl`），必须真实存在且含 `last_seq/last_hash`。旧格式（`seg/head_hash/snapshot_seq`）与缺键当缓存缺失：静默重建，不写事件 |
| `D-04` | `Ledger.append` 的高水位切段 | 追加前若当前段用量已达上限 90%（8 MiB 或 20000 条任一）就先切段再写；写后超 100% 也照常写完，不截断不回滚；跨段后 seq 连续、`prev_hash` 接得上前一段段尾 |
| `D-05` | `codist.ledger verify --full` | 按 seq 升序扫全部段、跨段校验 `prev_hash`；拒绝时 stderr 首行是 `E_SEGMENT_TAMPERED` 或 `E_HEAD_MISMATCH` 加段名与 seq；只读，不写事件 |
| `D-06` | `src/codist/ledger.py` | 只做 argparse 与退出码；不重导出；拒绝时打印 `{code}: {detail}`；用法错误 3，校验拒绝 2。把 `prd.py`、`drawing.py`、`milestones.py`、`prd_consistency.py` 与 4 个测试文件的 import 改到 `ledger_store`/`ledger_core`；把 `test_ledger.py` 的 HEAD 断言迁到 `last_hash`；旧格式用例落在 `test_ledger_split` |
| `D-07` | `tests/fixtures/replay/`、`tests/fixtures/tampered/`、`tests/fixtures/no-ledger/` | replay：含 3 条已注册事件的账本根，写盘类 CLI 步骤都指向它（重复执行时 current 可能为空，按 REQ-50 视为幂等）。tampered：两个段（current + `archive/segment-000001.jsonl`），归档段里改过一条事件的 `prev_hash`。no-ledger：没有 `ledger/` 的目录，靠 `.gitkeep` 入库。夹具里不要留下运行期 `.lock` |
| `D-08` | `tests/test_layers.py` | 只查本任务模块：`ledger.py` 不被任何模块 import；`ledger_core` 不 import 文件系统与 `ledger_store`；`ledger_store` 不 import `ledger`；`ledger_codes` 只放码表，除 `__future__` 外不 import 模块；命中 HEAD 时不得退化成全量读取（用计数器断言） |
| `D-09` | `tests/test_ledger_read.py` | 切段前后同一消费者读取结果逐字相同；缺段、重名、seq 空洞三种输入都报 `E_SEGMENT_TAMPERED`；此文件就是 AC-63 的收据 |
| `D-10` | `src/codist/ledger_codes.py` | 登记 `E_LEDGER_MISSING`/`E_SEGMENT_TAMPERED`/`E_HEAD_MISMATCH`/`E_CAPABILITY`，每个带 fix；配 `tests/test_ledger_codes.py`；`E_USAGE` 留 `ledger.py`，不进任何码表；**不要动 PRD 的 `codes.py`** |
| `D-11` | `tests/test_ledger_split.py`、`tests/test_watermark.py` | C-01/C-03 的收据是 `test_ledger_split`（跨段读取、rotate、HEAD、空段幂等、current 缺失为 2、拒绝码），C-04 的收据是 `test_watermark`；都由本任务交付 |
| `D-12` | `tests/baseline-ids.txt` | 写任何新测试**之前**先跑一次全量 discover，把用例 id 排序落进本文件（245 条）。只许新增、不许改名；确需改名的在文件末尾写 `rename: <旧id> -> <新id>` |
| `D-13` | `tests/test_baseline_gate.py` | 只加载并运行基线清单里的 245 个 id（排除自己在内），全部通过才算过；另带负例自测——缺一条 id、或未登记的改名，比较器必须 fail。只读，不许自己写基线 |
| `D-14` | `prd check` 的结构损坏出口 | `prd` 的 `main` 只加一条 except：把带码的账本拒绝转成退出 2 与首行 `{code}: {detail}`，不动校验逻辑；`tests/test_prd_register.py` 的「空账本」夹具改成删整个 `ledger/`，并补一条半账本 → 退出 2 的断言 |

## 7. 机器断言

| id | 断言 | 由哪步证明 |
|---|---|---|
| `X-01` | rotate 后 archive 多 1 段且段名含首 seq、HEAD 的 `last_seq/last_hash` 不变、空段再 rotate 为 0 且不新增段；ledger 缺失为 2，ledger 在而 current 缺失也为 2（`E_LEDGER_MISSING`）且不造空段 | `C-03` |
| `X-02` | 段用量到 90% 后下一次 append 落进新段，旧段字节数不再增长；写后超过 100% 的事件完整落在段尾 | `C-04` |
| `X-03` | 篡改夹具被拒，退出 2 且 stderr 首行含 `E_SEGMENT_TAMPERED` | `C-06` |
| `X-04` | 分层与导入面断言全部通过；D-09 的三种缺段输入都被拒并带 `E_SEGMENT_TAMPERED` | `C-07` |
| `X-05` | `C-11` 退出 0：基线 id 全部在场且通过；删一条、或改名不登记，`C-11` 必须退出 1 | `C-11` |
| `X-06` | 用法错误退出 3，与校验拒绝的 2 区分得开；`C-10` 的未知旗标同为 3 | `C-09` |
| `X-07` | 半账本上 `prd check` 退出 2 且首行带 `E_SEGMENT_TAMPERED`（不是 3）；空账本仍按缓存重建；全量 discover 与基线 gate 保持绿 | `C-12` |

## 8. 出现下列情况即视为任务未完成

- `C-01` 退出 1 但原因是测试本身写错或导入失败。
- current 非空时 `C-02` 退出 0 却没有新段（空实现假绿）；current 为空时不许因此判失败。
- `C-04` 通过但写后超过 100% 时发生截断或回滚。
- `C-06` 退出 2 但 stderr 没有 `E_SEGMENT_TAMPERED`。
- `C-08` 出现拆分前就通过、拆分后失败的用例。
- `C-11` 退出 0 但基线里少了一条 id（比对器被改成永远 0）。
- `C-12` 通过但半账本上是 traceback 或退出 3：断言只看了退出码 0 不够，必须看首行码。

## 9. 三处最容易误读

1. **`HEAD.segment` 是“链尾所在段”**，相对 `ledger/`：通常是 `current.jsonl`，rotate 归档后指向 `archive/segment-000007.jsonl`。它不是 `current` 这个目录名，也不是“下一个段”。
2. **空 current ≠ 缺 current ≠ 没有 `ledger/`**：
   - 空 current → `rotate --force` 退 0、不产生新段、不改 HEAD（幂等）。
   - `ledger/` 不存在或 `current.jsonl` 缺失 → `rotate`/`verify` 退 2（`E_LEDGER_MISSING`），不造空段。
   - `ledger/` 整个不存在时 `events()` 按零事件返回（D-01），这是 PRD 重建路径的前提；但 `verify`/`rotate` 仍是 2（W-02/W-23）。
   - `ledger/` 在、`HEAD.json` 在、`current.jsonl` 缺失 = **半账本/缺段** → `events()` 硬失败 `E_SEGMENT_TAMPERED`。
3. **`recover` 是 T02 的活**：本任务不许实现或改它；`system.recovered` 的能力登记与写入归 T02。

## 10. 旧测试与 D-14

- `tests/test_prd_register.py::RegisterTest::test_missing_ledger_event_is_rebuilt` 当前只删 `current.jsonl`、留 `HEAD.json`；在新语义下这是半账本，必须拒绝。按 D-14 把它改成**删整个 `ledger/`**，用例 id 不变，断言仍走“PRD 登记事件缺失 → 重新注册重建”。
- 在同一文件补一条半账本断言：保留 `ledger/` 与 `HEAD.json`、删 `current.jsonl`，调用 `prd.main(["check", str(path), "--root", str(root)])`，断言退出 2 且捕获的 stderr 首行含 `E_SEGMENT_TAMPERED`。
- `prd.py` 的 `main` 在通用 `except (OSError, RuntimeError)` 之前加一条 `except LedgerError as exc:`（或等价），打印 `f"{exc.code}: {exc.detail}"` 到 stderr，返回 2。不要改 `_full` 的校验逻辑，不要吞掉其他 RuntimeError。
- `test_prd_checks.py`、`test_prd_register.py`、`test_ledger.py` 的 import 迁移按“测试文件属主”算已声明；除 D-14 外不许改这些文件的实现行。

## 11. 确定性

- 夹具事件固定（固定 `event_id`/`at`/hash），集合显式排序，输出 LF + UTF-8，不取墙钟、不写绝对路径。
- `tests/fixtures/**` 里不要留 `.lock`；运行产生的锁文件在收尾时删掉。
- 回执里不许出现“应该”“大概”“可能通过”。

## 12. 纪律：只申请，不自裁

- 遇到合同缺口、歧义、跑不起来的命令：**只写 `propose(repair | fix-only | continue)` + 证据**（哪条规则、哪条命令、什么输出），然后停下等指令；不要改 `drawings/`、`prd/`、`plan_model.py` 来“绕过”，也不要自己判断“这个缺口可以忽略、继续做”。
- 不确定就 propose；沉默不等于同意。
- 完成后不要自评 `accepted`；你只交回执，评审是下一 tick 的事。

## 13. 回执格式（写到执行器 `-o` 指定的文件）

```markdown
# T01 worker 回执（DRW-0001 rev21）

- 执行器 / 模型：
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

## 改动清单（相对仓库根）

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
