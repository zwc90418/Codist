# 督导：rev6 已注册（seq266），请做一件小事并复跑

我刚在真仓库跑了 `drawing check --stage full drawings/DRW-0004.md` = pass，**rev6 已注册为账本 seq266**
（`drawing_hash=888d0774…`）。现在你只需要做三件事，做完就不必再动别的：

## 1. 撤掉 `tests/test_owner_handover.py` 里那个条件分支

见我的第二份裁决第 2 条：那段 `if "DRW-0004" not in {...}` 是为了让未注册草稿在套件里过关而改的测试，
属于掩盖预期失败。现在 rev6 已注册，把它**按 HEAD 版本原样恢复**（只恢复这一个 hunk，
`registered_targets()` 其余内容不动）。

## 2. 复跑并记录

```
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m codist.plan --write
py -m codist.plan --check
py -m unittest discover -s tests -t .   > dispatch\A1-DRW-0004\run\05-unittest-registered.out 2>&1
py -m codist.ledger verify --full
py -m codist.portability check --all
```

`05-unittest-registered.out` 里要能看到 `Ran N tests` 与最终 `OK`。**注意：不要再改
`drawings/DRW-0004.md`（已注册，改了就是改已注册版本）**，也不要改 `reviews/DRW-0004.rev6.review.json`。

## 3. 在 `report.md` 末尾追加一节「注册后复跑」

写清：撤了什么、五条命令各的退出码、测试计数、以及 `plan --check` 是否 0。做完回我一句 `已复跑完毕`。
如果复跑红了，把红的原因和最小修法写清，**不要自己改图纸**。
