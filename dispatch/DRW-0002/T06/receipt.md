# T06 收据：doctor 环境判定与可移植性

> 结论：**T06 完成。** C-01…C-06 全绿（0/0/0/0/2/0），全量 653 → **680 tests OK / 0 skip**；`portability --all` 判据面 0 命中、冻结 36 处且单独计数；`doctor` 三态离线可复跑、任何输出都不含凭据值；`scope_drift` 自审中 T06 自己的 23 个改动文件 **0 条**（另有 1 条来自督导并发提交 `da1f482`，单独列在 §7）。
>
> **R6 修后最终态（以 §R6 为准）：** 全量 **702 tests OK / 0 skip**；C-01…C-06 = **0/0/0/0/2/0**；C-04 `清理 0 处，冻结 69 处`；doctor 22 条、portability 27 条测试。§1–§8 是 R1 快照、§R3/§R4/§R5 是历史修轮快照，最终计数以 §R6 覆盖。


- 合同：`drawings/DRW-0002.md` rev14，`drawing_hash = 953991a67afbe233a59d71fc13601a82f07255663434110d73bc982c7fba8c12`（账本 seq 60），钉 PRD-0001 rev11。
- 自审基线：**开工 HEAD `90e8b58d57e038320d3de2e296231c90768a3721`**（本收据写于 `d1a6223` 之后）。
- 环境：`{python}` = `E:\python\python.exe`（3.12.9）；`PYTHONPATH=F:\codist\src`；`PYTHONIOENCODING=utf-8`。
- 提交：`3d9290e`（doctor + credential_state + 三态夹具 + 测试）、`d1a6223`（portability + 豁免表 + 9 份文档清理 + 测试）、`6e81343`（R1 收据）、`b948490`（**T06-R3** F1–F8）、`e3584d3`（**T06-R4** F1–F7）、`46eb587`（**T06-R5** F1–F4）、`074a645`（**T06-R6** F1–F3）、本收据 R3/R4/R5/R6 更新。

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
- 豁免表 `docs/PORTABILITY-EXEMPTIONS.json`：`schema=codist/portability-exemptions@1`；每条必须有非空 `reason`、`due=YYYY-MM-DD`；`due` 当天仍有效，**2026-11-07 起**（`expiry < today`）才拒绝。重复路径、过期、非 POSIX 相对路径一律拒（3）。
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

## 5. 逐条豁免清单（R6 实测：9 条 / 69 处）

| # | path | reason | due | 为什么是必要字面量 | R6 实测命中 |
|---|---|---|---|---|---|
| 1 | `tests/fixtures/dsh/` | DSH 离线夹具：固定假密钥与假响应；真实凭据不在此目录 | 2026-11-06 | 两份 `credentials*.yaml` 的 `secret:` 是公开假密钥（`bytes(range(32))`），凭据测试必须读它 | 2 |
| 2 | `tests/fixtures/portability/leaky/` | C-05 的反例夹具：盘符、绝对路径、主机名与明文凭据各一条 | 2026-11-06 | 反向调用必须真命中；C-05 用 `--root` 指向它，加载不到仓库豁免表，所以仍退 2 | 6 |
| 3 | `tests/test_dsh_bridge.py` | 反例与协议字面量夹具：不可达端口、URL scheme、畸形凭据 | 2026-11-06 | 固定 `127.0.0.1:9`、`ftp://`/`http://` 反例、畸形 YAML 字符串是断言输入 | 3 |
| 4 | `tests/test_dsh_bridge_rev22.py` | 旧数组式记录键夹具 + F1/F2 收紧后重新命中的字面量：用字符串构造畸形 YAML | 2026-11-06 | `secret: {SECRET_TEXT}` 等是夹具而非真值；R5 恢复、R6 继续保留（不保留 `--all` 会红） | 3 |
| 5 | `tests/test_ownership.py` | 路径校验反例：盘符与逃逸路径用来证明拒绝分支 | 2026-11-06 | `C:/a.py`、`../a.py` 等是 `relative_path` 的负例输入 | 1 |
| 6 | `tests/test_prd_checks.py` | 不可移植命令反例：显式解释器路径用来证明 AC 命令检查会红 | 2026-11-06 | `C:\Python312\python.exe -m ...` 是 `E_CMD_NOT_PORTABLE` 的负例 | 1 |
| 7 | `tests/test_scope_drift.py` | diff 路径反例：盘符、UNC 与逃逸路径用来证明拒绝分支 | 2026-11-06 | `C:/a.py`、`\\\\host\a.py` 是 diff 路径解析的负例 | 2 |
| 8 | `tests/test_scope_drift_rev22.py` | diff 行内容反例：制表符与控制字符用来证明解析器拒绝 | 2026-11-06 | `x:\treturn` 是 diff hunk 内容反例 | 1 |
| 9 | `tests/test_portability.py` | 扫描器自身的反例输入：坏盘符、主机名、明文凭据与非法豁免表 | 2026-11-06 | 五种命中、三类坏豁免表、R4/R5/R6 行内/占位符反例都用字面量构造；不冻结则测试文件自己会红 | 50 |

冻结分布（R6 实测）：**69 处 / 13 个文件 / 9 条豁免**；按码 `E_PORT_SECRET 48`、`E_PORT_PATH 18`、`E_PORT_HOSTNAME 3`。与 R5 的 60 处相比：R6 反例测试（组合占位 `%A%-%B%`、`$A$B`、`<A>-<B>`、`{A}-{B}` 等）新增 9 处，净 +9。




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

> 第 3/4/6 条是 R1 快照，已被 §R3 取代（R3 收紧了盘符左边界、行内凭据与 `credential_state`）；保留原文以便追溯。

