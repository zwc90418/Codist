<!-- preflight: task=M9-REVIEW-PATH-FIX drawing=- stage=build write=tests/test_agents_config.py -->

# 小修：`test_agents_config.py:172` 的通道调用次数是 REVIEW-PATH 改动的直接后果

你（或同位 worker）上一轮把 `codist.review run --type code` 改成：**仓库里没有 `reviewers.json` 时
只跑 `probe` 一个阶段**（有旧文件时仍 `reuse`+`probe`）。`tests/test_review_run_path.py` 已经按这个口径
覆盖了两种情形，但 `tests/test_agents_config.py` 里有一条断言还按老口径写死：

```python
# tests/test_agents_config.py:172 附近
self.assertEqual(channel.call_count, 2)   # 期望「第二轮跑两个阶段」，现在只有 probe 一个
```

失败现场：`FAIL: test_configured_review_limit_blocks_next_run_before_channel` → `1 != 2`。

## 要做的（只改 `tests/test_agents_config.py`）

1. 把第 172 行那条断言改成按**当前口径**判断：这个用例的仓库里**没有** `reviewers.json`，
   所以第二轮只应调用 **`probe`** 一个阶段 → `self.assertEqual(channel.call_count, 1)`。
2. 在它旁边补一条**更强的**断言：`channel` 的调用参数里阶段名只有 `"probe"`，
   即 `[call.args[0] for call in channel.call_args_list] == ["probe"]`（或等价写法），
   证明 `reuse` 确实没被调用——**不许**只把数字从 2 改成 1 了事。
3. 该用例的**主题**（`max_self_review_rounds=2`、第二轮照跑、`len(adapter.calls) == 2`、
   报告落 `--report` 指定路径）一条都不许改或放松。

## 验收（落盘 `dispatch/M9/REVIEW-PATH/run/05-agents-config-delta.out`）

```
py -X utf8 -m unittest tests.test_agents_config
py -X utf8 -m unittest tests.test_review_run_path tests.test_review_channel
```

两条 `exit=0`。不碰 `src/**`，不跑全量套件，不写 Git/账本。落 `report.md`（`STATUS: done`），
写清改的是哪一行、新增的额外断言是什么、为什么这不是放松断言。
