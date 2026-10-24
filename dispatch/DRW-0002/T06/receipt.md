# T06 收据：doctor 环境判定与可移植性

> 结论：**T06 完成。** C-01…C-06 全绿（0/0/0/0/2/0），全量 653 → **680 tests OK / 0 skip**；`portability --all` 判据面 0 命中、冻结 36 处且单独计数；`doctor` 三态离线可复跑、任何输出都不含凭据值；`scope_drift` 自审中 T06 自己的 23 个改动文件 **0 条**（另有 1 条来自督导并发提交 `da1f482`，单独列在 §7）。

- 合同：`drawings/DRW-0002.md` rev14，`drawing_hash = 953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12`（账本 seq 60），钉 PRD-0001 rev11。
- 自审基线：**开工 HEAD `90e8b58d57e038320d3de2e296231c90768a3721`**（本收据写于 `d1a6223` 之后）。
- 环境：`{python}` = `E:\python\python.exe`（3.12.9）；`PYTHONPATH=F:\codist\src`；`PYTHONIOENCODING=utf-8`。
- 提交：`3d9290e`（doctor + credential_state + 三态夹具 + 测试）、`d1a6223`（portability + 豁免表 + 9 份文档清理 + 测试）、本收据提交。

## 1. 交付物

| id | 交付 | 落点 |
|---|---|---|
| D-01 | `{python} -m codist.doctor [--json] [--credentials PATH]` | `src/codist/doctor.py` |
| D-02 | `dsh_bridge.credential_state(path) -> "set" \| "unset"`（只读，只新增） | `src/codist/dsh_bridge.py:184` |
| D-03 | `{python} -m codist.portability check --all [--root PATH] [--paths-from FILE]` | `src/codist/portability.py` |
| D-04 | 9 份文档清理；代码/夹具必要字面量冻结 | `AGENTS.md:10` + 8 份 `docs/**` + `docs/PORTABILITY-EXEMPTIONS.json` |
| D-05 | 5 份夹具 + 2 份收据测试 | `tests/fixtures/portability/{tracked.txt,tracked-leaky.txt,leaky/}`、`tests/fixtures/dsh/credentials-no-record.yaml`、`tests/test_doctor.py`、`tests/test_portability.py` |

### doctor 口径

- 四项固定键序：`interpreter` → `package` → `repository` → `credentials`；`--json` 追加 `missing`。
- `credentials` 只出现 `set` / `unset`；文件缺失、无记录键、`DSH_HOME` 未设都归 `unset`，细节只写“file missing / record key absent / DSH_HOME unset”，**不打印路径与值**。
- 缺项：退出 **2**，stderr 打 `E_DOCTOR_MISSING: <缺什么>`；参数错误退出 **3**。
- 不联网、不建会话、不重启 DSH、不写状态文件/缓存；仓库布局按当前工作目录判（合同没有 `--root`）。

### portability 口径

- 命中码：`E_PORT_PATH`（`[A-Za-z]:[\\/]`、`\\\\server\\share`、`/mnt/`、`/home/`、`/Users/`）、`E_PORT_HOSTNAME`（`DESKTOP-…`、`*.local`、`*.lan`、`*.internal`）、`E_PORT_SECRET`（行首 `password|token|secret|api_key` 赋值、YAML `secret:`、`Authorization: Bearer …`、私钥块）。
- 输出点名 `文件:行号`；**凭据值不回显**。命中退出 **2**；参数/输入/豁免表错误退出 **3**。
- `--all` 用 `git ls-files -z`，排除 `dispatch/**`、`reqdiscuss/**`；`--paths-from` 按表内相对路径解析到 `--root`。
- 豁免表 `docs/PORTABILITY-EXEMPTIONS.json`：`schema=codist/portability-exemptions@1`；每条必须有非空 `reason`、`due=YYYY-MM-DD` 且不早于今天；重复路径、过期、非 POSIX 相对路径一律拒（3）。
- 输出分开报：`清理 n 处，冻结 m 处`。

## 2. C 表（真跑）

| C | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| C-01 | `{python} -m unittest tests.test_doctor` | **0** | `Ran 11 tests ... OK` |
| C-02 | `{python} -m unittest tests.test_portability` | **0** | `Ran 16 tests ... OK` |
| C-03 | `{python} -m unittest tests.test_doctor` | **0** | `Ran 11 tests ... OK`（离线三态 + 缺项） |
| C-04 | `{python} -m codist.portability check --all` | **0** | `清理 0 处，冻结 36 处` |
| C-05 | `{python} -m codist.portability check --paths-from tests/fixtures/portability/tracked-leaky.txt --root tests/fixtures/portability/leaky` | **2** | 6 条，见下 |
| C-06 | `{python} -m unittest tests.test_portability tests.test_doctor` | **0** | `Ran 27 tests ... OK` |

