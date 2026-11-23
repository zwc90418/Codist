# T02 裁定二：AC-19 的"已确认清单"取 doctor 的规则块；授权迁移回归夹具

- 时间：2026-11-24T00:00+08:00
- 依据：T02 第 2 轮停手两点成立。第 2 点（`tests.test_review_checks` 不存在）是**我任务书写错**，我认。

## 1. 「已确认的架构纪律清单」的权威位置

**不是新造文件**：本仓的权威是 `codist.doctor` 的规则块（`doctor#rules_check` / `inject_rules`，
四态 `OK/STALE/DRIFT/MISSING`，未确认时 `BLOCK_CONFIRM_REQUIRED`），规则编号就是注入在项目规则文件
（本仓 `AGENTS.md`）里的那一份 R1–R22 + M1。

- `review_lenses` 是 domain，**不 import doctor**；由 CLI/service 调 `doctor.rules_check(root)` 取
  `{state, rules[]}`，把 `rules` 作为**纯数据**注入 arch 透镜。
- 状态不是 `OK` → 硬阻塞 `BLOCK_CONFIRM_REQUIRED`，**不产出 arch 栏 finding**；不许回退成"默认 R1–R22 就算确认"。
- 机器只校验 finding 引用的 `rule` 存在于注入的 `rules[]`。

## 2. 授权迁移 `tests/test_review_channel.py` 的回归夹具

- 该临时根里 `review run --type code` 期望退出 0：授权你在夹具里**先注入已确认规则块**
  （`doctor.inject_rules(root, confirmed=True)` 或等价调用），让"已确认"成为夹具事实；
  另加一条**未确认**情形（不注入）断言 `BLOCK_CONFIRM_REQUIRED` 且通道调用 0 次。
- **只准改夹具与新增断言**，不许删用例、不许放宽原有断言、不许把 run 的成功标准改掉。

## 3. 回归命令更正（我写错的那条）

`tests.test_review_checks` 不存在，**不用跑**。改为：

```
py -m unittest tests.test_review_model tests.test_review_channel
```

（我核过：这条当前 44 例绿。）


## 4. 交付范围与挂账不变

授权集不变（`review_lenses.py` 新、`tests/test_review_lenses.py` 新、`review.py`、`review_model.py`、
`tests/test_review_channel.py` 夹具部分）；`M8B-DRW0024-REV2` 仍挂账。
