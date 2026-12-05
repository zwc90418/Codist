<!-- preflight: task=M9-TESTS-FIX drawing=- stage=build write=tests/ -->

# M9 测试修正：三条随真实仓库变化而失效的用例（只改 `tests/`）

你是本仓施工 worker。本轮**只改 `tests/` 下三个文件**，不碰 `src/**`、`docs/**`、`prd/**`、`arch/**`、
`drawings/**`、`ledger/**`、`reviews/**`、`drawings/**`。不写 Git、不写账本事件。

## 背景（三条红都是真的，不是环境噪声）

督导刚完成 ARCH rev35 注册（`supervisor` / `supervisor_config` 两个模块 `planned → existing`，
`arch_hash=95848892128073c1bc539c45d6b92d9ff9534b442265ac4c0f1c8a85dbebb3dd`，账本 seq 428），
并为此新增了一条占位债（`reviews/ARCH-0001.rev35.placeholder.json` + `REVIEW-DEBT.json` 第 35 行）。
另外开发机的全局配置 `~/.codist/agents.json` 现在**含一个 `review` 段**（codex/gpt-6.2-astra 优先、
agy/gemini-4-carbon 次之），这是评审通道的真实配置，**不许改它、也不许把它当噪声绕过**。

全量套件的三条失败：

| # | 用例 | 现象 |
|---|---|---|
| F1 | `tests.test_review_debt.RealRepositoryDebtTest.test_real_debt_enumerates_every_drawing` | `assertEqual(len(rows), 34)` → 实际 **35** |
| F2 | `tests.test_review_debt_retro.RealRepositoryRetroGateTest.test_historical_records_are_consumed_under_the_reviewed_semantics` | 期望 outstanding 列表 8 项 → 实际 **9** 项，多一个 `ARCH-0001`（rev35） |
| F3 | `tests.test_review_lenses.ReviewLenses.test_baseline_rejects_each_missing_lens` | `E_FIELD_OUT_OF_RANGE /reviewer/channel: 实际送审组与探针不一致` |

## 要做的事

**F1**（`tests/test_review_debt.py`）：把 `len(rows)` 的断言从 **34 改成 35**，并在上面那串注释里追加一行，
说明 rev35 那条债的来源（supervisor/supervisor_config 转正）。`outstanding` 列表若也要加一行，按实际顺序加。
**不要**把断言改成「从注册表推导」——这两个用例是变更探测器，硬数字是有意的。

**F2**（`tests/test_review_debt_retro.py`）：在期望列表末尾按**实际顺序**补一个 `"ARCH-0001"`，
并在注释里写明「ARCH-0001 rev35（M9a：两个 supervisor 模块转正）」。

**F3**（`tests/test_review_lenses.py`）：这是**真缺陷**，不是改期望值。该用例在真实仓库里跑，
于是会读到开发机的全局 `~/.codist/agents.json`；全局 `review` 段一生效，用例里伪造的探针组
就与「实际送审组」不一致而报 `E_FIELD_OUT_OF_RANGE`。修法：让用例**只读自己的临时配置**——
在 `setUp`/该用例内把 `CODIST_HOME` 指到临时目录（并在需要时屏蔽宿主祖先目录里的 `.codist`/`.git`，
参照 `tests/test_agents_config.py` 已有的做法），**断言一条都不许放松**。修完后即使开发机全局配置
带 `review` 段，该用例也必须绿。

## 验收（自己跑，落盘到 `dispatch/M9/TESTS-FIX/run/`）

```
py -X utf8 -m unittest tests.test_review_debt tests.test_review_debt_retro tests.test_review_lenses
py -X utf8 -m unittest tests.test_agents_config
py -X utf8 -m unittest tests.test_review_record tests.test_review_record_gate tests.test_review_policy
```

四条都要 `exit=0`。落 `report.md`（`STATUS: done`），写明：改了哪三个文件、F3 的隔离手段、
以及「为什么这不是把断言改宽」。若 F3 必须改 `src/` 才能修 → 写 `blocked.md` 停手。