C-05 原样输出（凭据值未回显）：

```text
E_PORT_PATH absolute.txt:1 POSIX absolute path
E_PORT_PATH drive.txt:1 drive or absolute path
E_PORT_HOSTNAME host.txt:1 hostname
E_PORT_HOSTNAME host.txt:2 hostname
E_PORT_SECRET secret.txt:2 plaintext credential (value not echoed)
E_PORT_SECRET secret.txt:3 bearer credential (value not echoed)
清理 6 处，冻结 0 处
```

周围门禁（未入 evidence，仅自查）：`drawing check drawings/DRW-0002.md` 0 `pass`；`plan --check` 0；`ledger verify --full` 0；`doctor --json`（本机真宿主冒烟）0，`credentials: set`。真实宿主自检仍归 REQ-59/M2，两份测试不读真实宿主。

## 3. 条数与改动

| 项 | 值 |
|---|---|
| 修前全量（派工时） | **653 tests OK / 0 skip** |
| 修后全量 `unittest discover -s tests -t .` | **680 tests OK / 0 skip**（+27：doctor 11 + portability 16） |
| 本任务改动 | **23 files, +882 / -36**（不含督导的 `da1f482`） |
| 其中 dsh_bridge | **+14 行，仅新增 `credential_state`**；既有函数签名、返回结构、投递路径未动；`test_dsh_bridge*.py` 全绿 |
| 豁免表 | 12 条（2 个目录条目），全部 `due=2026-11-06` |
| 冻结计数 | 36 处（`E_PORT_PATH` 29 / `E_PORT_SECRET` 4 / `E_PORT_HOSTNAME` 3） |

提交拆分：

- `3d9290e` `T06 C-01/C-03`：`doctor.py`、`dsh_bridge.py`、`credentials-no-record.yaml`、`test_doctor.py`。
- `d1a6223` `T06 C-02/C-04/C-05`：`portability.py`、`test_portability.py`、5 份夹具、豁免表、`AGENTS.md` 第 10 行、8 份 docs。
- 本收据单独提交。

## 4. 文档清理：36 处

按扫描器口径（每行每码一处）在开工基线 `90e8b58` 上重算：`AGENTS.md` + 8 份 `docs/**` 共 **36 处**（**35 处盘符/绝对路径 + 1 处明文凭据占位**），清理后同口径 **0 处**。

| 文件 | 清理 | 改法 |
|---|---|---|
| `AGENTS.md` | 1 | **只改第 10 行**：`F:\dynamic_factor` → “旧项目（独立仓库 `dynamic_factor`）” |
| `docs/DSH-BRIDGE.md` | 7 | 3 个 URL 去掉 scheme（改 `host:port`）；3 个盘符路径改仓库相对/旧仓库描述；YAML 示例的 `secret:` 占位改注释 |
| `docs/HANDOFF-REV18.md` | 8 | `E:\python\python.exe` → `{python}`；`F:\codist*` → 仓库根 / `<仓库根>/src` / 上一级副本 |
| `docs/HANDOFF-REV21.md` | 2 | `F:\codist-dryrun\*` → “仓库外的 `codist-dryrun/*`” |
| `docs/HANDOFF-SUPERVISOR.md` | 6 | 仓库/解释器/`DSH_HOME`/脚本路径改仓库相对或占位；第 131 行的 URL 示例改“URL scheme”措辞 |
| `docs/HANDOFF.md` | 5 | 旧仓库路径改 `dynamic_factor` 描述；目录树根改“仓库根/”；`C:\Users\...\python.exe` 改“启动器解析出的显式解释器路径” |
| `docs/HANDOFF_TWO_MACHINES.md` | 1 | HTTPS clone 改 SSH 形式 `git@github.com:...`，旁注 HTTPS 地址 |
| `docs/KICKOFF_PROMPT.txt` | 4 | 仓库/规则/交接书/旧脚本路径改仓库相对或旧仓库描述 |
| `docs/M1-CLOSE-BRIEF.md` | 2 | 外部脚本改“仓库外 `codist-dryrun/*`”；`git clone F:\codist` 改 `git clone <仓库根>` |

