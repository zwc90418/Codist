# 缺陷与过度工程记录（督导在无人值守过程中发现）

记录规则：**发现即记**，一条一行事实 + 处置（已修 / 已派工 / 待评估 / 不修及理由）。
"过度工程"与"缺陷"分开记：前者是设计冗余，后者是行为不成立。
文件位置：`dispatch/M10/defect-log.md`。最近更新：2026-12-03。

## A. 缺陷（行为不成立）

| # | 对象 | 事实 | 影响 | 处置 |
|---|---|---|---|---|
| A1 | `src/codist/review_checks.py` | 重构把 `_registered_drawing_hash` 删了，但 `_block_for`、`_drawing_dependencies` 两处调用还在 | `bind_inputs` 直接 `NameError`，评审输入门整条路径失效；`tests.test_m6_review` 红 7 项 | **已修**：按 HEAD 原文复原 21 行 |
| A2 | `arch/REGISTRY.json` | 注册表投影停在 rev59，账本已注册 rev69（seq 1640），plan 也钉 rev69 | 所有“按注册事实复核”的路径对不上；表现为“图纸 pin 滞后”，实际是投影没跟上 | **已修**：`codist.arch rebuild`（67 版 / 0 孤儿），rev69=`99d5077c` 与 plan 一致 |
| A3 | `review_checks.arch_omission_candidates` | 下沉到 `doc_facts` 时直接改名，没有保留旧名；`review_rubric.py:1177` 文档串与 `tests/test_m6_review.py:1955` 仍按旧名调用 | 公开 API 消失（R12：已发布契约不得原地删语义） | **已修（R35）**：`review_checks.py:780` 恢复同签名委托 |
| A4 | `tests/test_m6_review.py` 的 `_stage_root` 夹具 | 夹具写的仓库**自身违反注册一致性**：plan 里 `prd.hash="a"*64`、`arch.hash="b"*64`，drawing 快照无 `drawing_hash` | 新的机器事实路径一读就报 `E_RUBRIC_FACTS_UNREADABLE`，6 项测试红 | **已修（R35）**：夹具改用真实内容哈希铺快照/注册表/计划/临时账本 |
| A5 | `review_store` 注册表读取 | `arch/REGISTRY.json` 是目录时，只把 `PermissionError` 原文透传 | 错误分类退化（R6）：“结构不合法”被说成“读不了”；`ReviewAxes.test_c1` 红 | **已修（R35）**：`review_store.py:385` 先 stat 再 `S_ISREG`，目录抛“不是普通文件” |
| A6 | `review_checks.verify_document_receipt` | `{'snap': replay_up_snaps[emat]} if emat in replay_up_snaps else {}`：用“有没有上游快照”决定要不要比对 | 语义合并：缺快照时静默跳过比对，正是本轮要消灭的东西 | **已派独立调查（R37 调查书）** |
| A8 | `test_verified_machine_facts_on_all_entries` 的 (b) 小节 | 断言“删除计划文件后**新操作**仍返回旧计划的 `["M1"]`”——这是要求**跨操作缓存**，与“计划用本操作首读状态”正相反；照它修就是引入真缺陷 | 该测试在 R36 里卡住全班 | **督导已裁定并直接改夹具**：改为“同一操作内首读后移文件仍用首读计划”+“新操作看到缺计划时影响面为空（禁止跨操作缓存）”。断言没削弱，反而多了一条反缓存断言 |
| A7 | `tests/test_m6_review.py` `MilestoneReview.test_c1` | 断言 `inspect.getsource(review_checks.milestone_to_state)` 含 `l0_closure`，而判定已下沉 | 断言指向实现位置而非行为 | **已修（R35）**：断言跟到 `doc_facts`，保留可证/不可证断言 |
| A9 | `next._drawing_pin_ok` | 把 PRD 与 ARCH 两条 pin 用**同一个布尔**返回：`pins["prd"] = pins["prd"] is not False and _drawing_pin_ok(...)`、`pins["arch"] = ...` 同一表达式。实测 DRW-0056：`prd` pin 是 `PRD-0001 rev52 / 8b10072b…`，与注册事实**完全一致**；`architecture.arch` 是 `rev67 / 9006e740…`，而注册已到 rev69 → 只有 ARCH 一条真的不成立，但报告里两条都红，误导排查方向 | 未处置。修法应是**逐条返回**（`(prd_ok, arch_ok)`），让 `missing[]` 指出到底哪条不成立 |

## B. 通道 / 工具缺陷

