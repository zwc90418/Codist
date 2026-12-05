# DRW-0016 / T06 收据：影响面通道④在 milestone_confirm 可达

> 任务：`drawings/DRW-0016.md` T06（REQ-110；AC-134 及 N1 基础设施复跑前提）。
> 本文件只记**实际跑过**的命令、退出码与证据；逐条输出在 `run/*.out`，哈希在 `run/gates.log`。
> 结论：C-01 / C-02 / C-03 全部 exit 0；`grant-channel` 夹具补齐后 `impact status`
> **通道④ = 可用**，整段 stdout 见 §2。全量套件 `Ran 2777 / OK`。

## 1 逐条命令 → 退出码 → AC case

| # | 命令 | 期望 | 实际 | AC case | 原始输出 |
|---|---|---|---|---|---|
| C-01 | `py -m unittest tests.test_audit_impact_channel -v` | 0 | **0**（8 tests OK） | AC-134 / N1（通道④） | `run/01-impact-channel.out` |
| C-02 | `py -m codist.impact status --root tests/fixtures/audit/grant-channel` | 0 | **0**（通道④ 可用） | AC-134 / N1 | `run/02-grant-status.out` |
| C-03 | `py -m unittest tests.test_audit_fixes.WaiverGrant -v` | 0 | **0**（3 tests OK） | AC-134/c1 c2 c3 | `run/03-waiver-grant.out` |

## 2 `status` 通道表前后对照

### 2.1 补夹具前（任务书实测的现状）

```
没有可判定的 (prd, arch) 对
E_IMPACT_MISSING /level: 账本没有 (prd, arch) 对可判定
EXIT=2
```

原因：夹具只有 `arch/grants/GRANT-001.json`，没有 PRD/ARCH 注册事件，也没有影响面记录。

### 2.2 补夹具后（`run/02-grant-status.out` 全文）

```
生效点 seq=2
当前对 PRD-0001.rev1__ARCH-0001.rev1：等级 major
  affected.components: —
  affected.modules: —
  affected.milestones: ['M6']
  affected.drawings: —
hold=True  记录=tests/fixtures/audit/grant-channel/arch/impacts/PRD-0001.rev1__ARCH-0001.rev1.json
  通道① 相对上一对新 PRD + 新 ARCH 均注册且判定非 major：不可用（当前对 PRD-0001.rev1__ARCH-0001.rev1 判定 major）
  通道② PRD 回滚（新 revision + revert_of）：不可用（revert_of=None（该 rev 的语义内容必须等于当前 PRD，且记录本身有效））
  通道③ 单边再升版（PRD 再升版或 ARCH 回滚）且判定非 major：不可用（PRD rev1 / ARCH rev1 判定 major）
  通道④ operator 授权的独立任务：可用（1 条未过期授权（只放行授权项，不清除全局 hold））
  授权 G-0001 task=M6/T01 scope={'drawings': [], 'milestones': ['M6']} 到期=2026-12-31T23:59:59+08:00
```

`hold=True` 是预期的：影响面等级是 `major`，通道④ 只放行授权 scope 命中的 `M6`，
不清除全局 hold，也不把影响面记成 `none`。

## 3 夹具内容与哈希链（自带小账本，不指向真实账本）

| 文件 | 内容 |
|---|---|
| `prd/PRD-0001.md` | PRD rev1 正文（机器块） |
| `prd/PRD-0001.rev1.json` | 注册产物：`prd_hash=b25595cf9e92beb62a4773ae7fb18ba82e6f4e1d9381d2d7a7e2697a7bbaab1b` |
| `prd/REGISTRY.json` | 同一 `prd_hash` 的登记 |
| `arch/ARCH-0001.md` + `arch/ARCH-0001.rev1.md` | ARCH rev1（`arch@3`，`content_digest=1c5c87bdd04d20d07327887fd37798efaa2a8a2d9ae98463db3b00adc71a6b26`），快照与正文一致 |
| `arch/impacts/PRD-0001.rev1__ARCH-0001.rev1.json` | 影响面记录：pair 正确、`level=major`、`affected.milestones=["M6"]`、`evidence.diff_sha256` 与记录内 diff 自洽 |
| `arch/grants/GRANT-001.json` | 原样保留：`schema=codist/impact-grant@1`、`scope.milestones=["M6"]`、`expires_at=2026-12-31T23:59:59+08:00`（未过期） |
| `ledger/current.jsonl` + `ledger/HEAD.json` | 夹具自带账本；2 条事件，哈希链自洽 |

账本自洽事实（评审只读重算，`codex-r1.md` §③）：

- 事件 1 `prd.registered`：`seq=1`、`prev_hash=64 个 0`、`prd_hash=b25595cf…bbaab1b`；
- 事件 2 `arch.registered`：`seq=2`、`prev_hash=事件 1 的 hash d17f9449…`、`arch_hash=1c5c87bd…71a6b26`，
  其 `prd` pin = `{PRD-0001, rev1, b25595cf…bbaab1b}`；
- `HEAD.json`：`last_seq=2`、`last_hash=97cd683941fd65564759404dac4db42b94de9b27cd16ab470ffb3c202af1dd73`
  = 事件 2 的 hash；
- 所有事件/记录/授权的路径都是相对夹具根的 `arch/…`，没有盘符、绝对路径、`..` 逃逸或链接；
  没有任何引用指向仓库根的真实 `ledger/` / `prd/` / `arch/`。

生成器：`dispatch/DRW-0016/T06/make_fixture.py`。PRD hash 用 `codist.canonical.prd_hash`、
ARCH hash 用 `support.append_arch` 的 `content_digest`、影响面记录用 `support.write_impact`
的 `make_record`、账本用 `Ledger.append`；**没有手拼 hash**。现有 GRANT-001.json 是
“读原字节 → 重建目录 → 原样写回”。

## 4 口径偏差（不伪造）

任务书要求账本有 `prd.registered` / `arch.registered` / `arch.impact.recorded` 三条事件。
仓里 `codist.ledger_core.EVENT_TYPES` **没有** `arch.impact.recorded`：
影响面记录是 `arch/impacts/*.json` 文件（`arch_impact.write_record`），不是账本事件。
生成器只写两条合法事件 + 记录文件；伪造未登记的事件类型会被 `Ledger.append` 直接拒绝，
也会破坏账本闭集。评审 r1 已判定这一点可接受（P0=0 P1=0 P2=0）。

## 5 证据与门

- 任务级证据：`run/01`…`run/03`；`run/gates.log` 每行带 `exit=` + sha256。
- 全量套件：`../T04-T06/run/90-unittest-all.out` → `Ran 2777 tests` / `OK`。
- 合批门 `91`–`97` 全部 exit 0。

## 6 没碰的目录 / 没 Git

- 只写：`tests/fixtures/audit/grant-channel/`、`dispatch/DRW-0016/T06/`、
  `dispatch/DRW-0016/T04-T06/`。
- 没碰：`src/`、`prd/`、`arch/`、`drawings/`、真实 `ledger/`、`reviews/`、`skills/`；
  没有改任何既有测试文件。
- 没 Git：没有 add / commit / reset / checkout / clean。
