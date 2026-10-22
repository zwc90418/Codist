# T07 repair r2：W-13 凭据缺失出口

你在 r1 的实现被独立复审判 **不能收**，1 条 p1：

- W-13：`--credentials tests/fixtures/dsh/missing.yaml` 必须退出 **2**、首行 `E_DSH_AUTH`、不打印密钥、不发 HTTP。
- 当前 `_read_secret` 抛 `FileNotFoundError`，被 `main` 的 `except (ValueError, OSError, UnicodeError, RecursionError)` 归为 `E_USAGE`，退出 3；25 条测试也没有这个负例。

## 只修这一条（可连同同源小项）

1. `main` 里把**凭据读取/解析失败**单独包成 `BridgeError(AUTH, "DSH credentials unavailable")`，退出 2；错误详情不得含 secret/路径中的敏感值。
2. `--prompt-file` 不可读/缺参仍保持退出 3（`E_USAGE`）；不要把它们混进 AUTH。
3. 补测试：
   - `new ... --credentials tests/fixtures/dsh/missing.yaml --base 127.0.0.1:9` → 2、首行 `E_DSH_AUTH`、`opened.assert_not_called()`、输出无 secret/无 `dsh-auth-`；
   - 凭据内容非法（例如 secret 被改坏）→ 2、`E_DSH_AUTH`，不发 HTTP；
   - prompt 文件缺失仍 3、`E_USAGE`，与 W-13 区分。
4. 更新回执。

## 不修（记为债务，不要扩大改动）

- `--title` 当前只解析不使用（p2）：保留，r2 回执里写明债务。
- `result.ok=false` 的 detail 固定、不带服务端 message（p2）：保留。
- `--base ""` 的 2/3 边界（p3）：保留当前“空串=缺省→2”，r2 回执写明。
- 不改 golden/四态/成功路径/无网络/无泄密等已通过项。

## 起点与命令

- 当前 `src/codist/dsh_bridge.py`、`tests/test_dsh_bridge.py`、`tests/fixtures/dsh/` 已存在；只改 `dsh_bridge.py` 与 `test_dsh_bridge.py`，不新增模块。
- 基线：`python -m unittest discover -s tests -t .` 应 389 OK。
- 收尾跑：
  - `python -m unittest tests.test_dsh_bridge`（0）
  - `python -m unittest discover -s tests -t .`（0）
  - `python -m codist.dsh_bridge new --title t --prompt-file tests/fixtures/dsh/prompt.txt --workspace W --credentials tests/fixtures/dsh/missing.yaml --base 127.0.0.1:9` → 2，首行 `E_DSH_AUTH`
  - 原 C-02（`--credentials tests/fixtures/dsh/credentials.yaml --base 127.0.0.1:9`）→ 2，`E_DSH_UNREACHABLE`
- 不跑 git、不联网、不碰真实 DSH。

回执最后一行 `T07 repair r2 回执结束。`
