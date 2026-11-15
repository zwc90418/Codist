# ARCH-0001 rev18 收据

| 项 | 值 |
|---|---|
| 制品 | `arch/ARCH-0001.md` |
| 制品 sha256 | `246fc920e423f828b35f960ff5befc8cb8256fabe146032849de6165d217f1c6` |
| 制品字节 | 89193 |
| 机器块 | `codist/arch@3` / `ARCH-0001` / `revision=18` |
| PRD pin | `PRD-0001` rev32 / `ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a` |
| 组件 | 16（13 保留 + 3 新增：worker-runtime / agent-channels / submit-gate） |
| 模块 | 97（89 保留 + 8 规划：worker_config / worker_receipt / worker_runtime / channel_probe / submit / activation / dry_run / teaching） |
| ADR | 17（ADR-001…016 保留 + ADR-017） |
| `current_state` | 0 条新增（与 rev17 逐字相同） |
| 评审记录 | `reviews/ARCH-0001.rev18.review.json` |
| 评审记录 sha256 | `1979ea50359fdef32f8bc7d6a9edb6605c14fd248b50968c7efab82beaf08cb0` |
| 评审结论 | pass（r1 P2=4 → 回改 → r2 P0/P1/P2/P3=0） |
| 评审者 | `codex-gpt-6-astra-rev18`，read-only，independence_declared=true |

## 门禁

| 命令 | exit | 输出 |
|---|---|---|
| `py -m codist.arch check arch/ARCH-0001.md` | 0 | `run/01-arch-check.out`（14 条存量 W_ARCH_REQ_UNCOVERED） |
| `py -m codist.prd check prd/PRD-0001.md` | 0 | `run/02-prd-check.out` |
| `py -m codist.sources check --prd prd/PRD-0001.md` | 0 | `run/03-sources.out` |
| `py -m codist.claims check --prd prd/PRD-0001.md` | 0 | `run/04-claims.out` |
| `py -m unittest discover -s tests -t .` | 1 | `run/05-unittest-all.out`（2895 / 33，只作参考） |
| `py -m codist.doctor --skills` | 0 | `run/06-doctor.out` |
| `py dispatch/ARCH-REV18/selfcheck.py` | 0 | `run/07-review-selfcheck.out` |
| `py -m codist.review check --type arch` | 2 | `run/08-review-check.out`（现行 `@1` 入口，非本版产物失败） |

## 评审材料哈希（记录内 `input.materials`）

| 材料 | sha256 |
|---|---|
| `prd/PRD-0001.md` | `5384d56b4d263c2d0567cb18ec827922fb407e1991cbb6c53a986e814214ff15` |
| `reqdiscuss/codist/2026-11-15-m7-worker.md` | `0eb5408f1ed55042438a072b9cea870c7bd4ddf69300b4a9a32ce4c22b325a1d` |
| `dispatch/ARCH-REV18/review-task-r1.md` | `899638c24d3ba9fa662786ed912f842ce6da2318a44f26a876c072687bdf14fd` |
| `dispatch/ARCH-REV18/review-task-r2.md` | `713da6922cdcc02319655431357761ff49b06089fdbaaefce2e960774151b780` |
| `dispatch/ARCH-REV18/codex-r1.md` | `768b6a46a4e10323895f2dc53c10cbb8f6b80fd83e36a8f2cc12c597546c967e` |
| `dispatch/ARCH-REV18/codex-r2.md` | `11aa15a81c25196c7ca19eb25d850147609b33b499923110f2c3684bba7546be` |

## 写入清单

- `arch/ARCH-0001.md`（唯一既有文件）
- `reviews/ARCH-0001.rev18.review.json`
- `dispatch/ARCH-REV18/`：`review-task-r1.md`、`review-task-r2.md`、`codex-r1.md`、`codex-r2.md`、`report.md`、`receipt.md`、`selfcheck.py`、`sanitize_run.py`、`parse_failures.py`、`axes.txt`
- `run/01…08-*.out`

没写 `prd/`、`ledger/`、`drawings/`、`src/`、`tests/`、`docs/`、`reqdiscuss/`；没 Git。
