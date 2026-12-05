# 裁定七：额度更正——rev30 不在今夜，按现有余量放（2026-11-24T00:55+08:00）

裁定六第 3 条我给了"额度已批"，**那条作废**。我当时准备走 ARCH rev30 加批准，实测发现 rev30 会让
`DRW-0024`（钉 rev29）失效、必须重钉，而重钉又撞在 `amend` 的既有缺陷上——**等于把 M8b 卡死在半路**。
我撤销了那次授权（`grant.revoked` seq 389），rev30 顺延到 M8 收口批（含 13 模块转正与收紧）。

所以你按**现有余量**做。实测余量（`py dispatch/M8/tools/src_slack.py`，以 `arch check` 的实测为准）：

| 文件 | 现状 | 上限 | 余量 | 你能做什么 |
|---|---|---|---|---|
| `src/codist/review.py` | 2038 | 2052 | **+14 行** | 只做编排 |
| `src/codist/review_channel.py` | 1355 | 1373 | **+18 行** | 一次通道调用 + 取正文 |
| `src/codist/review_lenses.py` | 新 | 400 | **≤400 行** | 题面构造、解析、三透镜判定全放这里 |
| `src/codist/channel_adapter.py` | 400 | 400 | **0** | **不许改**（裁定六第 3 条作废） |
| `src/codist/review_model.py` | 617 | 617 | 0 | 不许改 |

## 分配（照这个放，别摊平）

1. **`review_lenses.py`（新，纯 domain，≤400 行）**：三透镜题面（要问什么）的构造、把通道正文
   解析成结构化作答、`evaluate(answer, facts, rules)` 的判定、`discipline_state`。
   全部是纯函数：吃字符串/dict，不读盘、不调通道、不 import io/service。
2. **`review_channel.py`（io，最多 +18 行）**：一个函数，把"配置里解析出的组"变成**一次** `execute` 调用，
   把 `ExecResult.stdout` 指向的文件读成字符串返回。**不超过 18 行**。
3. **`review.py`（cli，最多 +14 行）**：预筛红判定（`code_facts` 里 `arch_check.exit != 0` 或 `tests.exit != 0`
   → 直接退出、0 次调用）→ 调上面那个函数拿到正文 → 交给 `review_lenses` 解析+判定 → 把结果塞进报告。
   只写编排，不写题面、不写解析。

## 放不下怎么办

**不许**：改 `arch/ratchet.json`（那是注册锚，改了 `arch check` 直接红）、删文档字符串/空行凑数、
把逻辑塞进不相干的模块（`arch_impact`/`next` 有余量但不是它的家）。

放不下就**停手 propose**，回执给三样：① 哪个文件差几行；② 为什么这段不能挪进 `review_lenses`
（如果是纯逻辑，就别挪，放进去）；③ 你建议的最小额度与理由。我按 ARCH rev30 决策，你不用等我猜。

## 自评审前必跑

```
py -X utf8 -m codist.arch check arch/ARCH-0001.md     # 必须 exit 0，且不新增 E_ARCH_RATCHET*
```
