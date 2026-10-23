# T07 实现记录（DRW-0001 rev22）

> 结论：**凭据按记录键认（grant / legacy 两种形状都过）、拒绝时按 message 报；提交 `9621f38` 被反向判为 0。**

## 1. 身份与参数

| 项 | 值 |
|---|---|
| 图纸 | `DRW-0001` rev22，`drawing_hash = c9c0b13f…` |
| 任务 | `T07`，rev22 新增 D-05 / D-06，收据 C-05 |
| 提交 | `9621f38`（4 文件） |

## 2. 交付

### D-05 凭据按记录键认

`_read_secret` 不再按 `kind` 的**取值**认记录：

1. 先找规范键 `records/client-connection/browser-session` 下的 `kind`；
2. 找不到再接受 `records` 数组的 `@<下标>` 形式，但要求该记录 `kind ∈ {client-connection, grant}`；
3. 候选必须**恰好一条**；
4. `kind` 认不出时报 `ValueError` → CLI 转成 `E_DSH_AUTH`（凭据缺失），不是 `E_DSH_UNREACHABLE`。

实测：`kind: grant` 与 `kind: client-connection` 两种形状签出**逐字节相同**的 cookie。

### D-06 拒绝时按 message 报

`_post` 里 `result.ok is not True` 时，detail 从固定文案 `DSH operation rejected` 改成 `DSH operation rejected: <message>`：

- message 截断到 **≤200 字符**；
- 控制字符换成空格；
- **长 base64url 串（≥32 字符）与 `dsh-auth-*` / `v1.*` 片段打码成 `<redacted>`**——服务端可能把收到的 cookie 原样回显；
- 服务端没给 message 时退回固定文案。

`docs/DSH-BRIDGE.md` §2 的样例改成当前形状（规范键 + `kind: grant`），并写明"判据是记录键、不是 kind"；§5 的失败表改成"detail 里带截断 message"。

收据 `tests/test_dsh_bridge_rev22.py`（9 条）：grant 与 legacy 同 cookie；数组下标形状仍可用；两个夹具文件一致；键名不对 → `E_DSH_AUTH`；未知 kind 被拒；message 出现在 detail；message 截断且压平；缺 message 用固定文案；detail 不回显密钥。

新夹具 `tests/fixtures/dsh/credentials-grant.yaml`（公开测试密钥 `bytes(range(32))`，不是真凭据）。

## 3. 收据实跑

```
$env:PYTHONPATH='src'
python -m unittest tests.test_dsh_bridge        → Ran 28 tests, OK
python -m unittest tests.test_dsh_bridge_rev22  → Ran 9 tests, OK
```

## 4. 债务

| 债务 | 依据 |
|---|---|
| `--title` 仍未使用 | T07 r1 的 p2 |
| `--base ""` 的语义 | T07 r1 的 p3 |
| YAML 只支持子集 | T07 r1 的 p3 |
