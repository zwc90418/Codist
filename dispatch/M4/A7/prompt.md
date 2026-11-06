# A7（M4.5 链完整性）施工派工：PRD 按码收紧 / registry 重建 / payload 形状 / 跨进程锁

> 你是**施工会话**（worker），不是督导。仓库根 `F:\codist`，分支 `main`。
> 开工先实测：`git rev-parse --short HEAD`（应为 `745e9a3`）、账本 **175**、全量 **2104**、
> `git status --porcelain` 为空、`py -3 -m codist.closure check --milestone M4 --json` 为
> `ok:true/closed:true/event_digest_matches:true`（可后置复跑）。
> 本轮是 M5 开工前的“链完整性”轮：只做 4 件与账本/门禁可信度有关的事，**0 账本事件**。
> 评审：codex 只读（`gpt-6-astra` / `high`），到 `P0=0 / P1=0`。

## 0 硬边界

1. **不写真实账本**（保持 175）、**不提交 Git**、**不改已注册产物**
   （`drawings/DRW-*.md`、`drawings/*.rev*.json`、`drawings/REGISTRY.json`、`prd/**`、`arch/**`、
   `docs/plan.milestones.json`）。`drawing registry rebuild` 在真实仓库只许**零字节变化**
   （先 `--check` 再加 `git diff` 收据）。
2. 允许改：`src/codist/prd.py`、`src/codist/prd_checks.py`、`src/codist/drawing.py`、
   `src/codist/drawing_registry.py`、`src/codist/ledger_core.py`、新增 `src/codist/ledger_shapes.py`、
   `tests/**`（新增 + 必要修订）、`docs/DRAWING-CODES.md`（若加码）、`dispatch/M4/A7/**`。
3. 若历史账本里有任何事件 payload 过不了新形状校验：**停下写 blocked.md**（列出 seq/type/差异），
   不许改历史事件、不许把形状放宽到“什么都不查”。
4. 失败就停：`blocked.md` + `DONE.md` 记 `status: blocked`。
5. 每个新 pwsh：`$env:PYTHONPATH=(Resolve-Path .).Path + '\src'`；用 `py -3`；
   全量 `py -3 -m unittest discover -s tests -t .`。

## 1 `prd check --fail-on <CODE>`（AC-68/AC-69 的按码收紧）

现状：`prd check` 的 11–17 条 `E_AC_UNREACHABLE` 是 `severity=warn`，`--strict` 一刀切；
缺“只把指定码升为 error”的开关。

要求：

1. `python -m codist.prd check <file> --fail-on E_AC_UNREACHABLE`：可重复（多个 `--fail-on`，
   也可逗号分隔），命中该码的 finding 视为 blocking，退出码 **3**（与既有拒绝码一致）。
2. 不传 `--fail-on` 时行为与现在逐字一致（warning 不阻断，`--strict` 语义不变）。
3. 未知码/空码 → argparse 退 2，stderr 首行 `E_*` 文案；不静默忽略。
4. `--strict` 与 `--fail-on` 同时出现时取更严（等价于所有 warning 升 error）。
5. 测试 `tests/test_prd_fail_on.py`：无 flag 时 exit 0、带 flag 时 exit 3 且输出含该码、
   多码、逗号、空码退 2、`--strict` 不变、真实 PRD 上复跑
   `py -3 -m codist.prd check prd/PRD-0001.md --fail-on E_AC_UNREACHABLE` 退出 3（这是**预期**，写进 report）。

## 2 `drawing registry rebuild`（registry 与账本缺事件的修复面）

事实：`drawing._commit` 的顺序是**事件 → 产品 → registry**；中途崩了会留下“账本有事件、
registry 缺条目”或“registry 有孤儿条目”。真值永远是账本事件 + `drawings/<id>.rev<n>.json`。

要求：

1. `src/codist/drawing_registry.py` 新增纯函数 `rebuild_entries(root, events) -> (entries, findings)`：
   - 只认**已校验**的 `drawing.validated` 事件（按 seq）；同 `(id, rev)` 重复只取第一条且哈希必须一致；
   - 每条必须能在 `drawings/<id>.rev<rev>.json` 找到产物，且
     `sha256(raw) == payload.json_hash`、产物 `drawing_hash`/`prd.hash` 与 payload 一致；
   - 产物缺失/被改 → finding（`E_REGISTRY_ARTIFACT`），不写。
2. `python -m codist.drawing registry rebuild [--root] [--check] [--json]`：
   - `--check`：只对比，不写；有漂移退出 3 并逐条打印；
   - 默认：写回 `drawings/REGISTRY.json`（复用 `registry_bytes` + 原子替换）；
   - 现有条目有、事件没有 → `E_REGISTRY_ORPHAN`（fail-closed，不静默删）；
   - 事件有、条目值不同 → `E_REGISTRY_DRIFT`（不静默覆盖）；
   - 幂等：连跑两次字节相同；真实仓库 `--check` 必须 0，默认跑完 `git diff -- drawings/REGISTRY.json` 为空。
3. 测试 `tests/test_drawing_registry_rebuild.py`（临时根，用真实 `drawings/` 的 1–2 张图 + 拷贝账本做小世界）：
   删条目→重建恢复；改条目 hash→DRIFT；多一条孤儿→ORPHAN；删产物→ARTIFACT；两次重建字节相同；
   真实仓库 `--check` exit 0（只读）。
4. 不改 `_commit` 的写序；不改 `merged_registry` 的既有语义。

