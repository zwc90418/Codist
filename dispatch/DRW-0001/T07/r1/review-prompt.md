# 独立评审：DRW-0001 rev21 / T07

你是独立评审者。仓库根。只读审查，不要修改文件、不要 git 写操作、不要 commit、不要安装依赖、不要碰真实 DSH。

## 输入

- `drawings/DRW-0001.md` rev21 T07 段 / `dispatch/DRW-0001/T07/r1/prompt.md`
- worker 回执：`dispatch/DRW-0001/T07/r1/worker.md`（不要相信，自己跑）
- 改动：`src/codist/dsh_bridge.py`、`tests/test_dsh_bridge.py`、`tests/fixtures/dsh/`

## 合同

- D-01 `sign_cookie` / `create_session` / `send_prompt`：32 字节密钥签 `dsh-auth-<b64url(sha256(authority))>=v1.<body>.<hmac>`；authority 由 base 推出；密钥只在内存，不落盘/日志/prompt/账本。
- D-02 CLI `new --title T --prompt-file P --workspace W [--base host:port] [--credentials PATH]`：成功打印 `{sessionId, workspaceId}`；DSH 失败打印 `{code}: {detail}` 退出 2；base 缺省 `DSH_WEB_URL`，credentials 缺省 `DSH_HOME/.credentials.yaml`。
- D-03 测试：golden cookie 逐字节；四态假端点（401/连不上/create ok:false/prompt 4xx）各返回 `E_DSH_AUTH`/`E_DSH_UNREACHABLE`/`E_DSH_CREATE_REJECTED`/`E_DSH_PROMPT_REJECTED`；成功路径断言两次 POST 路径与方法；全程无真实网络。
- D-04 fixtures：prompt.txt、固定密钥 credentials.yaml、四份假响应；`127.0.0.1:9` 默认不可达。

## 自跑（仓库根，`PYTHONPATH=src`）

- `python -m unittest discover -s tests -t .`（应 0，389 条左右）
- `python -m unittest tests.test_dsh_bridge`（0，25 条左右）
- **不要**跑不带 `--base` 的真实 CLI；也不要访问 55087。用 fixture 的 `--base 127.0.0.1:9` 跑：
  `python -m codist.dsh_bridge new --title t --prompt-file tests/fixtures/dsh/prompt.txt --workspace W --credentials tests/fixtures/dsh/credentials.yaml --base 127.0.0.1:9` → 2，首行 `E_DSH_UNREACHABLE:`
- 若需要成功路径，用测试里的 mock/假端点，不要真连 DSH。

## 重点判断

1. `sign_cookie` 是否与 `docs/DSH-BRIDGE.md` 逐字节一致：name、payload JSON 分隔符、HMAC、base64url 无填充、7 天有效期；golden 是否真的锁住字节。
2. 四态是否各自的码；401 是否不会退化成 UNREACHABLE；create `ok:false` 与 prompt 4xx 是否分开；成功路径两次 POST 的 URL/method/body/Cookie。
3. 密钥是否只在内存：输出/日志/临时文件是否无 secret、无 `dsh-auth-`；测试是否禁止写盘和真实 socket。
4. CLI 参数/输入错误（缺 `--workspace`/`--prompt-file`、文件不可读）是否 3、无 Traceback；`--base` 非法是否 3 且不发 HTTP。
5. `--title` 是否被使用（若只解析不使用，是否影响合同；给出级别）。
6. `dsh_bridge` 是否 import `codist.ledger`/写账本/改其他模块；`file_lines` ≤400。
7. 测试是否空断言/只断退出码/把真实网络 mock 成永远成功。
8. 已知 T01/T02/T04/T05 债务不重复当阻断。

## 输出

- 结论：**能收** 或 **不能收**（只有 p0/p1 阻断）。
- 表格：位置 / 现象 / 依据（文件行或命令输出）/ 建议 / 级别；每条指到具体文件行或命令输出。
- 最后一行 `REVIEW-END`。中文，结论先行，表格优先。
