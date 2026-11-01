# M1 收口复查（三通道，2026-11-01）

> 对象：M1 是否可以收口。三通道**只读**独立复查，各自按 `dispatch/M1-CLOSE/closure-review-brief.md` 的 §4 回答。
> 结论：**三路一致——现在还不可以收口**（codex / claude / DSH 全部「不可以」）。
> 本文只记录复查结论与证据，不是收口声明；`docs/closure/M1.json` 仍是 `incomplete`。

## 1. 通道与配置

| 通道 | 供应商/模型 | 结论 | 日志（仓库外） |
|---|---|---|---|
| codex | `稳定` / `gpt-6-astra` / high / read-only | 不可以收口 | `F:\codist-review\m1-codex.log` |
| claude | Claude Code 2.1.177，只读工具 | 不可以收口 | `F:\codist-review\m1-claude.log` |
| DSH | 本会话子代理（deepseek-flash，高思考） | 不可以收口 | 子代理回执，见本文 §3 |

三路都独立复跑了九道门禁与全量测试（845 OK / 0 skip，工作树）；分歧只在“阻断项算哪几条”。

## 2. 合并后的阻断项（p1）

| # | 阻断项 | 事实与证据 | 谁能解 |
|---|---|---|---|
| P1-1 | **旧机泄漏凭据没有失效/退役证据** | `dispatch/M1-CLOSE/secret-rotation.md:49-51` 明写这是 M1 收口硬阻塞；`:138` 要求的“旧机已退役”书面确认全仓不存在（`git grep 已退役` 0 命中）；`docs/closure/M1.json` 仍挂 `credential-rotation` | **operator** |
| P1-2 | **干净 clone 里全量测试不通过** | `tests/test_declaration_at2.py:30` 把被 `.gitignore` 的 `ledger/HEAD.json` 放进 `REAL_FILES` 并 `read_bytes()`；`git clone` 副本里 `discover` = 1 error / exit 1。这是 DRW-0002 T01 的 C-04 证据，换机或收口器在干净 checkout 复跑 L1 会红 | supervisor / 小修 |
| P1-3 | **`docs/closure/M1.json` 没有属主** | `owner_of('DRW-0002','docs/closure/M1.json')` → `E_OWNER_UNKNOWN`；`OWNERS.json` 33 条里没有 `docs/closure`，两图也没声明。写它就撞 REQ-61 / AC-78 的口径 | 图纸 rev16 或 DRW-0003 声明 `docs/closure/**` |
| P1-4 | **manual AC 证据 5 天后机器判失效，且没有门禁消费** | `dispatch/M1/manual.jsonl` 12 条 `due: 2026-11-06`；`checklist.py:363` 过期即拒；`check_manual/manual_status/pending_manual` 在 `src/` 无调用方，测试把时钟钉在 2026-10-24。到 2026-11-07，`check_manual` 对 12 条全报 `E_FIELD_OUT_OF_RANGE`，而全量测试仍绿 | supervisor（续期/接线） |
| P1-5 | **`milestone.closed` 事件不存在，收口判据不可执行** | `EVENT_TYPES` 31 类无该型；`prd_revision.py:35` 却按它读已收口集合（恒空），`BOOTSTRAP={"DRW-0003"}`；DEC-10 指定 DRW-0003 做引导期收口器。AC-72 的 `tests.test_milestone_close` 不存在 | DRW-0003（M2） |

## 3. 三路共同确认的事实（不是阻断，但必须写进记录）

- **全量 845 tests OK / 0 skip（工作树）**；九道门禁全 0；两图 `drawing check` + `--require-checks` pass；`prd check` 16 条 warning 全是 `E_AC_UNREACHABLE`，且**无一落在 M1 的 41 条 AC 内**（全部指向 M2–M6 的模块/测试）。
- **M1 覆盖**：32 条 M1 REQ ⊆ 两图 `traces.req_refs` 并集；41 条 M1 AC 全部被任务 `ac_refs` 认领；12 条 manual AC 都有记录。
- **11 条 M1 AC / 8 条 M1 REQ 只由 DRW-0001（旧合同）认领**：AC-01/05/06/07/29/63/64/66/67/70/71、REQ-03/04/47/48/50/51/54/55；三路都复跑了这些 AC 的 verify（在副本上），全 0。
- **账本没有一条 `task.*` 事件**：63 条只有 `drawing.validated` 39、`milestones.confirmed` 12、`prd.registered` 12。「T01–T10 收口」是文档事实，不是账本事实；任务状态机属 M3/REQ-40。
- **`docs/closure/**` 没有 schema、没有校验器**：`src/` 不读它，收口记录是纯文档，必须自报“不是机器事实”。
- **图纸未冻结**：冻结只发生在正式 `milestone.closed` 之后（AC-72 L2），现在没有冻结事实。
- **`plan.milestones.json` 仍钉 PRD rev11**（`975fdf07…`），而 PRD 是 rev12（`1eb25598…`）；两者 `digest` 相同（`27eb0b55…`），映射一致，所以实际影响为零，但记录里必须写。另：账本 12 条 `milestones.confirmed` 的 `object.rev` **全是 1**，图纸里“里程碑 rev2”的说法在账本里没有可指认的事实。
- **10 条 manual 判定全部是代签**（`operator（代签：supervisor，…）`），没有一条 operator 本人签；AC-07 的证据是仓库外脚本，仓库内复现不了。
- **到期日扎堆 2026-11-06**：`PORTABILITY-EXEMPTIONS.json` 的 9 条豁免、manual.jsonl 12 行、DEC-05 都在同一天。
- 旧机 `5ac6…` 只是指纹 `sha256(secret)[:16]`，出现在 5 个被跟踪文件里；**密钥本体从未入库**（`.tmp-secret.txt` 未跟踪、无历史）。

## 4. 三路对“最小诚实形态”的一致意见

- **不能写 `closed`**：唯一权威是 validator 写 `milestone.closed`，这个事件类型还不存在；文档级 `closed` 只是声明。
- 最小形态 = **文档级“收口就绪、未落账”**：钉 HEAD、账本末 seq 与哈希、PRD rev12 hash、M1 判据命令与退出码（将来 `evidence_digest` 的输入）、`ac_deferred[]`、代签说明、上面全部债务；并明示“图纸未冻结”“正式收口待 DRW-0003”。
- 前提是先解 P1-1、P1-2；P1-3/P1-4/P1-5 要么解，要么作为带 owner/到期的例外写进记录。

## 5. 本轮不改什么

- 不改 `docs/closure/M1.json` 的状态（仍 `incomplete`）。
- 不写任何账本事件。
- 不动 `drawings/**`、`prd/**`、`reqdiscuss/**`。
- P1-2（干净 clone）与本记录相关但属代码/测试修复，交下一轮单独派工，不在复查轮夹带。
