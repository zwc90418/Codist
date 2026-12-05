STATUS: done

# DRW-0016 / T02 报告（rev4）：评审记录可核 + 签名身份绑定

## 结论

- **AC-132 / AC-133 的两个缺口已补**：`ReviewRecord` 现在有 c1…**c6**（新增
  `test_c5_incomplete_axes_rejected` / `test_c6_pass_with_notes_registrable`），
  `tests/prd/check_file/negative/probe.py` 新建可跑。
- **5 条步骤证据全绿**：C-01 `run/01`（6 tests OK）、C-02 `run/02`（5 tests OK）、
  C-03 `run/03`（3 tests OK）、C-04 在仓库副本里 `run/11b`（exit 0）、
  C-05 `run/04`（exit 0）。
- **门与全量套件全绿**：`run/05` `Ran 2745 tests … OK`（施工前 2743，+2 = c5/c6）；
  `drawing check`、`plan --check`、`claims check`、`registry rebuild --check` 均 exit 0。
- **自评审清零**：r1 P0 0 / P1 0 / **P2 2** → 修完复审 r2 **0 / 0 / 0（APPROVED）**。
- **没有在真实仓库跑 C-04**：命令只在 `%TEMP%\t02-copy` 副本里跑；真实账本 240 条、
  `prd.resigned` 10 条、重签夹具 sha256 `5d8171d7…ae57fe` 均未变。
- **没有改实现**：`src/` 零改动；`tests/test_audit_fixes.py` 只新增 154 行（0 删除），
  c1…c4 与 `SignIdentity` c1…c5 原样。

## 1 交付物

| 交付 | 路径 | 事实 |
|---|---|---|
| D-04 c5 | `tests/test_audit_fixes.py:254` | `@1` 报告（无三轴）不得放行：真实 `codist.arch register` 门退 2、`E_REVIEW_RECORD_INCOMPLETE`、无 `arch.registered`；补三轴声明仍被拒 |
| D-04 c6 | `tests/test_audit_fixes.py:294` | 合法 `@2` + `pass-with-notes` 可注册（退 0、一条 `arch.registered`）；open P1 → `E_REVIEW_NOT_PASSING`；P2 → `debt_row` + `P2-DEBT.json` 过 `validate_p2` 且 `open_p2` 可读回（:374-386） |
| D-05 探针 | `tests/prd/check_file/negative/probe.py:86 / :108 / :132` | 无授权 operator → 首条 `E_FIELD_OUT_OF_RANGE` + CLI 退 2 + 临时根字节不变；带授权来源 → 通过；同夹具补授权即通过 |
| 证据运行器 | `dispatch/DRW-0016/T02/run_gates.py` | 只追加 `gates.log`；每行带 exit / out / sha256 / cmd |
| 收据 | `dispatch/DRW-0016/T02/receipt.md` | 逐条命令、退出码、sha256、边界与未证明事项 |

## 2 证据表（`run/gates.log` 末行为准）

| # | 命令 | exit | out sha256（前 8…后 8） |
|---|---|---|---|
| 01 | `py -m unittest tests.test_audit_fixes.ReviewRecord -v` | 0 | `1baf2de2…5858b510` |
| 02 | `py -m unittest tests.test_audit_fixes.SignIdentity -v` | 0 | `b9a17af1…77e2c9a2` |
| 03 | `py -m unittest tests.prd.check_file.negative.probe -v` | 0 | `420c1faa…bd092fd3` |
| 04 | `py -m codist.prd check prd/PRD-0001.md --stage list` | 0 | `63fb1528…1c0b6f5` |
| 05 | `py -m unittest discover -s tests -t .` | 0（`Ran 2745 … OK`） | `180f290f…16a5c243` |
| 06 | `py -m codist.drawing check drawings/DRW-0016.md --stage list` | 0（`pass`） | `e0ba8b72…8475403` |
| 07 | `py -m codist.prd check prd/PRD-0001.md` | 0 | `63fb1528…1c0b6f5` |
| 08 | `py -m codist.plan --check` | 0 | `07c32765…7d03b7` |
| 09 | `py -m codist.claims check` | 0 | `e3b0c442…7852b855` |
| 10 | `py -m codist.drawing registry rebuild --check` | 0（109 条） | `9c429deb…fec495ff` |
| 11b | C-04（**副本** `%TEMP%\t02-copy`） | 0 | `f73a9492…982ec2b0` |

**C-04 口径**：因该命令写入真实账本与夹具，证据取自仓库副本；收口时由督导用隔离执行补齐。
`gates.log` 里 `11` 是副本上第二次运行的幂等重放（输出文件后来被 11b 覆盖），
`run/11-resign-copy.idempotent.out`（`11idem`，sha256 `2bca9128…e71876`，与 `11` 行相同）
保留了那次输出的逐字节重放；C-04 的收据以 **11b** 为准。

## 3 评审计数

| 轮 | P0 | P1 | P2 | 结论 |
|---|---|---|---|---|
| r1（`codex-r1.md`） | 0 | 0 | 2 | 要求补本轮收据/写清 c5 边界；11b 覆盖 11 的输出不可复核 |
| r2（`codex-r2.md`） | 0 | 0 | 0 | **APPROVED**：两条 P2 已修，12 个 `.out` 的 sha256 与末条日志逐一对上 |

r1 的 P2 处置：①重写 `receipt.md`（旧的是 11-08 上一轮内容），§2 逐字写清 c5 只证明
「@1 不得放行」、三轴字段级校验属 T08；②新增 `11idem` 重放 + `ANNOTATION`；③c6 补
`validate_p2` + `open_p2` 读回。r2 只留一条非阻断文档瑕疵（§7 的 `git diff --stat`
快照会随收据自身改动漂移），已加一句「以当场输出为准」的说明，未改测试/证据/结论。

## 4 已知边界（必须与结论同读）

1. **三轴字段级校验未实现、也未声称**：`codist/review@2` 的 `type/mode/stage` 缺失即拒、
   `mode/stage` 与机器算出值比对属 T08（`review_schema` / `review_checks`）。c5 当前
   被拒的判据是四项事实（`scope`/reviewer 身份）不可核。本轮 `src/` 不动，故只证明
   「`@1` 报告不得放行」这一半。
2. **C-04 的真实入口**：证据来自副本；真实仓库由督导在收口时隔离执行补齐。
3. **P2 债的自动写入**：c6 证明「P2 finding 能落成合法收条并被 `open_p2` 读回」；
   注册路径自动写 `reviews/P2-DEBT.json` 的消费者是 T12（W-33），本轮未接线。
4. `run/04`、`run/07` 的 stdout 含既有 `E_AC_UNREACHABLE` warn（AC-164 等），exit 仍 0；
   与施工前逐字相同，不是本轮引入。

## 5 没碰的目录 / 没 Git

- `git status --porcelain -- src prd arch drawings ledger reviews tests/fixtures` = 空；
  `src/` 零改动；`ledger/` 仍 240 条；重签夹具未被改写。
- 本轮没有 `git add/commit/reset/checkout/clean`；没有手改 `ledger/`；没有用 `git checkout`
  恢复任何夹具。
- 只写：`tests/test_audit_fixes.py`、`tests/prd/`（新）、`dispatch/DRW-0016/T02/`。
