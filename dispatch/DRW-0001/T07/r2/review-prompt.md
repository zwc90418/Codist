# T07 repair 复审（r2）：W-13 出口

你是独立复审者。仓库根。只读，不要修改文件、不要 git 写操作、不要 commit、不要碰真实 DSH。

## 背景

r1 复审判 **不能收**，1 条 p1：W-13 要求 `--credentials tests/fixtures/dsh/missing.yaml` 退出 2、首行 `E_DSH_AUTH`、不发 HTTP；当前却是 3、`E_USAGE`。

r2 只修这一条：
- 凭据读取/解析失败 → `BridgeError(AUTH, "DSH credentials unavailable")` → 2；
- `--prompt-file` 缺失/不可读仍 3 `E_USAGE`；
- 新增 W-13 与凭据非法负例，断言 HTTP 未调用、无 secret。
- p2 `--title` 仅解析、p2 ok:false detail 固定、p3 `--base ""` 仍按缺省，均保留为债务，不阻断。

## 自跑

- `python -m unittest discover -s tests -t .`（应 0，392 条左右）
- `python -m unittest tests.test_dsh_bridge`（0，28 条左右）
- `python -m codist.dsh_bridge new --title t --prompt-file tests/fixtures/dsh/prompt.txt --workspace W --credentials tests/fixtures/dsh/missing.yaml --base 127.0.0.1:9` → **2**，首行 `E_DSH_AUTH:`
- `python -m codist.dsh_bridge new --title t --prompt-file tests/fixtures/dsh/missing.txt --workspace W --credentials tests/fixtures/dsh/credentials.yaml --base 127.0.0.1:9` → **3**，`E_USAGE:`
- 原 C-02（fixture credentials，`--base 127.0.0.1:9`）→ 2，`E_DSH_UNREACHABLE:`
- 四态（401/连不上/create ok:false/prompt 4xx）仍各自的码；golden cookie 仍逐字节；两次 POST 路径/方法/body 不变；测试无真实网络、无写盘、输出无 secret/`dsh-auth-`。

## 判断

1. W-13 是否真修：缺失凭据 2 + `E_DSH_AUTH` + 不发 HTTP + 不打印敏感值；prompt 缺失仍 3，不混。
2. 凭据内容非法（坏 secret/重复/歧义记录）是否 2 `E_DSH_AUTH`，不是 3；测试是否覆盖。
3. r1 已通过项是否回归：golden、四态、成功路径、无网络、无泄密、`dsh_bridge` 无 ledger/无写盘。
4. p2/p3 债务是否只记录、不阻断；有无新的 p0/p1。

## 输出

- 结论：**能收** 或 **不能收**（只有 p0/p1 阻断）。
- 表格：位置 / 现象 / 依据 / 建议 / 级别；每条指到文件行或命令输出。
- 最后一行 `REVIEW-END`。中文，结论先行。
