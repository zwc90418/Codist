**结论：不能收。** 有 1 条 p1 阻断：W-13 要求的“密钥文件缺失时退出 2 并打印 `E_DSH_AUTH`”当前实现没有做到；实测结果是退出 3、打印 `E_USAGE`，而且 25 条测试没有覆盖这个负例。四态、golden（基准样例）、两次 POST、无真实网络、无泄密、prompt 文件参数错误等其余主要检查项均通过；另有 3 条 p2、1 条 p3 不阻断。

| 位置 | 现象 | 依据 | 建议 | 级别 |
|---|---|---|---|---|
| [dsh_bridge.py:264-266](src/codist/dsh_bridge.py#L264-L266)、[:247-255](src/codist/dsh_bridge.py#L247-L255)、[:144-145](src/codist/dsh_bridge.py#L144-L145)；[DRW-0001.md:586](drawings/DRW-0001.md#L586)、[:592](drawings/DRW-0001.md#L592) | 当 `--credentials tests/fixtures/dsh/missing.yaml` 时，`_read_secret` 抛出 `FileNotFoundError`，被 `except (ValueError, OSError, UnicodeError, RecursionError)` 统一归为 `E_USAGE`，退出 3；W-13 要求退出 2、首行 `E_DSH_AUTH`，且不打印密钥 | 实测：`E_USAGE: invalid arguments or unreadable/invalid input files` / `EXIT=3`；[prompt.md:18](dispatch/DRW-0001/T07/r1/prompt.md#L18) 明确 W-13 在任务范围内；[prompt.md:63](dispatch/DRW-0001/T07/r1/prompt.md#L63) 的“文件不可读→3”与 W-13 冲突，worker 未按 [prompt.md:109](dispatch/DRW-0001/T07/r1/prompt.md#L109) 提 `propose(repair)` | 把凭据文件读取失败单独包成 `BridgeError(AUTH, "DSH credentials unavailable")`，退出 2；prompt 文件错误仍保持退出 3；若认为 3 才对，必须先 `propose(repair)` 改 W-13，不能沉默选择；补 W-13 回归测试 | **p1** |
| [test_dsh_bridge.py:237-245](tests/test_dsh_bridge.py#L237-L245)、[:220-226](tests/test_dsh_bridge.py#L220-L226)；[dsh_bridge.py:254](src/codist/dsh_bridge.py#L254) | 测试的 `FileNotFoundError`/`PermissionError`/`UnicodeError` 都先落在 prompt 文件上（`main` 先读 prompt），没有“凭据文件缺失”用例；`test_missing_environment_fails_closed` 只断言 `E_DSH_` 前缀，未区分 `E_DSH_AUTH` 与 `E_DSH_UNREACHABLE` | 测试行；`python -m unittest tests.test_dsh_bridge` → `Ran 25 tests ... OK`，全绿但漏掉 W-13 | 增加 `--credentials missing.yaml` 的断言：退出 2、首行 `E_DSH_AUTH`、`opened.assert_not_called()`、输出无 secret；把缺失环境变量的两个子例分别断言精确码 | p2（证据缺口，与 p1 同源，修 p1 时必须补） |
| [dsh_bridge.py:229-234](src/codist/dsh_bridge.py#L229-L234)、[:208-210](src/codist/dsh_bridge.py#L208-L210)、[:259](src/codist/dsh_bridge.py#L259) | `--title` 被设为 required 并校验非空，但既没有进入 `session/create` 请求，也没有进入 stdout；派工标题被静默丢弃 | 文件行；create 请求只有 `workspaceId`/`agentPreset`；输出只有 `sessionId`/`workspaceId` | 若 DSH 支持标题，传入；否则在 D-02/help 里写明 title 仅用于本地标识或删除 required；补一条 title 行为测试 | p2（不影响 D-02 的命令表面，但属于无实际作用的参数） |
| [dsh_bridge.py:201-202](src/codist/dsh_bridge.py#L201-L202)；[DSH-BRIDGE.md:124](docs/DSH-BRIDGE.md#L124) | `result.ok=false` 的 detail 固定为 `"DSH operation rejected"`，丢掉服务端 `error.message`；docs 要求“按 message 报，别猜” | 文件行；`create-rejected.json` 有 `"message":"workspace rejected"`；测试只断码不断 detail | 在确认不含 secret 的前提下带出 `error.message`，或明确接受通用 detail 并同步 docs/测试 | p2（诊断信息，不阻断四态） |
| [dsh_bridge.py:243-245](src/codist/dsh_bridge.py#L243-L245)；[test_dsh_bridge.py:247-255](tests/test_dsh_bridge.py#L247-L255) | 显式 `--base ""` 被 `if not base` 判为“缺省”，输出 `E_DSH_UNREACHABLE` 退出 2；审查项 4 的“`--base` 非法→3”没有覆盖空串 | 实测：`E_DSH_UNREACHABLE: set --base or DSH_WEB_URL` / `EXIT=2`；非法 base 测试列表无空串 | 明确空串算“缺省”（2）还是“非法”（3），补测试；若按审查项 4，改为 3 | p3（边界口径） |

**已核对（通过）**

- **golden 逐字节**：我用独立脚本重算 name/value，与 [test_dsh_bridge.py:25-30](tests/test_dsh_bridge.py#L25-L30) 一致；payload 为 `127.0.0.1:9`、`1700000000000`、`1700604800000`（正好 7 天）；JSON `separators=(",",":")`、`ensure_ascii=False`、HMAC-SHA256、base64url 无填充均与 [DSH-BRIDGE.md:39-55](docs/DSH-BRIDGE.md#L39-L55) 一致。
- **四态**：401 在两个阶段均 `E_DSH_AUTH`（没有退化成 UNREACHABLE）；`URLError`/`ConnectionRefusedError`/`TimeoutError` → `E_DSH_UNREACHABLE`；create `ok:false` → `E_DSH_CREATE_REJECTED`；prompt 4xx → `E_DSH_PROMPT_REJECTED`。create 失败时 `opened.call_count==1`，确实没有投 prompt。
- **成功路径**：两次 POST 的 URL `/api/session/create`、`/api/session/prompt`，方法、Cookie、`workspaceId`、`sessionId`、`content` 均有断言（[test_dsh_bridge.py:171-202](tests/test_dsh_bridge.py#L171-L202)）。
- **密钥/网络**：模块无写文件、无日志（[dsh_bridge.py:3-4](src/codist/dsh_bridge.py#L3-L4)）；CLI 输出无 secret、无 `dsh-auth-`、无 Traceback；测试 patch 了 socket 与 `urlopen`，并禁止文件写（[test_dsh_bridge.py:51-100](tests/test_dsh_bridge.py#L51-L100)）；C-02 只用 `127.0.0.1:9`，未访问 55087。
- **CLI 参数错误**：缺 `--workspace`/`--prompt-file`、prompt 文件不可读、非法 base（ftp、userinfo、path、query、fragment、超范围端口、换行）均为 3、无 Traceback、`opened.assert_not_called()`；C-02 为 2，首行 `E_DSH_UNREACHABLE`。
- **模块边界**：`dsh_bridge.py` 270 行（≤400），只 import 标准库，无 `codist.ledger`；`git status --short` 只有三个允许的新文件（外加 dispatch 记录），未改其他模块、图纸、PRD、账本。
- **测试条数**：`python -m unittest discover -s tests -t .` → `Ran 389 tests ... OK`；`python -m unittest tests.test_dsh_bridge` → `Ran 25 tests ... OK`。

**未验证/风险**

- C-01 的历史红色测试在只读审查中无法复跑（模块已存在）；只能确认当前 C-03/C-04 绿、C-02 实跑为 2/`E_DSH_UNREACHABLE`。
- `_read_secret` 是手写 YAML 子集（[dsh_bridge.py:106-158](src/codist/dsh_bridge.py#L106-L158)），只覆盖块式 list/mapping；真实 `.credentials.yaml` 未联调。若真实文件含 flow style、block scalar 或多个 `client-connection` 记录，会 fail-closed；建议下一轮用脱敏真实结构补 fixture（当前按合同 fixture 形态不算 p1）。

REVIEW-END
