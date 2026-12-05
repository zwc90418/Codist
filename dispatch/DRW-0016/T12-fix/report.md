STATUS: done

# DRW-0016/T12-fix 报告

## 结论

M6 收口预检剩下的两条回归都已修掉，且没有放宽任何门：

- `DRW-0016/T02/C-04`（`prd confirm --resign`）退 0。resign 不注册新版本，注册门
  （AC-156）不再挡它；身份/授权/越权校验保持原样。
- `DRW-0019/T01/C-07`（夹具根 `closure check`）不再被判“自指未执行”。自指判准收窄为
  **同根自指**，夹具根命令真跑并按真实退出码判定。
- 复审 P1 额外暴露并已堵上：收窄后异根 `closure confirm` 会真跑，它是写入口；夹具根的
  confirm 现在走既有隔离机制（整仓临时副本 + 路径重映射），不会写脏真实夹具。

最终证据 `run/gates.log` 9 行全部 `exit == expect`；全量 **2859 tests / OK**
（基线 2847 + 新增 12 条用例）。评审 r2 = **0 / 0 / 0**。

## 缺口 1：resign 被注册门挡住

**根因**：T12 把注册门接进 `prd_registration.write_confirmation`，而 `prd confirm
--resign` 走同一条路径。resign 只重算摘要、写新签名，把旧签名（digest/at）送进
`prd.resigned` 历史（REQ-111），**不注册新版本**；AC-156 约束的对象是“注册”，用注册门
挡 resign 是用错了门。

**改法**（`src/codist/prd_registration.py:321-411`）：注册门整段放进 `if not resign:`；
`resign=True` 时显式跳过 `review_checks#gates`，注释写明“resign 不注册新版本，注册门不
适用（AC-156 的对象是注册）”。函数入口的 `signature_problems(by, authorization)` 与
`IdentityError` 未改，仍在任何写盘/写账本之前执行；docstring 同步说明。

**证明**（`tests/test_t12fix_resign_gate.py`）：

1. `resign=True` + review-aware 根无评审记录 → 通过，`registration is None`、不落债、
   旧签名交给 `record`；
2. **同一根** `resign=False` + 无记录 → 仍抛 `RegistrationRefused(E_FIELD_MISSING)`，
   且不写盘；
3. `resign=True` 时 `operator` 无授权 / `supervisor` 越权 → 仍抛 `IdentityError`，
   文件不变、不先写账本。

## 缺口 2：夹具根 closure 命令被当成“自指”

**根因**：`_run_command` 只用 `_is_closure_run(argv)` 判模块名；只要命令里出现
`codist.closure` 就记为 `self_skipped`（未执行）。它跑的是
`tests/fixtures/review/p2-debt/closed` 夹具根，不是在复跑本次收口，导致 AC-73 的 CLI 面
永远没有证据。

**改法**（`src/codist/closure.py:272-328`、`481-494`）：

- 新增 `_is_self_closure_run(argv, base)`：缺 `--root`（cwd 就是本次根）或 `--root`
  解析后等于本次收口的根 → 自指；其他根（含 `tests/fixtures/**`）不是自指。
  `--help` 不算证据复跑；解析失败按自指 fail-closed；
- `_run_command` 改用 `_is_self_closure_run(argv, root)`；`_is_closure_run` 保留为纯
  模块调用识别；
- `--root` 解析复用仓库已有判据：抽出 `_resolve_root_argument`，`_under_fixtures` 改为
  复用它（行为逐字不变），没有另造一套路径判据。

**P1 收口**：异根 `closure confirm` 会追加 `milestone.closed` 并写
`docs/closure/<m>.json`。`_needs_isolation` 新增分支：夹具根的 `closure confirm` 走
整仓临时副本 + 现有路径重映射，`check` 仍不隔离。

**证明**（`tests/test_t12fix_self_closure.py`）：

- 同根（无 `--root` / `--root .` / 绝对仓库根）仍 `self_skipped=True`、
  `actual_exit is None`；
- 夹具根相对/`--root=`/绝对三种写法都不是自指；`_run_command` 真跑 M6 → 退 0；
- 同一夹具根换成不存在的 `M9` → 按子进程真实退出码 3 判定（不是伪装 0）；
- 夹具根 `confirm` 被隔离；真实执行后原夹具账本字节不变、原夹具无投影，而副本里有
  `docs/closure/M6.json`（证明写入口真的在跑）。