**文档类 0 条进豁免表**。豁免表只覆盖代码/夹具里的必要字面量。

## 5. 逐条豁免清单（12 条）

| # | path | reason | due | 为什么是必要字面量 |
|---|---|---|---|---|
| 1 | `src/codist/drawing_codes.py` | 码表 fix 文案里的 kind 值含反斜杠，被盘符规则命中；这是已登记文案，不改码 | 2026-11-06 | `kind:\"integration\"` 的 fix 文案是码表闭集的一部分；改文案要动码表，超出 T06 |
| 2 | `src/codist/dsh_bridge.py` | DSH 协议里的 URL scheme 字面量被盘符规则命中；协议常量不可改写 | 2026-11-06 | `http://` 是 `_base()` 的协议默认值，删了签名/投递就坏；本任务只加 `credential_state` |
| 3 | `src/codist/portability.py` | 检测规则自身的正则字面量被盘符形状规则命中；规则源码不可改写 | 2026-11-06 | `Authorization:\s*Bearer` 里的 `n:\` 形状被自己的盘符规则命中；这是检测规则本体 |
| 4 | `tests/fixtures/dsh/` | DSH 离线夹具：固定假密钥与假响应；真实凭据不在此目录 | 2026-11-06 | 两份 `credentials*.yaml` 的 `secret:` 是公开假密钥（`bytes(range(32))`），凭据测试必须读它 |
| 5 | `tests/fixtures/portability/leaky/` | C-05 的反例夹具：盘符、绝对路径、主机名与明文凭据各一条 | 2026-11-06 | 反向调用必须真命中；C-05 用 `--root` 指向它，加载不到仓库豁免表，所以仍退 2 |
| 6 | `tests/test_dsh_bridge.py` | 反例与协议字面量夹具：不可达端口、URL scheme、畸形凭据 | 2026-11-06 | 固定 `127.0.0.1:9`、`ftp://`/`http://` 反例、畸形 YAML 字符串是断言输入 |
| 7 | `tests/test_dsh_bridge_rev22.py` | 凭据记录键的反例夹具：用字符串构造畸形 YAML | 2026-11-06 | 记录键三态用字符串拼 YAML，`secret: {SECRET_TEXT}` 是夹具而非真值 |
| 8 | `tests/test_ownership.py` | 路径校验反例：盘符与逃逸路径用来证明拒绝分支 | 2026-11-06 | `C:/a.py`、`../a.py` 等是 `relative_path` 的负例输入 |
| 9 | `tests/test_prd_checks.py` | 不可移植命令反例：显式解释器路径用来证明 AC 命令检查会红 | 2026-11-06 | `C:\Python312\python.exe -m ...` 是 `E_CMD_NOT_PORTABLE` 的负例 |
| 10 | `tests/test_scope_drift.py` | diff 路径反例：盘符、UNC 与逃逸路径用来证明拒绝分支 | 2026-11-06 | `C:/a.py`、`\\\\host\a.py` 是 diff 路径解析的负例 |
| 11 | `tests/test_scope_drift_rev22.py` | diff 行内容反例：制表符与控制字符用来证明解析器拒绝 | 2026-11-06 | `x:\treturn` 是 diff hunk 内容反例 |
| 12 | `tests/test_portability.py` | 扫描器自身的反例输入：坏盘符、主机名、明文凭据与非法豁免表 | 2026-11-06 | 五种命中、三类坏豁免表都用字面量构造；不冻结则测试文件自己会红 |

冻结分布（16 个文件）：代码 3 处；`tests/fixtures/dsh/` 2 处；`tests/fixtures/portability/leaky/` 6 处；测试 25 处（`test_dsh_bridge` 7、`test_dsh_bridge_rev22` 5、`test_ownership` 1、`test_prd_checks` 1、`test_scope_drift` 2、`test_scope_drift_rev22` 1、`test_portability` 8）。

## 6. doctor 凭据红线证据

- 三态：`SET_FILE` → `set`/0；`credentials-no-record.yaml` → `unset`/2（`record key absent`）；不存在的路径 → `unset`/2（`file missing`）。
- 两份测试逐次断言 `SET_FILE` 里的假密钥值不出现在 stdout+stderr；另构造“记录键重复、结构不可解析、值里带 marker”的临时凭据文件，`credential_state` 返回 `unset` 且 marker 不出现在 `--json` 输出或异常消息里。
- 不写盘：`test_no_writes_and_no_state_files` 在临时仓库布局里跑前/跑后文件快照一致。
- 不联网：`test_doctor` 直接调用，不 mock 网络、不读真实宿主；只使用 `--credentials` 夹具或临时 `DSH_HOME`。
- `dsh_bridge` 既有 `test_dsh_bridge.py` / `test_dsh_bridge_rev22.py` 全绿（全量 680 的一部分）。