## 3 剩余事件 payload 形状（36 类全覆盖）

现状：`ledger_core.validate_payload` 只深校验 6 类；其余 30 类只要求“是对象”。

要求：

1. 新增 `src/codist/ledger_shapes.py`：`SHAPES: dict[str, Shape]`，对 `EVENT_TYPES` **36 类**逐类
   声明 `required` / `optional` 键与每键类型（`str` / `int` / `bool` / `list` / `dict`），
   不从真实事件里“猜默认值”放过未知键：**未知键一律拒**，但必须先把 175 条真实事件全部
   跑通（历史 payload 的键就是契约的一部分）。
2. `validate_payload` 改为：先查 `SHAPES`（未登记 → `E_PAYLOAD_SCHEMA` 或等价），再跑原有 6 类的
   深校验；新增/删除事件类型必须同步表（`ledger_core.EVENT_TYPES` 与 `SHAPES` 的 totality 由测试锁住）。
3. 测试 `tests/test_event_payload_shapes.py`：
   - 36 类每类正例（用真实事件或构造最小合法 payload）+ 缺键/多键/类型错各至少 1 条反例；
   - 全量 175 条真实事件逐条 `validate_payload` 通过（`ledger verify --full` 也必须 0）；
   - totality：`set(EVENT_TYPES) == set(SHAPES)`；
   - 变异：从表里删一类或放宽成“只查对象”，对应反例必须失败。
4. 既有测试里若有用最小 `{"x":1}` 之类 payload 调 `append` 的，按真实契约补键（这是收紧，不是放宽）；
   若某类真实生产者写出表里没有的键，以**生产者代码**为准列进 `optional`，并在 report 写清。
5. 若某条历史事件确实形状非法：停，写 blocked（不得改账本）。

## 4 跨进程锁测试（真进程，不是 mock）

现状：`tests/test_ledger_busy.py` 只有单进程/mock；`ledger_store._lock` 是
`msvcrt`/`fcntl` 的非阻塞排他锁，拿不到即 `E_LEDGER_BUSY`。

要求：

1. `tests/test_ledger_lock_process.py`：
   - 子进程（`sys.executable -c`）持有 `Ledger(root).locked()`，打印 `locked` 后 sleep 2s；
   - 父进程等到 `locked` 后 `Ledger(root).append(...)` 必须抛 `LedgerBusy`（码 `E_LEDGER_BUSY`），
     且账本文件未被写坏（`verify` 仍 0）；
   - 子进程退出后再 append 成功、`verify --full` 0；
   - 子进程被 `terminate()` 杀死后，OS 释放锁，父进程 append 成功（不残留死锁）；
   - 用临时账本根（`tests/support` 的复制方法或 `TemporaryDirectory`），**不碰真实账本**。
2. 测试要有超时上限（子进程 10s、父等待 10s），不许挂死 CI；Windows 下路径/编码按 UTF-8。

## 5 验证与收据

- `prd check --fail-on`：无 flag 0、有 flag 3（真实 PRD）；
- `drawing registry rebuild --check`：真实仓库 0；`rebuild` 后 `git diff` 为空；
- `ledger verify --full`：0，175 条；
- 13 图 `--stage list` 全 0；`DRW-0014 --stage full` 0；
- 全量测试全绿（基线 2104 + 新增）；
- 账本 175、`git status` 只剩允许文件、已注册产物无 diff。

## 6 codex 评审

`dispatch/M4/A7/codex-task.md` 自包含，重点判：

- `--fail-on` 是否真只在指定码上收紧，有没有顺手改 `--strict`/默认语义；
- registry rebuild 是否可能“静默覆盖/静默删孤儿”，崩溃窗口是否真的可修；
- payload 表是否 36 类全覆盖、历史 175 条是否逐条过、有没有把“未知键”放宽；
- 跨进程锁测试是否真起两个进程、是否可能假绿（只测 mock/只测超时）；
- 有没有借机改账本/已注册产物。

命令：

```text
Get-Content dispatch/M4/A7/codex-task.md -Raw -Encoding UTF8 |
  codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M4/A7/codex.md -
```

每轮存档 `codex-round<N>.md`；**codex 输出没出来前不得写 DONE.md**；到 `P0=0 / P1=0`。

## 7 交付物

| # | 交付物 | 验收 |
|---|---|---|
| 1 | `prd check --fail-on` + `tests/test_prd_fail_on.py` | 默认不变、指定码退 3 |
| 2 | `drawing registry rebuild` + `tests/test_drawing_registry_rebuild.py` | 真实仓库 `--check` 0、幂等 |
| 3 | `ledger_shapes.py` + `tests/test_event_payload_shapes.py` | 36 类、175 条真实事件全过 |
| 4 | `tests/test_ledger_lock_process.py` | 两进程、杀死后不死锁 |
| 5 | `dispatch/M4/A7/logs/*.txt` | 上述命令的实跑输出 |
| 6 | `dispatch/M4/A7/report.md` / `DONE.md` / codex 轮次 | 督导可逐条复跑 |
| 7 | `docs/TODO.md` **不动**（督导收口时改四项状态） | — |

## 8 明确不做

- 不改图纸/PRD/ARCH/计划；不重收口；不写 `milestone.closed`；不做 M5 评审机器。
- 不实现 `prd confirm` 辅助命令、`register --json` 人类版、DRAWING 样例、L1.5（归 M6）。
- 不为通过而放宽任何判据；不把“未知键”静默忽略。
