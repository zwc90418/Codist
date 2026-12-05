# 裁定八：预筛收据的键与校验位置（2026-11-24T01:10+08:00）

你第 7 轮如果又停在 c3（`code_facts` 没有硬门禁收据），原因是我没把"收据长什么样、谁来校验"定死。
现在定死，照做即可，不用再问。

## 1. 收据形状（唯一口径）

`dispatch/<图>/<任务>/code-bundle.json` 的 `code_facts` **必须**含两个键：

```json
{"arch_check": {"exit": 0}, "tests": {"exit": 0}}
```

- 值的语义：**本地硬门禁的退出码**（`codist.arch check` 与本次任务点名的回归命令）。
- 其它键（`diff_path` 等）不限，`code_facts` 本来就是开放映射。

## 2. 校验位置（归你，`review.py`）

`review run --type code` 在**调用通道之前**读束并校验：

1. 两个键存在、都是对象、`exit` 都是整数 → 否则 `E_FIELD_MISSING`（path 指到 `/code_facts/tests/exit`
   或 `/code_facts/arch_check/exit`），**退出非 0，通道调用 0 次**；
2. 任一 `exit != 0` → 预筛红：打印拒绝、**退出非 0**、通道调用 **0 次**、不写 `review.requested`；
3. 全绿 → 继续。

**不要**改 `src/codist/code_bundle.py`（T01 的模块，不在你写集）：束的**生成**不在你这里，
谁产 `code-bundle.json` 谁负责写这两个键（本仓当前是派工侧脚本，我补）。你只做**读与校验**。

## 3. c3 的用例怎么落

`test_prescreen_failure_exits_without_channel_call` 用**夹具束**（临时根里自己写一份 `code-bundle.json`）：

- 情形 A：`arch_check.exit = 2` 或 `tests.exit = 1` → 断言退出非 0、`execute` 调用 0 次、无 `review.requested`；
- 情形 B：缺 `tests` 键 → 断言 `E_FIELD_MISSING`、退出非 0、`execute` 0 次。

两条都在同一个方法里（`subTest` 区分），不要新增方法名。

## 4. delta stale 的归属（你说复现了）

`E_REVIEW_RECORD_STALE` 的**正确触发条件**：同一束（受审清单 + 受审材料字节 + 任务证据）不变，
但报告里的 `prior_report_sha256`/`delta_diff_sha256` 对不上。若你的复现是"只加了两个报告字段"
就 stale，那才是缺陷，给最小复现（哪两个字段、哪行判的）；若夹具同时换了材料或 `at`，那不是缺陷。

**不许**为了绿去放宽 stale 判据、改束哈希或改 `code_bundle.py`。

## 5. 额度不变

`review.py` ≤ +14 行、`review_channel.py` ≤ +18 行、`review_lenses.py` ≤ 400 行、
`channel_adapter.py` / `code_bundle.py` 都不许改。放不下就 propose 并给精确缺口。
