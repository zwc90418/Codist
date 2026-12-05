# 交接确认（第一棒）：只搞清楚现状，不做任何施工/派工/提交

你是 `F:\codist` 的**新一棒督导**（supervisor，不是施工 worker）。这一轮**只做一件事**：
把现状独立复核一遍，确认你接手的事实与交接文件一致；**不派工、不注册、不改仓库文件、不写 Git**。

## 先读（按顺序）

1. `dispatch/HANDOFF-2026-11-13.md` —— 上一棒写的交接（角色规矩、仓库现状、本次做了什么、
   实验方法、待决问题、坑、索引）。
2. `AGENTS.md` —— 仓库规则（四条硬规矩、DSH 派工、Git 纪律、汇报口径）。
3. `docs/M6-READY.md` —— M6 就绪清单（事实表 + 8 条已知债）。

## 然后独立复核这些事实（自己跑，不要照抄交接）

工作目录 `F:\codist`，命令都带环境变量：

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m codist.plan --check
py -m codist.review_debt check
py -m codist.claims check
py -m codist.drawing check drawings/DRW-0016.md --stage list
py -m codist.drawing check drawings/DRW-0019.md --stage list
py -m codist.drawing registry rebuild --check
py -m codist.impact status
py -m codist.closure check --milestone M6        :: 会真的执行步骤命令，约 2 分钟；只记条数与分桶
py -m unittest discover -s tests -t .            :: 约 6 分钟；只记 Ran/OK/FAILED
```

再核这几处**读**的事实（不要写）：`ledger/HEAD.json`（`last_seq`/`last_hash`）、
`ledger/current.jsonl` 末 6 条事件的 seq/type/object、`prd/REGISTRY.json`、`arch/ARCH-0001.md`
的 pin 段、`docs/plan.milestones.json` 的 revision 与 M6 scope、
`drawings/REGISTRY.json` 里 DRW-0016/DRW-0019 的 revision 与 hash、
`arch/grants/GRANT-M5C-M6-2026-11-12.json` 的 scope/到期、
`dispatch/RUN8/compare.md` 的四张图对照数字（并可选跑 `py dispatch/RUN8/compare.py` 复算）。

## 交付（只写这一个文件，别的都不许动）

`dispatch/HANDOFF-2026-11-13.receipt.md`，中文、结论先行、≤2 屏，四节：

1. **我理解的现状**：一句话结论 + 5 行以内的事实（M6 是不是可开工、差什么）。
2. **复核表**：每行 = 交接里的断言 / 我的实测 / 一致？（不一致标出来，写清证据 file:line 或命令输出）。
3. **不一致与不确定**：把不一致的、以及你**无法验证**的（例如历史轮次的动机、操作员授权原话）分开列。
4. **我接手后第一件事会做什么**（只写，不做）：你认为该先解决哪一件，为什么。

## 硬规矩

- **不派工**：不许 `dispatch_session.py new`；**不提交**：不许 `git add/commit`。
- **不改仓库**：除了 `dispatch/HANDOFF-2026-11-13.receipt.md`，不改任何文件；
  不跑会写盘的门禁（`plan --write`、`drawing check --stage full`、`closure confirm`、`* register` 一律不许）。
- 不重启/不停 DSH 服务；不读 `.credentials.yaml` 的内容，只当环境变量已配好。
- 用 `py`，不假定裸 `python`；读 JSON/日志用 `utf-8-sig`。
- 如果你发现交接与事实冲突，**以实测为准**，并把冲突写进回执第 2/3 节；不要默默修正文档。

完工后不用等谁；操作员按你的回执验收。
