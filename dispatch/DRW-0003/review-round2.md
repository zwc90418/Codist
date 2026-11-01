# DRW-0003 第 2 轮评审记录（2026-11-01）

> 对象：`drawings/DRW-0003.md` 的第 1 稿（含 rev17 移交后的注册候选）。
> 通道一：codex `gpt-6-astra` / high（只读）。通道二：Claude Code `claude-opus-5-5` / xhigh —— **本轮没回结果**
> （后台任务跑了 40 分钟仍无输出，按通道失败记录，不当成“无意见”）。
> 结论：**不能签（修完能）**。8 条 P0 全部是“合同写了但执行不了”或“与已注册事实矛盾”，逐条处置如下。

## 一、8 条 P0 与处置

| # | codex 的 P0 | 处置 |
|---|---|---|
| C2-1 | `check` 的退出码语义与“未收口退 2 → confirm 直接成功”打架 | 定死：`check` 只说判据（全绿 0 / 有缺口 2 / 用法错 3），与事件写没写无关；`confirm` 先跑同一份判据，全绿才写，重复写幂等退 0；X-04 与新增的 C-05（`check --milestone M2` 期望 2）都按这个口径 |
| C2-2 | W-02 的负例拿“scope 里的 REQ 不属于该里程碑”当反例（会继续拒 M1 旧图） | 负例改成“摘掉一条 REQ 的覆盖”；覆盖方向只有“里程碑 REQ 被已注册图 scope 覆盖”这一向 |
| C2-3 | T04 指定了未登记的新码 `E_DRAWING_FROZEN`/`E_OWNER_FROZEN`，而 T03 又禁止新增码 | 不新增码：冻结统一用既有 `E_MILESTONE_NOT_READY`，message 写明“已收口（冻结）”；T03 的收据把这个决定与代价写清 |
| C2-4 | M1 的 C-05 仍指着会随 M1 收口反转的旧夹具；T12 的自足 root 救不了它 | DRW-0002 rev18 把 T12 缩成“夹具 `milestone` 改指 M6”（前置 M5，M1–M4 期间永远未收口），路径与命令不变，C-05 不用改；T12 已执行并有收据 |
| C2-5 | `handover` 实际读工作树 Markdown，同版改写也能改写权 | T11 补哈希钉版：机器块的 `drawing_hash` 必须等于注册表那一条，否则不算已注册；`handover` 因此只读已注册产物 |
| C2-6 | `docs/closure/M1.json` 已在基线里却声明成 `created` | 改成 `writes`（校验器产物，无任务属主） |
| C2-7 | `tests/test_closure_e2e.py` 按模块测试前缀归 `closure`（T02），T07 的 `created` 越界 | 改名 `tests/test_contract_closure_e2e.py`，不再匹配任何模块前缀，T07 的 `created` 合法 |
| C2-8 | 本图想同时收 REQ-73 的图级收口，但图级收口要任务终态（M3 才有），本图给不出 | 本图只收 `REQ-56` / `AC-72`（里程碑收口 + 该里程碑冻结）；REQ-73/74/75 与图级收口归 DRW-0004/0005，记进 G-9 |

## 二、处置后的机器结果

| 检查 | 结果 |
|---|---|
| `{python} -m codist.drawing check drawings/DRW-0003.md --stage list` | 通过（干跑 14 条缺口全部处置） |
| `{python} -m codist.drawing check drawings/DRW-0003.md --require-checks` | 通过并注册：`drawing.validated` seq 72，`drawing_hash = 60259048…` |
| 移交生效核对 | `ledger_core → DRW-0003/T01`、`drawing → T04`、`checklist → T05`、`ownership → T04`（规则①） |
| `{python} -m unittest discover -s tests -t .` | 861 tests OK |

## 三、仍然缺的一路

Claude 通道本轮没有返回（40 分钟无输出，日志为空）。按 REQ-72 的口径，两路评审是流程要求，但“一路失败”不等于
“另一路说了算”：本轮以 codex 的 8 条为准修完，并把 Claude 通道的失败记在这里；第 3 轮（签后复核）用 codex 再跑一次，
Claude 通道在下一次评审时补。**不把缺失的一路记成“无意见”。**