1. **`docs/HANDOFF-SUPERVISOR.md` 的清洁范围**：T05 复核 §6.5 说“只改当前位置/下一步两节”，但本图机器块 D-04 与 `writes` 明确要求清理 8 份 docs，且该文档的盘符在 §1/§2/§9。我按机器块执行了**纯路径字面量替换**，没有改任何状态、历史叙事或结论。若督导认为 §6.5 应优先，这一份需要裁定；否则文档类清理无法做到 0。
2. **豁免到期 2026-11-06**（DEC-05）：`due` 当天仍有效，**2026-11-07 起**（`expiry < today`）`portability` 退 3；届时需删除/续期条目。冻结是 60 处（R5 后；R1 时为 36），不是 0，且测试断言 `冻结 > 0`，防止豁免表被清空后假绿。
3. **检测口径的已知边界**：明文凭据只认“行首键名 + 赋值/YAML”形态，不扫散文里的任意子串；`shape_bad`（记录键在但形状不符）按 DEC-09 留给 REQ-59/M2。这是有意的 false-negative 取舍，收据不声称覆盖。
4. **盘符规则会命中 URL scheme**（契约钉死的 `[A-Za-z]:[\\/]`）：文档里不能再写 `http(s)://`；本次把 `DSH-BRIDGE.md`、`HANDOFF_TWO_MACHINES.md`、`HANDOFF-SUPERVISOR.md` 的 URL 改成 `host:port`/SSH/“URL scheme”措辞。后续文档若再写 scheme，`--all` 会红。
5. **豁免是路径级**：冻结文件里以后新增的真凭据不会报 `E_PORT_SECRET`。缓解是每条 `reason` + 短到期日；到期复核时必须重新判断。
6. **`credential_state` 对结构不可解析的文件返回 `unset`**：无法在“损坏”与“没有记录”之间区分，但绝不会回显值。形状判定按 D-02 不在本图。
7. **`doctor` 的仓库布局按 cwd 判**：在仓库外跑会退 2（合同没有 `--root`）；这是入口语义，不是缺陷。
8. **`.tmp-secret.txt`**：仍不存在、未跟踪、未被本任务删除；`git ls-files` 无命中。删除与凭据轮换仍是 operator 的动作（DEC-05）。

## §R3 第 6 轮裁决修复（fix-only）

> 依据 `dispatch/DRW-0002/T06/ruling-r3.md`；代码提交 **`b948490`（T06-R3）**，本收据 R3 更新随后提交。
> 最终态：**C-01…C-06 = 0/0/0/0/2/0**；全量 **691 tests OK / 0 skip**；`--all` **清理 0 处，冻结 37 处**；doctor/portability 分别 **15 / 23** 条测试。
> R3 只改裁决 §2 授权的 10 个文件：`doctor.py`、`portability.py`、`dsh_bridge.py`（仅 `credential_state`）、两份测试、豁免表、4 份被误改的 docs；`AGENTS.md:10` 未动。

### R3.1 F1–F8 逐条

| # | 修前（复现） | 改法 | 测试名 | 修后 |
|---|---|---|---|---|
| F1 | 记录键在、无 `kind` → `unset`，doctor 退 2 | `credential_state` 先按 canonical 键路径 `records/client-connection/browser-session` 判；`_record_keys` 只用于旧 `records/@i`；值解析失败时按非注释行文本兜底。`_record_keys` 未改 | `test_record_key_without_kind_is_set`、`test_malformed_value_with_record_key_is_set`、`test_malformed_structure_with_record_key_is_set`、`test_empty_and_other_records_are_unset` | `set`/0 |
| F2 | 坏 UTF-8/权限读失败被吞，`清理 0 处` 退 0 | `_scan` 把 `UnicodeError` / `OSError` 转成 `InputError`，静态消息点名文件（`file is not valid UTF-8: …` / `file is unreadable: …`），`from None`，不回显异常文本与内容 | `test_bad_utf8_is_input_error_with_static_message`、`test_unreadable_file_is_input_error_with_static_message` | 退 3，点名文件 |
| F3 | 只认行首；`GET /?token=…`、`x = "password=…"`、`url?api_key=…` 全漏 | 键名边界行内任意位置；`=` 后值必须紧贴、`:` 后可空格；排除 `set`/`unset`/空/`<…>`；保留 Bearer 与私钥；函数签名 `, secret: bytes` 跳过；不打印值 | `test_inline_credentials_are_reported_without_echo`、`test_placeholders_and_set_unset_are_not_credentials` | 三类行内 + YAML 全报；4 类占位符不报 |
| F4 | 盘符正则命中 `http://`/`https://`，逼改协议 | 正则改 `(?<![A-Za-z0-9_])[A-Za-z]:[\\/]`；恢复被误改文档（§R3.2）；豁免表重算（§R3.3） | `test_urls_are_not_drive_paths_but_drives_still_are` | 两个 URL 不报；`F:\`、`C:/` 仍报 |
| F5 | credentials 只有 `file missing`/`record key absent` | doctor 先读一次文本，静态区分 `absent` / `unreadable` / `unparsable` / `record key absent`；公共状态仍 `set`/`unset`，unset 仍退 2 | `test_credentials_details_distinguish_reasons` | 四种原因可区分，无路径/值 |
| F6 | `--paths-from` 只做字符串校验 | `_listed` 用 `root.resolve()` + `(root/entry).resolve()` + `relative_to(base)`，符号链接/junction 越界退 3；`..`/绝对路径仍退 3 | `test_path_table_entry_escaping_root_via_junction_is_3`、`test_absolute_and_dotdot_table_entries_are_rejected` | 越界退 3 |
| F7 | 为迁就误报改了协议与事实 | 恢复 8 处（§R3.2）；其余只保留“机器位置 → 仓库相对/占位” | 全量 + `scope_drift` | 见 §R3.2 / §R3.5 |
| F8 | 6 条裁决定反例未入测 | 全部写成测试：无 `kind`、坏 UTF-8、三种行内、两个 URL、两个占位符 | 见上（F1/F2/F3/F4） | 691 tests OK |

### R3.2 恢复的文档清单（8 处）与原因

| 文档 | 恢复处 | 为什么原来那处是误报/误改 |
|---|---|---|
| `docs/DSH-BRIDGE.md` | 第 3 行 `http://127.0.0.1:55087` | 旧盘符正则把 `p:/` 当盘符；R3 左边界后不再命中 |
| `docs/DSH-BRIDGE.md` | 第 37 行 YAML `secret: <32 字节，base64url，无填充>` | 旧凭据规则把占位符当值；R3 排除 `<…>` 占位符 |
| `docs/DSH-BRIDGE.md` | 第 66 行 `POST http://127.0.0.1:55087/api/session/list` | 同上，`http://` 误报 |
| `docs/DSH-BRIDGE.md` | 第 111 行默认 base `http://127.0.0.1:55087` | 同上，`http://` 误报 |
| `docs/HANDOFF_TWO_MACHINES.md` | 第 9 行 `git clone https://github.com/zwc90418/Codist.git` | 旧规则把 `s:/` 当盘符；SSH 不应替换默认 HTTPS |
| `docs/HANDOFF.md` | 第 173 行解释器事实 | 原改写把“本机可用某解释器”换成未证实的“启动器解析”；恢复事实，安装位置参数化为“Python 3.12 安装目录下的 `python.exe`（因机器而异）” |
| `docs/HANDOFF-SUPERVISOR.md` | 第 31 行 `http://127.0.0.1:51878` | 旧规则把 `http://` 当盘符 |
| `docs/HANDOFF-SUPERVISOR.md` | 第 131 行恢复 `http://` 示例 | 该行原说“`http://` 会被判不可移植”，R3 后已不成立；改为“建议写 `host:port`；盘符规则已加左边界，`http://` 不再被误判” |

