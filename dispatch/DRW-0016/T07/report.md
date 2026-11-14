STATUS: done

# DRW-0016 / T07 报告：`codist.review` 唯一入口、type 闭集与能力表（AC-152 / REQ-127）

## 1. 结论

T07 完成。AC-152 的四个 case 全绿，C-01/C-02/C-03 三条图内证据均按合同取得：
C-01 红收据（exit 1，实现前采集）、C-02 `ReviewEntry`（exit 0）、C-03 EP-08 的
`review check --type drawing`（exit 0）。全量 `Ran 2749 tests` / **OK**。

`codist.review` 现在是唯一评审入口：七个子命令、type 闭集 `prd|arch|milestones|drawing`、
`custom` 运行时明确不支持；type/角色/写入目标/落账事件只在
`review_schema.CAPABILITIES` 一处判定，落账角色直接复用 REQ-03 的
`ledger_core.allowed_roles`。评审者只读：报告/反证只写 `<root>/reviews/`，写入链
**没有任何 `unlink` / `os.remove` / `rmtree` / `os.replace` 调用**；报告与 argue 证据
用独占创建 + 硬链接 no-clobber 发布，不覆盖既有文件。

交付与逐条证据见 [receipt.md](receipt.md)（能力表全表、`review_channel` 接口合同、
只读证据、退出码矩阵、基线追加明细）。

## 2. 证据表（最终一轮）

| # | 命令 | 退出 | sha256（落盘文件） |
|---|---|---|---|
| 01 | `py -m unittest tests.review.main.probe` | **1**（red） | `e216925bcbe0fd527114bc863dd988663487230c15200cb547ec6d572c37bb6a` |
| 02 | `py -m unittest tests.test_m6_review.ReviewEntry -v` | **0** | `8e938f67ec949046e0d406490afaaf0f4ced0ddb6f051db04c2dbcd8d2e9105a` |
| 03 | `py -m codist.review check --type drawing --root tests/fixtures/review/drawing` | **0** | `3a09c002257d03bdf71da6ec396ed54d3420888d0e51a0fa395e08eb6cc9e232` |
| 04 | `py -m codist.review check --type custom --root tests/fixtures/review/custom` | **2** | `7e2bbdefcd0912d86f0ee213890d3c964625bc3f8d53c96a4b49f9c02b2b55db` |
| 05 | `py -m codist.review status --root tests/fixtures/review/drawing` | **0** | `77315a27e1a96e8326fe279e1676dd29bc6f7c5a0ae0fe7756e0e0e4acf47c4a` |
| 06 | `py -m codist.doctor --skills` | **0** | `7ce186686c14033011b0eaf97ce8780786dfb4f87c4371a8a6a85b1150f7247d` |
| 07 | `py -m codist.drawing check drawings/DRW-0016.md --stage list` | **0** | `9f56e761d79bfdb34304a012586cb04d16b435ef6130091a97702e559260a2f2` |
| 08 | `py -m codist.drawing check drawings/DRW-0019.md --stage list` | **0** | `9f56e761d79bfdb34304a012586cb04d16b435ef6130091a97702e559260a2f2` |
| 09 | `py -m codist.prd check prd/PRD-0001.md` | **0** | `623acac4b034d81d037c21c1b21d4556d683e945124be348abb77c05ddfa6fa2` |
| 10 | `py -m codist.plan --check` | **0** | `684c17438316d28aa2febc78956ebfdaa24c11051793f7e0b94807805fbd683c` |
| 11 | `py -m codist.claims check` | **0** | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`（空） |
| 12 | `py -m codist.drawing registry rebuild --check` | **0** | `ef091cbba6fa89ccd7fdda7423190858df6c33cf4bca0cea62e7429fbda62ba2` |
| 13 | `py -m unittest discover -s tests -t .` | **0** | `2064a1b76445773e902aa867d71fd3040f8b4477bd913ad36af0ac8dbc91e736` |

- 全量：`Ran 2749 tests in 389.373s` / `OK`（0 failures / 0 errors / 0 skipped）。
- 01 是**实现前**的红收据；实现后同一探针为绿（它同时断言 custom 被拒、四 type 进入、
  写制品被拒）。`gates.log` 里 01/01b 两行都保留（01 的 cmd 标签缺 `-m` 是工具显示
  bug，01b 是修正后的最终行），两行 exit 均为 1。
- 09 的退出 0；输出里是 PRD 既有 warning（`E_AC_UNREACHABLE` 等），不是本轮引入。

## 3. AC-152 四 case 逐条

| case | 断言 | 结果 |
|---|---|---|
| c1 | `check --type custom` exit 2、首行 `E_FIELD_OUT_OF_RANGE`、含“不支持”；`run --type custom` 同样在读制品/导入通道前被拒；`check_type("")`/`"code"` 也拒 | 绿 |
| c2 | 合同字面值四 type 全部 `check` exit 0；匹配 type 的坏占位 exit 2 + `E_PLACEHOLDER_SHAPE`；`run/tick` 参数形状、`--artifact` 不依赖 root、相对 root 成功写报告 | 绿 |
| c3 | `--report` 指向制品/账本/子目录/容器外均拒；硬链接目标拒；首次绑定前 junction、发布时目录替换均拒；越权角色拒；能力表写目标断言；真实进程账本锁/发布失败恢复/篡改链/别名/空白 | 绿 |
| c4 | 五片 + 路由 31 条命令逐条 `doctor._command_problem` 为空、`check_skills` findings=[]；七个子命令在真实 parser 逐个可解析 | 绿 |

## 4. 评审计数（只读 codex，逐轮）

| 轮 | P0 | P1 | P2 | 结果 |
|---|---|---|---|---|
| r1 | 0 | 3 | 6 | 修 |
| r2 | 0 | 3 | 3 | 修 |
| r3 | 0 | 3 | 2 | 修 |
| r4 | 0 | 1 | 1 | 修 |
| r5 | 0 | 1 | 1 | 修 |
| r6 | 0 | 1 | 0 | 修 |
| r7 | 0 | 1 | 0 | 修 |
| r8 | 0 | 1 | 0 | 修 |
| r9 | 0 | 0 | 1 | 修 |
| r10 | 0 | 0 | 1 | 修 |
| r11 | 0 | 0 | 1 | 修 |
| **r12** | **0** | **0** | **0** | **通过** |

评审原文：`codex-r1.md` … `codex-r12.md`；各轮提示 `review-task-r1.md` … `review-task-r12.md`。
评审者只读、未跑测试套件。

## 5. 改动清单

| 路径 | 改动 |
|---|---|
| `src/codist/review.py` | 新建：七个（且只有七个）子命令、`review#main`、惰性通道、报告/argue 写入链、越权审计 |
| `src/codist/review_schema.py` | 新建：type 闭集、能力表、写入目标判定、codes 自查 |
| `src/codist/__main__.py` | `FORWARD` 追加 `review` |
| `tests/test_m6_review.py` | 新建：`ReviewEntry.test_c1…test_c4`（AC-152） |
| `tests/review/` | 新建：`__init__.py`、`main/__init__.py`、`main/probe.py`（red） |
| `tests/fixtures/review/` | 只新增 `prd/ arch/ milestones/ drawing/ custom/ readonly/`；`p2-debt/` 未动 |
| `docs/capability-baseline.json` | 只追加 24 条；`ratchet.total=390` |
| `tests/test_code_capability_trace.py` | 只改 `FROZEN_BASELINE_DIGEST` |
| `tests/test_capability_claim_binding.py` | 只改计数断言（366→390）与方法名 |
| `dispatch/DRW-0016/T07/` | receipt / report / propose / review-task-r1…r12 / codex-r1…r12 / run 证据 |

