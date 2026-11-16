P0=0 P1=1 P2=2 P3=0

- [P1] [dry-run.md:151](/F:/codist/dispatch/DRW-0021/dry-run.md:151) — “干跑开始时账本最新仍是 seq248”与证据不符：当前账本末条为 seq249 `operator.override`，时间为北京时间 `01:01:27.963`，早于本次干跑；当前账本 SHA 又与干跑前后记录完全相同。— 改记末条为 seq249；可另注明最后一次 `milestones.confirmed` 是 seq248，并保留“没有 DRW-0021 rev2 注册事件”的正确结论。

- [P2] [dry-run.md:189](/F:/codist/dispatch/DRW-0021/dry-run.md:189) — 结论写“0021 五条 red”“失败是 ModuleNotFoundError”，但步骤表与原始结果均为 **6 条 red，全部 AttributeError**。— 将本图结论改为六条 red 均退 1，因缺类而失败，尚未执行到预期断言；删除混入的另一图结论。

- [P2] [dry-run.md:200](/F:/codist/dispatch/DRW-0021/dry-run.md:200) — “rev1 的12条缺口……仍成立（未推翻）”与新增缺口13冲突：rev1 缺口2的“文件不存在”已被当前事实替代。— 保留 rev1 原文，在 rev2 明确缺口2的历史事实由缺口13更新，分别说明继续沿用的处置与已变化的事实。

七项复核结果：

1. 原样执行 `py -m codist.review check --type drawing --root .` 退1，提示找不到 Python；定位到已安装 Python 3.12 后，以同一模块命令加 `-B` 执行退0，`records=ok`。实际调用 `review_model.axes` 得到 `delta / 已出图未开工 / revision=2`，与记录一致。
2. 当前文件 SHA256、96345字节均与记录及题给值一致；`label=title`；重算 `drawing_hash` 与 confirmation 一致。
3. coverage 精确覆盖6 REQ、6 AC、T01–T06；PRD rev33 / ARCH rev19 的 pins 含 hash 均匹配。
4. 干跑 `01:18:48` 晚于评审 `01:18:22`；无 rev2 `drawing.validated`，明确写了评审之后、注册之前。账本末条声明存在上述问题。
5. 23步逐条有命令、退出码和当前执行结果；全部 cmd/exit 与原始 JSON 一致。明确 `review=not_applicable`、未跑 drawing check；真实账本前后 SHA 相同。
6. 缺口13编号唯一、有处置行，无指定未决词；文件17786字节、仅两个现有类、缺七个目标类，与 AttributeError 输出一致。
7. 相对 Git HEAD，rev1 原文20834字节完整保留。未发现声称 rev2 已注册、已收口、AC已通过，或修改任务/AC/判据。

VERDICT: changes-requested