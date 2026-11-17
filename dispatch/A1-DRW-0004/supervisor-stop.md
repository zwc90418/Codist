# 督导：中止 r9，只做两件收尾

我 **kill 了 codex r9 的进程**（02:37:48）。原因：`reviews/DRW-0004.rev6.review.json` 绑的是
**已注册的 md 字节**（`bf4accde…`，41999 B），与 `reviews` 里的 10 份材料哈希全部一致，
`py -m codist.review check --type drawing --root .` = `records=ok`。r9 评的是 r8 之后的代码增量，
不是注册门要求的对象，不值得再等。

**不要伪造 r9 的结论，也不要再起新的 codex 轮。**

## 立刻做两件事，然后停手

1. **撤掉 `tests/test_owner_handover.py` 的那个条件分支**（第二次要求）：把
   `registered_targets()` 里 `+ ([read("drawings/DRW-0004.md")] if "DRW-0004" not in ... else [])`
   整段删掉，恢复 HEAD 版本的那一行。rev6 已注册（seq266），这段分支现在恒为 `[]`，
   留着只会让下一个读测试的人以为「未注册草稿也能过」。
2. **在 `report.md` 末尾追加一节「r9 中止」**：写清 r9 是真的跑了（02:21:57 起）但被督导
   02:37:48 kill，`codex-r9.md` 为空是因为进程被杀而不是评审通过；注册所依据的是 r8 的
   `pass / 0 findings`。`codex-r9.console.log` 原样保留，不要删。

## 不要再做

不要再跑全量套件、不要再改 `drawings/DRW-0004.md`、不要再改 `reviews/DRW-0004.rev6.review.json`、
不要再起 codex。套件由我在撤销后跑一次，然后提交。

做完回一句 `收尾完毕`。