## 证据

| # | 命令 | 退出码 | 结果 |
|---|---|---|---|
| 01 | `py -m codist.prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md`（在 `%TEMP%\t12fix-copy` 副本根） | 0 | 新摘要 `4c94442a…`；旧签名 `defa5886…` 写入副本账本历史 |
| 02 | `py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed` | 0 | 缺口 0；内容摘要 `0f7bb9e8…` |
| 90 | `py -m unittest discover -s tests -t .` | 0 | **2859 tests / OK**（375.784s） |
| 91 | `py -m codist.plan --check` | 0 | — |
| 92 | `py -m codist.claims check` | 0 | — |
| 93 | `py -m codist.drawing registry rebuild --check` | 0 | — |
| 94 | `py -m codist.prd check prd/PRD-0001.md` | 0 | — |
| 95 | `py -m codist.review_debt check` | 0 | — |
| 96 | `py -m codist.doctor --skills` | 0 | — |

每个 `.out` 的 sha256 在 `run/gates.log`（本轮 9 行）；工具跑出的历史轮次保留在
`run/gates-r1.log`（P1 未修时）、`run/gates-r2-failed.log`（一次 90 退 1：新测试里的
字面量 `current.jsonl` 触发了既有 allowlist，改用 `Ledger(...).path` 后修好；**没有改
allowlist 或既有测试**）。

`run/01-resign.out` 首行注明“取自 `%TEMP%\t12fix-copy` 副本”，第 8–9 行是工具从副本账本
读出的**新增事件**：

```
# --- 副本账本新增事件（tool-appended；before_seq=240 after_seq=241）---
{"actor": {"id": "codist.prd", "role": "validator"}, ... "payload": {"confirmed_by": "agent",
 "digest": "4c94442ad9c3e50f18b6ef8b148a8298adee8fb865d639315a56d1416c6d2c38",
 "prd_hash": "c0978607e2aedc8661f559a75b6651c99fe479e3319b495bc30a1569bb451e7c",
 "superseded": {"at": "2026-11-07T00:00:00+08:00",
 "digest": "defa5886f9f9989dccf7fa0e189607eb1173da21e7d38ee465b6e00ef0ee6d19"},
 "validator": "codist.prd"}, "seq": 241, "type": "prd.resigned"}
```

## 评审计数

| 轮次 | P0 / P1 / P2 | 处置 |
|---|---|---|
| r1 | **0 / 1 / 0** | P1：收窄自指后异根 `closure confirm` 写入口未隔离。修：夹具根 confirm 进隔离 + 回归断言。 |
| r2 | **0 / 0 / 0** | 可以收口（`codex-r2.md`）。 |

评审者只读、未跑测试套件；`codex-r1.md` / `codex-r2.md` 为原始结论。

## 已知边界（事实，不粉饰）

1. **真实仓库根没有跑过 `codist.closure check/confirm` 或 `prd confirm`**（任务书禁止）。
   本轮证明的是两条缺口在副本/夹具根上的行为，不等于 M6 已经收口；M6 自身还差什么，
   以真实收口预检为准。
2. **`closure confirm` 指向仓库外非夹具根时不做隔离**：那是工作树之外的路径，与既有
   drawing mutator 判据同口径（只保护 `tests/fixtures/**` 与工作树），r2 评审认可。
3. **`prd.py::confirm()` 服务入口未改**：它仍只把 `root` 用于账本重签历史，不传给
   `write_confirmation`；注册门在 `write_confirmation` 内部自行 `_discover_root`。这是
   既有调用面，超出本轮两条缺口的范围。
4. **夹具 `p2-debt/closed/ledger/current.jsonl` 本身是空文件（仓库既有状态）**：所以
   “账本字节不变”单独不够强；隔离回归同时断言原夹具投影不存在、副本投影存在，隔离失效
   时用例必红。真实夹具账本/投影本轮未被写入（r1/r2 评审均核对）。
5. **证据里的绝对临时路径是工具捕获的 stdout**（`%TEMP%` 副本与 unittest 临时目录），
   与既有 T12 证据同口径；`gates.log` 本身只记 cmd/exit/expect/out/sha256，没有手写时刻。
6. **新增 12 条用例**（resign 2 条 + 自指 6 条 + 隔离 4 条），全量从 2847 变为 2859；
   没有 `skipTest`、空断言、改既有测试，也没有为变绿改夹具或放宽判据。
