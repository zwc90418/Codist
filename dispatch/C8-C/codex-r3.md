**1. P1-1、P2-1 均已关闭。** 六组公共入口中，四个同时接受 `now` 和 `today` 的入口都调用 `verdict_day`。只读探针向四处传入冲突值，均得到同一 `ValueError` 和文案 `today 与 now 的本地日历日不一致`。[统一判据](F:/codist/src/codist/arch_impact.py:81)

| 公共入口 | 核对结果 |
|---|---|
| `drawing.*` | `check_file` 在读文件前校验，`validate_machine` 在结构检查前校验。`audit`、`amend` 路径只传日期。 |
| `prd.*` | `register_file` 从注册时刻派生契约债日期，并把同一时刻传给评审门。`confirmation.at` 不再参与注册豁免判定。`check_file` 只收日期。[注册入口](F:/codist/src/codist/prd.py:460) · [评审门](F:/codist/src/codist/prd.py:438) |
| `closure.*` | `check`、`confirm` 从同一 `now` 派生本地日，并将原时刻传给评审债和影响面门。`run_cases` 只向评审门传 `now`。 |
| `portability.*` | `check`、`load_exemptions` 共用一个 `today`，CLI 从入口时刻取本地日。 |
| `impact.*` | `status`、`check` 按注入时刻判授权到期，没有第二个日期输入。 |
| `drawing_checks.*` | 直接调用 `run_checks` 也先校验，再把本地日交给 RUN-DEBT、原时刻交给影响面门。[检查入口](F:/codist/src/codist/drawing_checks.py:126) |

**2. 未发现本轮新增 P0/P1。** 只读探针确认 `prd register` 缺省时读取判定时钟一次，显式 `--now` 时零次。单传 `today` 仍可判契约债，但依赖限时豁免的旧调用现在必须传 `now` 才能放行。探针确认豁免在到期前有效，到期当刻、到期后及缺少 `now` 时均拒绝。

P2/P3：直接调用 `closure.check/confirm` 时，无时区字符串仍可被日期分支当成本地时间，而限时豁免会因缺少时区而拒绝。CLI 已拒绝此输入，未发现误放行。[日期分支](F:/codist/src/codist/closure.py:1008) · [豁免解析](F:/codist/src/codist/review_debt.py:1417)

REVIEW: pass