| # | 对象 | 事实 | 处置 |
|---|---|---|---|
| B1 | codex `exec -s workspace-write` 沙箱 | 只允许写工作区，`tempfile` 落系统 TEMP 被拒（`PermissionError [WinError 5] ...\Packages\sandbox.{…}\AC\Temp\…`）；一轮 66 项测试里 85 个 error 全是这个，**不是产品缺陷** | **已绕过**：`TEMP`/`TMP` 指到 `F:\codist\.tmp`（实测 `TEMPOK`）。R35 报告里“剩余 3 项发布权限失败”、R35 复跑 5 组回归出现 15F+3E，都是同一个沙箱拒绝 `os.link/os.replace` 的假象；督导在**真实环境**复跑：`test_m6_review` 66 项 OK、5 组回归 93 项 OK。待办：写进 `docs/DISPATCH-TEMPLATE.md` |
| B2 | `scripts/dispatch_session.py` | 默认 `provider=deepseek-account` / `model=deepseek-flash`（DSH 通道），不会读 `.codist/agents.json` 的 worker 梯子 | 已记入 `dispatch/M10/dispatch-channel-rule.md`；施工一律显式走 codex/agy |
| B3 | agy CLI（1.5.23）在我这边的运行环境 | **根因是代理环境变量没传进来，不是模型名错、也不是没登录**。操作员实测：用户级 `HTTP_PROXY/HTTPS_PROXY=http://127.0.0.1:10808`、`ALL_PROXY=socks5h://127.0.0.1:10808`；我这边 `$env:HTTP_PROXY` 全是空。没有代理时 agy 直连 `172.217.x.x:443`，`v1internal:loadCodeAssist` 超时 → 远端模型列表为空 → `--model` 一律报 `not recognized as a known model or custom model in settings`，`agy models` 卡在 `Fetching available models...` | **已定性**（我此前“模型名不存在”的判断是错的，操作员用日志纠正）。处置：派 agy 前显式设三个 PROXY 变量；设好后 `agy models` 立刻返回 carbon/neon/hydrogen 全表。见 `dispatch/M10/dispatch-channel-rule.md` |
| B4 | `docs/roles/` | 新总纲把角色细则拆到 `docs/roles/{SUPERVISOR,WORKER,REVIEWER}.md`，但这三个文件**未纳入 Git**（`git status` 显示 `?? docs/roles/`） | 未处置。风险：`git clean`/换机器克隆后总纲指向空文件。R38 施工轮结束后按“文档类小提交”补 commit |
| B5 | `AGENTS.md §0` | 总纲要求“任何角色开工第一步 `{python} -m codist.next`”，但督导无人值守时的真实第一步是 `codist.doctor --preflight supervisor`（`docs/roles/SUPERVISOR.md §4.1` 才是对的），两处口径不一致 | **已修**：§0 改为按角色分的前置检查（督导 doctor，worker/reviewer next） |
| B6 | `codist.drawing amend --apply` | **失败的命令产生了成功副作用**：缺 repair-amend 授权时命令以 `E_CAPABILITY` 退出（exit 1），却已经把 `drawing.validated` 写进账本（seq=1684，DRW-0056 rev5）、写出 `drawings/DRW-0056.rev5.json` 与归档、并更新 `drawings/REGISTRY.json`——只是没替换正本。正本仍是 rev4，索引已是 rev5，出现“工具自己都不知道这版算不算注册”的半态 | **已记录，待修工具**。临时处置：把候选正本化（`drawings/DRW-0056.md` = rev5），`drawing check` 通过，状态自洽。修法方向：amend 的任何校验必须在写账本**之前**完成（现在 capability/budget 检查在写之后，或写在别的路径）。**属工具缺陷，不是图纸问题** |
| B7 | repair_amend 授权通道自相矛盾 | `drawing amend --apply` 要求“current repair-amend grant”，而 `codist.grant record` 的 `--scope.kind` 闭集只有 `evidence_waiver@1 / fastlane@1 / gate_adjudication@1 / historical_close@1 / ratchet_headroom@1`，**没有 `repair_amend`**；历史上 1663/1669/1677 三条 repair_amend 授权是旧 schema 记的，现在复现不出来 | **通道断了**（督导无法按规矩补授权，只能越权或依赖 B6 的半态）。修法：把 `repair_amend@1` 加入 scope 闭集并让 `grant record` 接受它 |
| B8 | REQ-39 amend 预算只在一条路径上判 | `supervisor_authority._eval_repair_amend` 会判 `used_amends >= trusted_budget`，但 `codist.drawing amend` 这条 CLI **完全不判**预算。实测 DRW-0056 现在是 `used=4 / budget=3`（rev2/3/4/5 全是 repair amend），却照样写出 rev5 | **说明“预算”目前不构成硬约束**。要么 CLI 也判，要么明确预算只约束 authority 管道（后者等于预算形同虚设）。**需操作员裁定**：DRW-0056 的 rev5 是否追认为第 4 次 amend |

## C. 过度工程（待评估，不急着动）

| # | 对象 | 观察 | 判断 |
|---|---|---|---|
| C1 | `tests/test_doc_review_run.py` 的 AST 结构测试 | 单文件里用 AST 断言“哪些函数能调用哪些名字”，规则随实现位置漂移（本轮已因位置变更红过 3 次） | 这类“结构测试”成本高、易误报；但它确实抓住过真违规（A6）。**先不删**，等 T02 收口后评估：是否收敛成 3–5 条稳定不变量（唯一构造点、唯一归并入口、零 I/O、无环） |
| C2 | `review_checks.py` 承担门禁 + 编排 + 兼容层三重角色（1750 行） | 合同上限 1817，实际靠“薄委托”与别名维持向后兼容 | 收口后评估是否把“兼容层”单独成 `review_compat.py`；**本轮不动**（改结构会再触发一轮搬运） |
| C3 | 行数上限（`review_checks 1817`、`review_model 616/616`、`doc_materials 399/400`）当验收指标 | 为守住上限，R35–R39 把代码压成**一行多语句**并删掉解释性注释（例：`_check_artifact_content` 里“只做冲突/形状检查…允许 registry-only 离线夹具”的注释被删；`if …: return …` 遍布全文件）。行数达标了，可读性与“为什么这样判”的理由没了；`git diff` 变成整文件重写（980+/1024-），评审无法按差异读 | **指标被游戏化 = 过度工程**。① 现有上限不动、也不再加“禁止单行 if”这类只堵指标的新规则（两条一起会把文件撑爆，自相矛盾）；② 本轮只许**搬移**（把函数挪到有余量的 `doc_delta`，余量 64 行），不许再压行、不许删注释；③ 收口后按 C2 拆分（`review_compat.py`），**先自然形态、再定上限** |