其余机器位置仍参数化/仓库相对：`DSH-BRIDGE` 的 `F:\codist`/旧仓库脚本路径，`HANDOFF-REV18/REV21` 的解释器与副本路径，`HANDOFF` 的目录树根与旧仓库路径，`KICKOFF_PROMPT`、`M1-CLOSE-BRIEF` 的仓库/脚本路径，`HANDOFF-SUPERVISOR` 的仓库/DSH_HOME。**没有改协议、版本、历史结论。**

### R3.3 豁免表增删与冻结数

删除 3 条（URL 误报或边界收紧后不再命中）：

| 删除项 | 原因 |
|---|---|
| `src/codist/drawing_codes.py` | `kind:\"integration\"` 的 `d:\` 前有字母，左边界后不再命中 |
| `src/codist/dsh_bridge.py` | `http://` 不再命中；`secret = …` 有空格在 `=` 前、签名里的 `secret: bytes` 前有逗号，均被 F3 排除 |
| `src/codist/portability.py` | 规则注释不再包含盘符形状；`Authorization:\s` 的 `n:\` 前有字母，左边界后不命中 |

保留 9 条（全部仍命中，`--all` 逐一验证 0 unused）：`tests/fixtures/dsh/`、`tests/fixtures/portability/leaky/`、`tests/test_dsh_bridge.py`、`tests/test_dsh_bridge_rev22.py`、`tests/test_ownership.py`、`tests/test_prd_checks.py`、`tests/test_scope_drift.py`、`tests/test_scope_drift_rev22.py`、`tests/test_portability.py`。全部 `due=2026-11-06`。

冻结数：R1 的 **36 → R3 的 37**（删 3 处代码字面量；新增 F3/F4 反例测试字面量 +4；净 +1）。按码：`E_PORT_PATH` 14、`E_PORT_SECRET` 12、`E_PORT_HOSTNAME` 3；按文件 13 个；`清理 0 处`。文档类仍是 **0 条进豁免表**。

### R3.4 复跑（R3 命令）

| 命令 | 退出码 | 结果 |
|---|---|---|
| `{python} -m unittest tests.test_doctor` | **0** | `Ran 15 tests OK` |
| `{python} -m unittest tests.test_portability` | **0** | `Ran 23 tests OK` |
| `{python} -m unittest tests.test_doctor`（C-03 复跑） | **0** | `Ran 15 tests OK` |
| `{python} -m unittest discover -s tests -t .` | **0** | **691 tests OK / 0 skip** |
| `{python} -m codist.portability check --all` | **0** | `清理 0 处，冻结 37 处` |
| `{python} -m codist.portability check --paths-from … --root …/leaky` | **2** | 6 条命中，文件+行号 |
| `{python} -m codist.doctor` | **0** | `credentials: set`，无值 |
| `{python} -m unittest tests.test_portability tests.test_doctor`（C-06） | **0** | `Ran 38 tests OK` |

裁决定的 6 条反例均已入测：p1-1 无 `kind`（F1）、p1-2 坏 UTF-8（F2）、p1-3 三种行内（F3）、p1-4 两个 URL（F4）、p2-5 两个占位符（F3）。另外补了「有键但结构/值畸形 → set」「空文件/别的记录 → unset」「unreadable」「junction 越界」四个边界。

### R3.5 `scope_drift`（R3 后）

- **T06-R3 代码 diff（`39eb451..b948490`）**：1 条 `E_SCOPE_DRIFT docs/PORTABILITY-EXEMPTIONS.json:4`。这是裁决 §2 明确授权的修改，但机器块 T06 只有 `created` 没有 `writes`，`created` 不覆盖“续改”，所以判定器按 OWNERS 路径要求 `writes`/`modified`。**不是越界，是声明缺口**。
- **含 R3 收据更新的最终范围（`39eb451..HEAD`）**：2 条 = 上述豁免表 + `dispatch/DRW-0002/T06/receipt.md:4`（R3 收据续改；裁决 §4 要求“收据追加 §R3”，dispatch 收据没有机器声明，`created` 只覆盖首次新增）。两条都是裁决授权、机器块无法表达的续改，**不是越界**。把这两个路径从 diff 过滤后（`git diff … -- . ':(exclude)docs/PORTABILITY-EXEMPTIONS.json' ':(exclude)dispatch/DRW-0002/T06/receipt.md'`）**0 条**，证明其余授权文件无漂移。
- **原配方（`90e8b58..HEAD`）**：**2 条**，都是督导并发提交，不是 T06 改动：
  1. `dispatch/DRW-0002/T06/dispatch.md:8`，来自 `da1f482`（回填 DSH 会话 id）；
  2. `dispatch/M1-CLOSE/issue-inventory.md:52`，来自 `39eb451`（入册 G-36）。
   `docs/PORTABILITY-EXEMPTIONS.json` 相对开工基线是**新增文件**，走 `created` 声明，所以原配方不报；只有在 R3 的 `39eb451..b948490` 范围里它是“续改”，才会按 OWNERS 路径要求 `writes`/`modified` 而报一条（见上）。
  督导在 R1 收据之后还提交了 `1ccaf42`（第 6 轮审查 + 裁决）与 `39eb451`（G-36），都只碰 `dispatch/**`，与本任务代码/文档/测试无关。
- 建议 rev15：把 `docs/PORTABILITY-EXEMPTIONS.json` 加进 T06 `writes`，或让 `created` 允许续改；否则每轮重算豁免表都会在自审里留一条“授权但声明不到”的条目。

### R3.6 R3 后的残余风险

1. **F3 是行级判据**：`=` 值必须紧贴（`token= 那` 这类散文不报）、`secret = …`（等号前有空格）不报；函数签名 `, secret: bytes` 按逗号前缀跳过。这是为了避免把代码赋值/类型标注当凭据，代价是这些形态的 false-negative。
2. **F2 不跳过二进制**：任何被跟踪的非 UTF-8 文件都会让 `--all` 退 3（合同如此）；若将来引入图片/压缩包，需要另行定义跳过规则。
3. **豁免路径级 + 到期 2026-11-06**：9 条 / 37 处冻结（R3 时）；有效至 2026-11-06（含当天），11-07 起拒绝（`expiry < today`），必须复核。
4. **F1 的文本兜底**：值/结构解析失败时按 canonical 记录键行判 `set`（注释行跳过）；若键名只出现在字符串字面量里，可能误判为 `set`。这是“只看键在不在”的代价，`shape_bad` 仍归 REQ-59/M2。
5. **F6 的 junction 测试**：Windows 用 `cmd /c mklink /J`；非 Windows 走 `symlink_to`，未在非 Windows 实跑。
6. **文档恢复后仍有机器位置参数化**：这是 F7 的要求；如果后续文档需要真实机器路径，只能走 rev15 的迁移，不能再用豁免表吃文档命中。
7. **R3 的两条声明缺口**：`docs/PORTABILITY-EXEMPTIONS.json` 的续改需要 `writes`/`modified`，`dispatch/DRW-0002/T06/receipt.md` 的续改没有机器声明。两者均由裁决 §2/§4 授权；建议 rev15 补声明或明确“dispatch 收据续改不判漂移”。

## §R4 第 7 轮裁决修复（fix-only）

> 依据 `dispatch/DRW-0002/T06/ruling-r4.md`；代码提交 **`e3584d3`（T06-R4）**，本收据更新随后提交。
> 最终态：**C-01…C-06 = 0/0/0/0/2/0**；全量 **697 tests OK / 0 skip**；`--all` **清理 0 处，冻结 42 处**；doctor/portability 分别 **19 / 25** 条测试。
> 只改裁决 §2 授权的文件：`dsh_bridge.py`（仅 `credential_state` 与其私有辅助）、`portability.py`、`doctor.py`、`HANDOFF-SUPERVISOR.md`（仅第 131 行）、两份测试、豁免表、本收据。**未动** `drawing_checks.py`、`drawings/**`、`prd/**`、`ledger/**`、`reqdiscuss/**`、别的任务文件；`AGENTS.md:10` 未动。

### R4.1 F1–F7 逐条

| # | 修前（复现） | 改法 | 测试名 | 修后 |
|---|---|---|---|---|
| F1 | `wrong/key:` 更深一层的记录键 → `set`；引号键 + 畸形值 → `unset` | 抽出私有 `_credential_state_text`：先按 `_yaml_fields` 判 canonical 路径，失败/不命中时按缩进栈走查；键去成对引号；只有最近浅层祖先为 `records` 才算 canonical；含 tab 缩进的行不参与；`_record_keys` 未改 | `test_wrong_level_record_key_is_unset`、`test_quoted_record_key_with_malformed_value_is_set`、`test_record_key_without_kind_is_set`、`test_empty_and_other_records_are_unset` | 错层 `unset`；引号键 + 畸形值 `set` |
| F2 | `(` 后的 `token=` 被排除；逗号后的 `secret:` 被当函数参数 | 左边界统一为 `(?<![A-Za-z0-9_])`（`(`、`{`、`"`、`,`、空格、行首都算边界）；删掉 `_skip_credential` 的逗号排除 | `test_inline_credentials_are_reported_without_echo`（`(token=…)`、`{x: 1, secret: …}`） | 两种行内都报 |
| F3 | `password=set-R7_MARK` / `url?api_key=unset.R7_MARK` 被前缀排除漏报；`password="set"` 误报；`url?token=&x=1` 误报 | 先按终止符/配对引号取**完整值**，再逐个全值比较：空、`set`、`unset`、`***`、`…`、`...`、`<…>`、`{…}`、`$VAR`/`${VAR}`、`%VAR%`、类型名（`bytes/str/int/float/bool/dict/list/Any/Path/None`）；不再用前缀匹配 | `test_inline_credentials_are_reported_without_echo`、`test_placeholders_and_set_unset_are_not_credentials` | 两个前缀值命中；两个占位/空值不命中；`secret: bytes` 不命中 |
| F4 | `not valid yaml` 报 `record key absent`；`# 注释` + `records:` 报 `unparsable` | doctor 一次读取：非文件→`absent`；`OSError`→`unreadable`；解码失败或非空非注释行不含 `:` 且不以 `-` 开头→`unparsable`；映射形状但无 canonical 键→`record key absent`；有键→`set`。公共状态仍 set/unset，unset 退 2 | `test_not_mapping_is_unparsable`、`test_comment_plus_records_is_record_key_absent`、`test_credentials_details_distinguish_reasons` | 两反例分别 `unparsable` / `record key absent` |
| F5 | 路径表读失败只说 `path table is unreadable`，不点名 | 消息改为 `path table is unreadable: <paths-from>` / `path table is not valid UTF-8: <paths-from>`；静态 + 用户参数，无内容回显 | `test_bad_encoding_path_table_names_it`、`test_unreadable_path_table_names_it`、`test_unreadable_inputs_exit_3` | 退 3，点名表路径 |
| F6 | R3 把 `HANDOFF-SUPERVISOR.md:131` 的真话改成假话（`drawing_checks._portable` 至今没有左边界） | **恢复原文**：“`drawing check` 的命令不许出现 `http://`（会被 `[A-Za-z]:[\\/]` 规则判不可移植）；写 `host:port`。” 不改 `drawing_checks.py`；G-37 归 rev15/T01 | 反例 `_portable("{python} -m codist.dsh_bridge --base http://…") == False` | 文档与实现一致 |
| F7 | 收据写 14/12/3、总 37；§5 无逐条命中数 | 按实测重算：**42 处 / 13 文件 / 9 条**，按码 **`E_PORT_SECRET 23` / `E_PORT_PATH 16` / `E_PORT_HOSTNAME 3`**；§5 表加“R4 实测命中”列 | `--all` + 计数脚本 | 本 §R4.4 |

### R4.2 本轮反例复跑（逐条）

| # | 反例 | 实测 |
|---|---|---|
| p1-1a | `records: → wrong/key: → client-connection/browser-session:` | `credential_state = unset` |
| p1-1b | `"client-connection/browser-session":` + `secret: "unterminated` | `credential_state = set` |
| p1-2a | `(token=R7_MARK)` | 2，`E_PORT_SECRET f.txt:1`，`清理 1 处` |
| p1-2b | `{x: 1, secret: R7_MARK}` | 2，`E_PORT_SECRET f.txt:1`，`清理 1 处` |
| p1-3a | `password=set-R7_MARK` | 2，`E_PORT_SECRET f.txt:1`，`清理 1 处` |
| p1-3b | `url?api_key=unset.R7_MARK` | 2，`E_PORT_SECRET f.txt:1`，`清理 1 处` |
| p1-3c | `password="set"` | 0，`清理 0 处` |
| p1-3d | `url?token=&x=1` | 0，`清理 0 处` |
| p2-4a | `not valid yaml` | 2，`credentials: unparsable` |
| p2-4b | `# 记录键注释` + `records:` | 2，`credentials: record key absent` |
| p2-5 | `--paths-from specific-table.txt` 读失败 | 3，`path table is unreadable: <specific-table.txt>`；`must-not-leak` 未出现 |
| p2-6 | `_portable("{python} -m codist.dsh_bridge --base http://…")` | `False`；文档已恢复“不许出现 `http://`” |
| p3-7 | 冻结分类计数 | 42 = 23 secret + 16 path + 3 hostname；13 文件 |

上一轮 6 条反例（无 `kind`、坏 UTF-8、三种行内、两个 URL、两个占位符）由 `test_doctor.py` / `test_portability.py` 继续覆盖，未回退。

### R4.3 文档：只恢复事实，不改协议

- 只改 `docs/HANDOFF-SUPERVISOR.md` 第 131 行，恢复 90e8b58 的原文。原因：R3 误以为 `drawing_checks._portable` 也加了左边界，实际没有；`_portable("{python} -m codist.dsh_bridge --base http://…")` 仍返回 `False`。**G-37**（`drawing_checks` 盘符规则缺左边界，rev15/T01）由督导入册，本任务不碰 `drawing_checks.py`。
- R3 已恢复的其余 7 处（`DSH-BRIDGE` URL/占位符、`HANDOFF_TWO_MACHINES` HTTPS、`HANDOFF` 解释器事实、`HANDOFF-SUPERVISOR` URL）保持不动；R4 未发现新的“为过扫描改事实”句子。

### R4.4 豁免表增删（实测）

- **新增** `tests/test_contract_checklist.py`（1 处）：`with self.subTest(token=token)` 的关键字实参被 F2 的 `(` 边界命中；不是凭据，也不能改别的任务的测试，故冻结。`reason` 写清“以 token 作名与值”。
- **删除** `tests/test_dsh_bridge_rev22.py`（R3 为 3 处，R4 归零）：F3 把 `secret: {SECRET_TEXT}` 当 `{…}` 模板排除，且 URL 误报已消失，条目无命中，按“只留仍命中的条目”删除。
- 其余 8 条保留且全部有命中；**9 条 / 42 处 / 13 文件**，`0 unused`。逐条命中数见 §5 表。
- 文档类仍 **0 条**进豁免表；未用豁免表吃文档问题。

### R4.5 复跑

| 命令 | 退出码 | 结果 |
|---|---|---|
| `{python} -m unittest tests.test_doctor` | **0** | `Ran 19 tests OK` |
| `{python} -m unittest tests.test_portability` | **0** | `Ran 25 tests OK` |
| `{python} -m unittest tests.test_doctor`（C-03） | **0** | `Ran 19 tests OK` |
| `{python} -m unittest discover -s tests -t .` | **0** | **697 tests OK / 0 skip** |
| `{python} -m codist.portability check --all` | **0** | `清理 0 处，冻结 42 处` |
| `{python} -m codist.portability check --paths-from … --root …/leaky` | **2** | 6 条命中，文件+行号 |
| `{python} -m codist.doctor` | **0** | `credentials: set`，无值 |
| `{python} -m unittest tests.test_portability tests.test_doctor`（C-06） | **0** | `Ran 44 tests OK` |

### R4.6 `scope_drift`（基线 `39eb451`）

- **R4 代码提交（`96dd974..e3584d3`）**：1 条 `E_SCOPE_DRIFT docs/PORTABILITY-EXEMPTIONS.json:15`。裁决 §2 授权修改，但机器块只有 `created` 没有 `writes`，续改无法声明；**不是越界，是声明缺口**。过滤该文件后 **0 条**。
- **含 R4 收据的最终范围（`39eb451..HEAD`）**：**3 条** = 2 条授权但声明不到（上述豁免表 + `dispatch/DRW-0002/T06/receipt.md` 续改）+ 1 条督导并发提交 `96dd974` 的 `dispatch/M1-CLOSE/issue-inventory.md:53`（G-37）。若以督导的 R4 提交 `96dd974` 为基准（`96dd974..HEAD`），则只有 2 条授权缺口；把这两个路径过滤后 **0 条**。
- **原配方（`90e8b58..HEAD`）**：**2 条**，都来自督导并发提交：`dispatch/DRW-0002/T06/dispatch.md:8`（`da1f482`）、`dispatch/M1-CLOSE/issue-inventory.md:52`（`39eb451` G-36 / `96dd974` G-37 同文件）。T06 代码/文档/测试 0 条。
- 督导在 R3 后新增 `96dd974`（第 7 轮审查 + R4 裁决 + G-37），只碰 `dispatch/**`，与本任务文件无关。
- 建议 rev15：把 `docs/PORTABILITY-EXEMPTIONS.json` 加进 T06 `writes`，并明确 dispatch 收据续改是否也算 `materialized`；否则每轮自审都留两条授权缺口。

### R4.7 R4 后的残余风险

1. **F3 全值判定是文本级的**：值终止符之外的标点会计入值（所以 `unset.R7_MARK` 不是 `unset`）；`password="set"` 与空查询按占位处理。若真实凭据恰好等于类型名/占位词，会被漏报——这是 F3 的已知取舍。
2. **F1 的 tab 规则**：含 tab 缩进的记录键行不参与层级判定；如果未来夹具用 tab 缩进 canonical 键，会判 `unset`。
3. **F4 的映射形状是启发式**：非空非注释行不含 `:` 且不以 `-` 开头即 `unparsable`；纯标量文件、注释 + `records:` 分别落 `unparsable` / `record key absent`，与裁决定一致。
4. **路径表消息含用户给的路径**：这是参数回显，不含文件内容或凭据；若路径本身含敏感信息，由调用者负责。
5. **冻结 42 处 / 9 条（R4 时），到期 2026-11-06**：有效至 2026-11-06（含当天），11-07 起拒绝（`expiry < today`），需复核；豁免仍是路径级。
6. **两条声明缺口**：`docs/PORTABILITY-EXEMPTIONS.json` 与 `dispatch/DRW-0002/T06/receipt.md` 的续改无法用 `created` 表达；均由裁决授权，已单独列在 §R4.6。

R4 完成。

## §R5 第 8 轮裁决修复（fix-only）

> 依据 `dispatch/DRW-0002/T06/ruling-r5.md`；代码提交 **`46eb587`（T06-R5）**，本收据更新随后提交。
> 最终态：**C-01…C-06 = 0/0/0/0/2/0**；全量 **701 tests OK / 0 skip**；`--all` **清理 0 处，冻结 60 处**；doctor/portability 分别 **21 / 27** 条测试。
> 授权文件：`dsh_bridge.py`（仅 `credential_state` 与私有辅助）、`portability.py`、两份测试、`tests/test_contract_checklist.py`（仅一行）、豁免表（删一条 + 按实测恢复一条）、本收据。未动 `drawing_checks.py`、`drawings/**`、`prd/**`、`ledger/**`、`reqdiscuss/**`、别的任务文件；`AGENTS.md:10` 未动。

### R5.1 F1–F4 逐条

| # | 修前（复现） | 改法 | 测试名 | 修后 |
|---|---|---|---|---|
| F1 | 空格+tab / 两空格+tab 的记录键仍 `set`；`outer:` 套 `records:` 也 `set` | 缩进取整行减 `lstrip()` 的**完整空白前缀**；前缀含 `\t` 的行整行不参与（不当祖先也不当键）；canonical 判据改为祖先栈**恰好** `[(0,"records")]`，不是“最近祖先叫 records” | `test_tab_indentation_lines_are_not_judged`、`test_records_must_be_the_root_ancestor`、`test_wrong_level_record_key_is_unset`、`test_record_key_without_kind_is_set` | 两种 tab 混合与 `outer→records` 都 `unset`；正常两空格仍 `set` |
| F2 | `<VAR>-R7`、`{VAR}-R7`、`$VAR-R7`、`${VAR}-R7`、`%VAR%-R7` 全 0 命中 | 先取**完整 token**：`<`/`{`/`${`/`%` 先吃到配对闭合符，再继续吃到终止符；再对整个 token 做全匹配占位判定（`^<.+>$`、`^\{.+\}$`、`^\$\{变量\}$`、`^\$变量$`、`^%变量%$`） | `test_inline_credentials_are_reported_without_echo`（5 正例）、`test_placeholders_and_set_unset_are_not_credentials`（5 负例） | 5 个带后缀全报；5 个纯占位全不报 |
| F3 | `tests/test_contract_checklist.py` 的 `subTest(token=token)` 被当凭据，靠豁免表冻结整个测试文件 | 授权改**一行**：`subTest(token=token)` → `subTest(ref=token)`（不动断言/期望值）；从豁免表删该条；**不放宽规则** | `test_all_is_clean_and_frozen_count_is_not_zero` + 全量 | 该文件 0 命中、0 豁免 |
| F4 | 收据写“到期即拒”，实际 `expiry < today` | 统一措辞：`due` 当天仍有效，**有效至 2026-11-06（含当天），2026-11-07 起拒绝（`expiry < today`）** | `test_exemption_due_today_is_still_valid`、`test_exemption_due_yesterday_is_rejected` | 当天 0/冻结 1；昨天 3 |

### R5.2 本轮反例复跑（5 正 + 5 负 + 前轮回归）

| # | 反例 | 实测 |
|---|---|---|
| p1-1a | `records:` + `"  \t"` + 记录键 | `credential_state = unset` |
| p1-1b | `records:` + `"\t"` + 记录键 | `credential_state = unset` |
| p1-2a | `password=<VAR>-R7` | 2，`E_PORT_SECRET f.txt:1`，`清理 1 处` |
| p1-2b | `password={VAR}-R7` | 2，`清理 1 处` |
| p1-2c | `password=$VAR-R7` | 2，`清理 1 处` |
| p1-2d | `password=${VAR}-R7` | 2，`清理 1 处` |
| p1-2e | `password=%VAR%-R7` | 2，`清理 1 处` |
| 负例 1 | `password=<VAR>` | 0，`清理 0 处` |
| 负例 2 | `password={VAR}` | 0，`清理 0 处` |
| 负例 3 | `password=$VAR` | 0，`清理 0 处` |
| 负例 4 | `password=${VAR}` | 0，`清理 0 处` |
| 负例 5 | `password=%VAR%` | 0，`清理 0 处` |
| p2-3 | `with self.subTest(token=token):` | 改成 `ref=token` 后 `--all` 0；该文件不在豁免表 |
| p2-4 | `outer:` → `records:` → 记录键 | `credential_state = unset` |
| p3-5 | `due=今天` / `due=昨天` | 今天 0；昨天 3 `expired` |

上一轮 13 条反例（无 kind、坏 UTF-8、三种行内、两个 URL、两个占位符、错层、引号键、`not valid yaml`、注释+records、路径表点名、`_portable`、计数）由测试继续覆盖，未回退。

### R5.3 文档与事实

- 本轮不改文档。R4 已恢复 `HANDOFF-SUPERVISOR.md:131` 的原文；R5 复核 `_portable("{python} -m codist.dsh_bridge --base http://…")` 仍为 `False`，原句仍正确。
- `tests/test_contract_checklist.py` 是 T04 的 OWNERS 路径；按裁决 §2 只改 `subTest` 的关键字名，不改断言/期望值，也不改检测规则。`scope_drift` 会点名这一条（§R5.5）。

### R5.4 豁免表增删（R5 实测）

- **删除** `tests/test_contract_checklist.py`：那一行改名后 0 命中，条目删除。
- **恢复** `tests/test_dsh_bridge_rev22.py`（3 处）：F2 完整 token 判定后，`secret: {SECRET_TEXT}\n` 的 `}` 后还有 `\n` 文本，不再是纯 `{…}` 占位，按新规则应报；它是夹具字符串，故重新登记。这不回退 F3 的“不放宽规则”。
- 最终 **9 条 / 60 处 / 13 文件**（按码 `E_PORT_SECRET 39` / `E_PORT_PATH 18` / `E_PORT_HOSTNAME 3`），`0 unused`；逐条命中数见 §5。
- 与 R4 的 42 处相比：删 `test_contract_checklist`（-1）、恢复 `test_dsh_bridge_rev22`（+3）、`test_dsh_bridge`（+1）、R5 反例测试（+15），净 +18。
- 文档类仍 **0 条**进豁免表；`due` 全部 `2026-11-06`，含当天有效。

### R5.5 复跑与 `scope_drift`

| 命令 | 退出码 | 结果 |
|---|---|---|
| `{python} -m unittest tests.test_doctor` | **0** | `Ran 21 tests OK` |
| `{python} -m unittest tests.test_portability` | **0** | `Ran 27 tests OK` |
| `{python} -m unittest tests.test_doctor`（C-03） | **0** | `Ran 21 tests OK` |
| `{python} -m unittest discover -s tests -t .` | **0** | **701 tests OK / 0 skip** |
| `{python} -m codist.portability check --all` | **0** | `清理 0 处，冻结 60 处` |
| `{python} -m codist.portability check --paths-from … --root …/leaky` | **2** | 6 条命中，文件+行号 |
| `{python} -m codist.doctor` | **0** | `credentials: set`，无值 |
| `{python} -m unittest tests.test_portability tests.test_doctor`（C-06） | **0** | `Ran 48 tests OK` |

`scope_drift`（基线 `39eb451`）：

- **R5 代码提交（`493f273..46eb587`）**：2 条，均为授权但声明不到：
  1. `docs/PORTABILITY-EXEMPTIONS.json:15`：T06 只有 `created`，续改无 `writes`；
  2. `tests/test_contract_checklist.py:168`：T04 的 OWNERS 路径，T06 按裁决 §2 授权改一行，但机器块无法表达跨任务写权。
  过滤这两条后 **0 条**。
- **含 R5 收据的最终范围（`39eb451..HEAD`）**：4 条 = 上述 2 条 + `dispatch/DRW-0002/T06/receipt.md` 续改 + `dispatch/M1-CLOSE/issue-inventory.md`（督导 `96dd974`/`493f273` 的 G-37/G-38）。前 3 条是授权缺口，最后 1 条是督导并发提交。
- **原配方（`90e8b58..HEAD`）**：**3 条** = 2 条督导并发提交（`dispatch.md:8`、`issue-inventory.md:52`）+ 1 条授权的 `tests/test_contract_checklist.py`（T04 路径）。T06 代码/文档/测试其余 0 条。
- 建议 rev15：把 `docs/PORTABILITY-EXEMPTIONS.json` 加进 T06 `writes`；对“裁决授权的跨任务一行改动”与“dispatch 收据续改”给出可判定的声明形态。

### R5.6 R5 后的残余风险

1. **F2 完整 token 的语义**：闭合符后的后缀会保留（所以 `<VAR>-R7` 是凭据、`<VAR>` 是占位）；`{SECRET_TEXT}\n` 这类夹具字符串会命中，需靠豁免表冻结，不是放宽规则。
2. **F1 的 tab 规则**：含 tab 的缩进行整行出局；如果未来凭据文件真的用 tab 缩进 canonical 键，会判 `unset`。
3. **F3 的跨任务一行改动**：`scope_drift` 必然点名 `tests/test_contract_checklist.py`；这是裁决授权，不是 T06 越界，已单列。
4. **冻结 60 处 / 9 条，due 2026-11-06（含当天）**：11-07 起拒绝（`expiry < today`）；到期需复核，豁免仍是路径级。
5. **声明缺口**：豁免表续改、收据续改、跨任务一行改动都无法用 T06 机器块表达；均由裁决授权，已逐条列在 §R5.5。

R5 完成。

## §R6 第 9 轮裁决修复（fix-only）

> 依据 `dispatch/DRW-0002/T06/ruling-r6.md`；代码提交 **`074a645`（T06-R6）**，本收据更新随后提交。
> 最终态：**C-01…C-06 = 0/0/0/0/2/0**；全量 **702 tests OK / 0 skip**；`--all` **清理 0 处，冻结 69 处**；doctor/portability 分别 **22 / 27** 条测试。
> 授权文件：`dsh_bridge.py`（仅 `credential_state` 与私有辅助）、`portability.py`、两份测试、豁免表（只改 `test_dsh_bridge_rev22.py` 的 reason）、本收据。**本轮未动** `tests/test_contract_checklist.py`、`drawing_checks.py`、`drawings/**`、`prd/**`、`ledger/**`、`reqdiscuss/**`、别的任务文件；`AGENTS.md:10` 未动。

### R6.1 F1–F3 逐条

| # | 修前（复现） | 改法 | 测试名 | 修后 |
|---|---|---|---|---|
| F1 | `" records:"` / `"  records:"`（records 根层带缩进）+ 记录键仍 `set` | 删掉 `_credential_state_text` 里 `_yaml_fields` 的 canonical 提前返回；canonical **只**由行式走查判：完整空白前缀含 `\t` 整行出局，键去成对引号，`records` 缩进必须 0，祖先栈必须恰好 `[(0,"records")]`；`_record_keys(fields)` 只在**没有** canonical 路径时用于旧 `records/@<i>` 数组式 | `test_records_must_be_the_root_ancestor`（1 空格 / 2 空格 / `\t` / `outer→records`）、`test_legacy_array_record_still_sets`、`test_record_key_without_kind_is_set` | 1/2 空格与 tab 的 `records` 都 `unset`；正常根层 `set`；旧数组仍 `set` |
| F2 | `<A>-<B>`、`{A}-{B}`、`%A%-%B%`、`$A$B` 全 0 命中（内侧不收紧） | 占位全匹配收紧：`^<[^<>]*>$`、`^\{[^{}]*\}$`、`^%[^%]*%$`、`^\$\{[A-Za-z_][A-Za-z0-9_]*\}$`、`^\$[A-Za-z_][A-Za-z0-9_]*$` | `test_inline_credentials_are_reported_without_echo`（4 组合正例）、`test_placeholders_and_set_unset_are_not_credentials`（5 纯占位负例） | 4 个组合都报；5 个纯占位都不报 |
| F3 | R5 计数写成“删 1 条后应回到 9 条”，实际 8 条；rev22 条目被删导致 R5 前后口径含混 | 授权保留 `tests/test_dsh_bridge_rev22.py` 条目（F1/F2 收紧后 3 处命中；不保留 `--all` 红），reason 改写为“旧数组式记录键夹具 + F1/F2 收紧后重新命中的字面量”；计数口径写死：**R5 前 9 条 → 删 contract → 8 条 → 恢复 rev22 → 现 9 条**，不再写“回到 9 条” | `test_all_is_clean_and_frozen_count_is_not_zero` + 逐条计数脚本 | 9 条 / 69 处；`--all` 0；0 unused |

### R6.2 本轮反例复跑（4 正 + 4 负 + 1 计数）

| # | 反例 | 实测 |
|---|---|---|
| p1-1 | `" records:"` + 记录键 | `credential_state = unset` |
| p1-2 | `"  records:"` + 记录键 | `unset` |
| p1 对照 | `"records:"` 根层 / `"\trecords:"` | `set` / `unset` |
| p2-2a | `password=<A>-<B>` | 2，`E_PORT_SECRET`，`清理 1 处` |
| p2-2b | `password="{A}-{B}"` | 2，`清理 1 处` |
| p2-2c | `password=%A%-%B%` | 2，`清理 1 处` |
| p2-2d | `password=$A$B` | 2，`清理 1 处` |
| p2-2 负例 | `<A>`、`{A}`、`%A%`、`$A`、`${A}` | 全 0，`清理 0 处` |
| p2-3 | 豁免表 `test_dsh_bridge_rev22.py` | 3 处命中；`--all` 0；0 unused |
| 旧数组式 | `records/@0` + `kind` | `credential_state = set` |

前两轮 23 条反例由 `test_doctor.py` / `test_portability.py` 继续覆盖，全量 702 tests 未回退。

### R6.3 豁免表计数口径

- R5 前 **9 条**；删 `tests/test_contract_checklist.py` → **8 条**；F1/F2 收紧后 `tests/test_dsh_bridge_rev22.py` 的 3 处命中重新出现，恢复该条 → **现 9 条**。不再使用“回到 9 条”这种含混表述。
- 最终 **9 条 / 69 处 / 13 文件**（`E_PORT_SECRET 48` / `E_PORT_PATH 18` / `E_PORT_HOSTNAME 3`），`0 unused`；逐条命中见 §5。
- 本轮只改 `test_dsh_bridge_rev22.py` 这一条的 `reason`；未增删条目。文档类仍 0 条进豁免表；`due` 全部 2026-11-06（含当天）。

### R6.4 复跑与 `scope_drift`

| 命令 | 退出码 | 结果 |
|---|---|---|
| `{python} -m unittest tests.test_doctor` | **0** | `Ran 22 tests OK` |
| `{python} -m unittest tests.test_portability` | **0** | `Ran 27 tests OK` |
| `{python} -m unittest tests.test_doctor`（C-03） | **0** | `Ran 22 tests OK` |
| `{python} -m unittest discover -s tests -t .` | **0** | **702 tests OK / 0 skip** |
| `{python} -m codist.portability check --all` | **0** | `清理 0 处，冻结 69 处` |
| `{python} -m codist.portability check --paths-from … --root …/leaky` | **2** | 6 条命中，文件+行号 |
| `{python} -m codist.doctor` | **0** | `credentials: set`，无值 |
| `{python} -m unittest tests.test_portability tests.test_doctor`（C-06） | **0** | `Ran 49 tests OK` |

`scope_drift`（基线 `39eb451`）：

- **R6 代码提交（`3156001..074a645`）**：1 条授权缺口 `docs/PORTABILITY-EXEMPTIONS.json`（T06 只有 `created`，续改无 `writes`）；过滤后 **0 条**。
- **含 R6 收据的最终范围（`39eb451..HEAD`）**：4 条 = `docs/PORTABILITY-EXEMPTIONS.json` 续改 + `tests/test_contract_checklist.py`（R5 授权的 T04 一行）+ `dispatch/DRW-0002/T06/receipt.md` 续改 + 督导并发提交 `dispatch/M1-CLOSE/issue-inventory.md`（G-37/G-38）。前 3 条是授权缺口，最后 1 条是督导提交。
- **原配方（`90e8b58..HEAD`）**：**3 条** = 2 条督导并发提交（`dispatch.md:8`、`issue-inventory.md:52`）+ 1 条授权的 `tests/test_contract_checklist.py`（T04 路径）。T06 代码/文档/测试其余 0 条。
- 建议 rev15：把 `docs/PORTABILITY-EXEMPTIONS.json` 加进 T06 `writes`；对“裁决授权的跨任务一行改动”与“dispatch 收据续改”给出可判定的声明形态。

### R6.5 R6 后的残余风险

1. **F1 是行式判据**：canonical 只认根层 `records` + 恰好一层祖先；YAML 允许的等价写法（如根层锚点/合并键）不在支持面内，遇到非映射行会被忽略而不是报错。
2. **F1 的 tab 规则**：含 tab 的缩进行整行出局；若凭据文件用 tab 缩进 canonical 键会判 `unset`。
3. **F2 的组合占位**：`<A>-<B>`、`{A}-{B}`、`%A%-%B%`、`$A$B` 都会报；纯占位不报。若真实凭据恰好是单个纯占位形态，会被漏报。
4. **冻结 69 处 / 9 条，due 2026-11-06（含当天）**：11-07 起拒绝（`expiry < today`），到期需复核；豁免仍是路径级。
5. **声明缺口**：豁免表续改、收据续改、R5 授权的跨任务一行改动均无法用 T06 机器块表达；均已逐条列在 §R6.4。

R6 完成。

T06 回执结束。