未触碰 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`skills/`；未对真实仓库根跑
`codist.closure check`；未 Git；`gates.log` 只由 `run/_gate.py` 追加。

## 6. 已知边界

- `review_channel` 本轮不存在：`run`/`tick` 真实调用会按合同 exit 2 并点名
  `review_channel.probe/reuse/backoff`；DRW-0019/T02 按 `receipt.md` §4 实现后消费。
- `run` 报告是 content-addressed `<stem>.<body-sha12>.report.md`；不覆盖既有报告，
  内容不同则拒绝（fail-closed）。T08/T09 定 `@2` 时可替换命名。
- `tick` 有到期项但无账本 → `E_LEDGER_MISSING` / 2；无到期项且无账本 → 0，不创建账本。
  T02 的 `retry-due` 夹具需带账本才能落 `review.requested`。
- `check`/`status` 只做 type/占位/记录形状与只读计数；报告三轴/coverage/stale 归
  T08/T09，开放 finding/债归 T12。
- `waive` 执行角色是 `supervisor`（REQ-03 账本能力表）；operator 授权来源写在
  `payload.authorization`。直接 `--actor operator` 会被能力表拒绝。
- `.pending` 是 argue 的恢复材料，成功后保留（隐藏文件，`status` 不计）；同字节重试
  幂等，不同字节拒绝而不覆盖。
- `skills/codist-review/SKILL.md` 未出现 `codist.review` 命令；按本轮“不改 skills”的
  硬规矩，已在 `propose.md` 提出 `propose(continue)` 的下一轮补法，不影响 c4。

## 7. 收尾

- 收据：`dispatch/DRW-0016/T07/receipt.md`
- 建议：`dispatch/DRW-0016/T07/propose.md`（`propose(continue)`，仅 skill 命令面补充）
- 证据：`dispatch/DRW-0016/T07/run/01…13-*.out` + `run/gates.log`
- 已按合同给督导发送完成通知。