## 7. `scope_drift` 自审（基线 = 开工 HEAD）

### 7.1 原配方（`90e8b58..HEAD`）

```text
$base = 90e8b58d57e038320d3de2e296231c90768a3721   # 开工 HEAD
git worktree add F:\codist-t06-base $base
git diff $base HEAD > F:\codist-t06-base\t06.diff
cd F:\codist-t06-base
{python} -m codist.scope_drift check --diff t06.diff --drawing drawings/DRW-0002.md --task T06 --root .
```

结果：**exit 2，1 条**，`E_OWNER_UNKNOWN dispatch/DRW-0002/T06/dispatch.md:8`。

这条**不是 T06 的改动**：它来自督导在我开工后提交的 `da1f482`“dispatch: T06 会话回填（session-3d735903）”，该提交只改 `dispatch/DRW-0002/T06/dispatch.md`（1 行，回填 DSH 会话 id）。按 §6“只来自我并发提交的条目，点名分开列”，单列于此，不计入 worker 越界。

### 7.2 只算 T06 自己的 23 个文件（`da1f482..HEAD`）

```text
$base = da1f482
git worktree add F:\codist-t06-own $base
git diff $base HEAD > F:\codist-t06-own\t06-own.diff
cd F:\codist-t06-own
{python} -m codist.scope_drift check --diff t06-own.diff --drawing drawings/DRW-0002.md --task T06 --root .
```

结果：**exit 0，0 条**。

结论：`writes` 覆盖 8 份 docs；`modified` 只覆盖 `AGENTS.md:10`（diff 恰好只有第 10 行）；`created`/模块属主覆盖 2 个新模块、2 份测试、夹具与豁免表；`dsh_bridge.py` 走 HANDOVER 规则 1。**无越界改动。**

## 8. 风险与债务

1. **`docs/HANDOFF-SUPERVISOR.md` 的清洁范围**：T05 复核 §6.5 说“只改当前位置/下一步两节”，但本图机器块 D-04 与 `writes` 明确要求清理 8 份 docs，且该文档的盘符在 §1/§2/§9。我按机器块执行了**纯路径字面量替换**，没有改任何状态、历史叙事或结论。若督导认为 §6.5 应优先，这一份需要裁定；否则文档类清理无法做到 0。
2. **豁免到期 2026-11-06**（DEC-05）：到期后 `portability` 会以“过期即拒”退 3；届时需删除/续期条目。冻结是 36 处，不是 0，且测试断言 `冻结 > 0`，防止豁免表被清空后假绿。
3. **检测口径的已知边界**：明文凭据只认“行首键名 + 赋值/YAML”形态，不扫散文里的任意子串；`shape_bad`（记录键在但形状不符）按 DEC-09 留给 REQ-59/M2。这是有意的 false-negative 取舍，收据不声称覆盖。
4. **盘符规则会命中 URL scheme**（契约钉死的 `[A-Za-z]:[\\/]`）：文档里不能再写 `http(s)://`；本次把 `DSH-BRIDGE.md`、`HANDOFF_TWO_MACHINES.md`、`HANDOFF-SUPERVISOR.md` 的 URL 改成 `host:port`/SSH/“URL scheme”措辞。后续文档若再写 scheme，`--all` 会红。
5. **豁免是路径级**：冻结文件里以后新增的真凭据不会报 `E_PORT_SECRET`。缓解是每条 `reason` + 短到期日；到期复核时必须重新判断。
6. **`credential_state` 对结构不可解析的文件返回 `unset`**：无法在“损坏”与“没有记录”之间区分，但绝不会回显值。形状判定按 D-02 不在本图。
7. **`doctor` 的仓库布局按 cwd 判**：在仓库外跑会退 2（合同没有 `--root`）；这是入口语义，不是缺陷。
8. **`.tmp-secret.txt`**：仍不存在、未跟踪、未被本任务删除；`git ls-files` 无命中。删除与凭据轮换仍是 operator 的动作（DEC-05）。

T06 回执结束。
