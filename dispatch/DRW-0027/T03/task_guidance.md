# 督导裁定 R3（T03 第三轮 repair）：一次把「时间比较」收敛成一个全序，并用矩阵测试扫完

## 已经连续三轮的其实是同一件事

| 轮 | finding | 性质 |
|---|---|---|
| 1 | `T03-BREAK-01` 分钟精度 `HH:MM` 被拒 | 消费端正则 vs 生产端 `fromisoformat` |
| 2 | `T03-BREAK-02` ISO-8601 基本格式被拒 | 同上 |
| 3 | `T03-BIZ-03` 生产端接受 >6 位小数秒，消费端按微秒比较会把「严格晚到」当相等放行 | 精度截断 |

三条同源：**时间比较没有唯一的全序定义**。所以本轮要做的不是补第三条规则，而是把比较收敛到一处。

## 必须达成

1. `src/codist/drawing_relations.py` 里只保留**一个**时间比较入口，例如：

   ```
   _moment(value) -> tuple[datetime, str] | None
   ```

   - 用 `datetime.fromisoformat` 解析（与生产端同源，不再自己写正则）；
   - `tzinfo is None` → `None`（fail-closed）；
   - 同时把原串里的小数秒**按原样保留**成第二关键字（右侧补零到固定宽度，例如 12 位），
     这样「微秒相同但第 7 位更大」也能判出严格晚到；
   - 比较时按 `(datetime, fraction)` 元组做全序：先比 `datetime`，相等再比小数位串。

2. **不许**再按格式写 `if "T" in ...` / `if value.endswith("Z")` 这类分支；**不许**再把精度截断到微秒后当成等号。
3. 语义保持：`at` 晚于注册时刻 → `E_DRY_RUN_OPEN`（文案含「晚于注册时刻」）；非法 `confirmation.at` →
   报 `confirmation.at`；已注册版本不回扫（DEC-08）；`CHECK_MODULES` 三参签名不变。
4. 行数：`drawing_relations.py` ≤ 400（删正则腾出的空间足够放这一个入口）。

## 测试要求：把「打地鼠」换成矩阵扫描

`tests/test_dry_run_timestamp_gate.py` 加一组**参数化矩阵**，全部由生产端 `dry_run.run()` 真实写出再消费：

- 形态：扩展格式带秒 / 不带秒（`HH:MM`）/ 基本格式（`YYYYMMDDTHHMMSS`）/ 带 `Z` / 带 `±HH:MM` / 带 `±HH` / 逗号小数；
- 小数位数：0、1、3、6、**7**、**9**；
- 关系：**相等**（全部放行）、**晚 1 微秒**（全阻断）、**晚 1 纳秒**（若该形态支持，必须阻断）、**早 1 秒**（放行）。

矩阵里任何一个格子红了就是真缺口；绿了才算这三条 finding 一起闭环。行数别硬塞——把生成器写成辅助函数即可。

## 写集

只许动：`src/codist/drawing_relations.py`、`tests/test_dry_run_timestamp_gate.py`、`tests/change_support.py`（仅夹具）。
禁改：`src/codist/dry_run.py`、`src/codist/worker_runtime.py`（生产端是权威）。若你认为生产端才是错的，**停手 propose**。

## 判据

- 图纸 `steps[].run` 逐条跑，红/绿两次证据都留。
- 自评审 `scripts/review.py --model gpt-6.2-astra`，P0/P1/P2 清零再写 `report.md`，明确写
  「`T03-BREAK-01`、`T03-BREAK-02`、`T03-BIZ-03` 三条均已闭环」并给出矩阵测试名与断言。
- 施工期间不写 Git。
