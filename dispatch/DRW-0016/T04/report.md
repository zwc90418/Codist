STATUS: done

# DRW-0016 / T04 报告：AC 可解析门 fail-closed + 入口生产者

## 结论

T04 的四条证据全部 exit 0。实现未改动；本轮只补了两个探针包：

- `tests/drawing/check_file/no_src/probe.py`（3 tests）：在**没有 `src/`** 的临时根上，
  「声明不足以判定」时真实 CLI 退 2 且首条码 `E_STEP_CMD_UNRESOLVED`，同一轮还报
  `E_AC_UNREACHABLE /acceptance/0/verify/cmd`；只补 `modules[].path_prefix` 声明后 CLI 退 0。
- `tests/drawing_selfproof/check_selfproof/ghost/probe.py`（4 tests）：`check_selfproof`
  对「有覆盖没声明」（DRW-0001）与「声明了没覆盖」（DRW-0002）都报
  `E_ARTIFACT_UNPRODUCED`，首条 finding 均点名 `/architecture/entrypoints/0/invoke`；
  `is_new=True` 的新文件仍被 `ownership#judge_file` 按属主判；补上覆盖后不再报。

## 证据表

| 证据 | 命令 | 退出码 | 输出 |
|---|---|---|---|
| C-01 AC-136 | `py -m unittest tests.test_audit_fixes.AcResolvability -v` | 0（2 tests） | `run/01-ac-resolvability.out` |
| C-02 AC-137 | `py -m unittest tests.test_audit_fixes.EntryProducer -v` | 0（4 tests） | `run/02-entry-producer.out` |
| C-03 AC-136 | `py -m unittest tests.drawing.check_file.no_src.probe -v` | 0（3 tests） | `run/03-no-src-probe.out` |
| C-04 AC-137 | `py -m unittest tests.drawing_selfproof.check_selfproof.ghost.probe -v` | 0（4 tests） | `run/04b-ghost-probe.out`（最终；`04` 为 r1 前同一命令） |
| 全量套件 | `py -m unittest discover -s tests -t .` | 0 | `../T04-T06/run/90-unittest-all.out`（`Ran 2777 tests` / `OK`） |
| 合批门 91–97 | plan / claims / registry / drawing16 / prd / review-debt / doctor | 全部 0 | `../T04-T06/run/91..97-*.out` |

每条调用的 `exit=` 与输出 sha256 在 `run/gates.log`；两份夹具的拒绝码与点名位置见
`receipt.md` §2。

## 自评审

| 轮次 | 文件 | P0 | P1 | P2 | P3 |
|---|---|---|---|---|---|
| r1 | `../T04-T06/codex-r1.md` | 0 | 0 | 0 | 1（ghost CLI 层没有断言首条码；stale-pin 文档表述不精确） |
| r2 | `../T04-T06/codex-r2.md` | 0 | 0 | 0 | 0（P3 已修：ghost 两个负例新增 `findings[0]` 首码断言） |

评审只读、未跑测试套件；r2 明确确认 `04b` / `02b` 输出与 `gates.log` 的 sha256 一致。

## 已知边界

1. **任务书的码名与实现不同**：任务书把 AC 可解析门写成 `E_STEP_CMD_UNRESOLVED`。
   实测步骤命令判定确实用这个码（本探针的首条码就是它）；AC 命令本身的拒绝码是
   `E_AC_UNREACHABLE`。探针同时断言两者，没有把其中一个冒充成另一个。
2. 探针文件名是 `probe.py`，不在 `unittest discover` 的默认 pattern（`test*.py`）里；
   所以全量套件仍是 **2777**，探针由任务书给的显式命令执行（与既有
   `tests/prd/check_file/negative/probe.py` 同一约定）。
3. 负例的“声明不足”形态是在 tempfile 里把入口 invoke 换成本图已声明模块、步骤命令仍指向
   未声明模块；正例在同一夹具根上只补声明。两者都在**没有 `src/`** 的前提下跑，没有改
   `tests/fixtures/audit/no-src/` 本身。
4. ghost 的 CLI 输出还有夹具自身缺账本/注册表带来的噪声码，因此 CLI 层只断言退出码与目标码
   条数/位置；首条码断言在真实函数入口 `check_selfproof` 上（首条即目标码）。

## 没碰的目录 / 没 Git

没碰 `src/`、`prd/`、`arch/`、`drawings/`、真实 `ledger/`、`reviews/`、`skills/` 与既有测试；
没 Git（没有 add / commit / reset / checkout / clean）。
