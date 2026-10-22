**结论：能收。** W-13 已真正修复：凭据缺失或解析失败都会返回 2（退出码）和 `E_DSH_AUTH`，且发生在任何 HTTP 调用之前，输出只含静态详情；prompt 缺失仍返回 3 和 `E_USAGE`，两类错误未混淆。r1 已通过的 golden、四态、成功路径、无真实网络、无泄密、无 ledger、无写入磁盘均无回归。未发现新的 p0/p1；仅剩 2 条既有 p2 和 4 条 p3，均不阻断。

| 位置 | 现象 | 依据 | 建议 | 级别 |
|---|---|---|---|---|
| [dsh_bridge.py:229-230](src/codist/dsh_bridge.py#L229-L230)、[test:196-197](tests/test_dsh_bridge.py#L196-L197)、[worker.md:14](dispatch/DRW-0001/T07/r2/worker.md#L14) | `--title` 仍只解析，不进入 create 请求或 stdout | create 请求断言只有 `workspaceId`/`agentPreset`；r2 回执已列为债务 | 下一轮决定传 title 或删 required，并补行为测试 | p2（既有债务，不阻断） |
| [dsh_bridge.py:201-202](src/codist/dsh_bridge.py#L201-L202) | `result.ok=false` 的 detail 仍固定为 `DSH operation rejected` | 文件行；r2 回执已列为债务；测试只断码 | 带出脱敏 message，或同步 docs/测试 | p2（既有债务，不阻断） |
| [dsh_bridge.py:243-245](src/codist/dsh_bridge.py#L243-L245) | 显式 `--base ""` 仍当“缺省”→2 `E_DSH_UNREACHABLE` | 实跑：`EXIT=2`、`E_DSH_UNREACHABLE: set --base or DSH_WEB_URL`；回执已列 | 保留当前口径并补边界测试/写明 | p3（既有边界，不阻断） |
| [test:298-316](tests/test_dsh_bridge.py#L298-L316) | 测试名含 ambiguous，但用例只有“0 候选/重复路径”，无“两条 `kind: client-connection`”记录 | 我手工构造两条记录实跑：`2`、`E_DSH_AUTH: DSH credentials unavailable`、无 secret；该分支本身已由 0 候选用例覆盖 | 补一条两记录用例，名实相符 | p3（证据小缺口，不阻断） |
| [test:220-227](tests/test_dsh_bridge.py#L220-L227) | 缺环境变量的两个子例仍只断言 `E_DSH_` 前缀，未精确区分 AUTH/UNREACHABLE | 文件行；不过 W-13 与无连接已有精确码测试兜底 | 改为精确断码 | p3（测试强度，不阻断） |
| 命令行（仓库根） | 裸跑 `python -m codist.dsh_bridge` 在本 checkout 报 `ModuleNotFoundError`、退出 1；设 `PYTHONPATH=src` 后得到题面期望的 2/3 | 实跑输出；`tests/__init__.py` 会注入 `src`，故 392 条测试不受影响 | 明确运行方式（editable install 或 `PYTHONPATH=src`）；非 r2 引入 | p3（环境注记，不阻断） |

**已核对通过（无回归）**

- **W-13**：[dsh_bridge.py:255-258](src/codist/dsh_bridge.py#L255-L258) 把凭据异常统一包成 `BridgeError(AUTH, "DSH credentials unavailable")`；实跑 `--credentials .../missing.yaml` 得 `EXIT=2`、`E_DSH_AUTH: DSH credentials unavailable`；[test:229-234](tests/test_dsh_bridge.py#L229-L234) 走 `__main__` 路径，断言退出 2、stdout 空、stderr 精确、`opened.assert_not_called()`；输出无 secret/`dsh-auth-`/Traceback（[test:96-100](tests/test_dsh_bridge.py#L96-L100)）。
- **凭据非法**：坏 secret、截断、未闭合引号、重复字段等 9 例均 2 `E_DSH_AUTH`、无 HTTP（[test:298-316](tests/test_dsh_bridge.py#L298-L316)）；另用真实文件复验“prompt.txt 当凭据”“目录当凭据”→均为 2 `E_DSH_AUTH`；未见路径或密钥泄露。
- **prompt 缺失仍 3**：实跑 `EXIT=3`、`E_USAGE: ...`；[test:257-265](tests/test_dsh_bridge.py#L257-L265) 同时覆盖“凭据也存在/不存在”，未与 AUTH 混。
- **C-02**：原命令（fixture 凭据、`127.0.0.1:9`）实跑 `EXIT=2`、`E_DSH_UNREACHABLE: DSH connection failed or timed out`。
- **golden**：我用独立脚本重算 name/value/HMAC，结果与 [test:110-119](tests/test_dsh_bridge.py#L110-L119) 逐字节一致；payload 为 `127.0.0.1:9`、`1700000000000`、`1700604800000`（正好 7 天）。
- **四态与成功路径**：401（两阶段）→AUTH、连不上→UNREACHABLE、create `ok:false`→CREATE_REJECTED、prompt 4xx→PROMPT_REJECTED；成功路径两次 POST 的 URL/方法/body/Cookie 断言齐全（[test:142-202](tests/test_dsh_bridge.py#L142-L202)），`_post` 与请求体未被 r2 改动。
- **无网络/无写盘/无泄密/无 ledger**：测试 patch socket（[test:51-55](tests/test_dsh_bridge.py#L51-L55)）与所有写入口（[test:79-81](tests/test_dsh_bridge.py#L79-L81)）；模块只 import 标准库、无 `codist.ledger`、无写文件；274 行 ≤400。
- **测试与范围**：`python -m unittest discover -s tests -t .` → `Ran 392 tests ... OK`；`python -m unittest tests.test_dsh_bridge` → `Ran 28 tests ... OK`；`git status` 中本任务仍只有 `dsh_bridge.py`、`test_dsh_bridge.py`、`tests/fixtures/dsh/` 与 T07 记录（另见无关的 T06 dispatch 目录出现，非本复审改动）。

**未验证/风险**：未接触真实 DSH 与真实 `.credentials.yaml`；手写 YAML 子集对 flow style、block scalar 等仍 fail-closed，属既有限制，不影响本轮 W-13。

REVIEW-END
