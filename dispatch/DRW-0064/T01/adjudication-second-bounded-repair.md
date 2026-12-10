# DRW-0064/T01 第二轮有界修复实施段裁决

## 结论

操作员已于 2026-12-09T18:36:40+08:00 选择 A，授权第二轮有界修复。督导批准进入实施段：只修独立调查确认的 F-01–F-04 与矩阵/AST 补证；实施 worker 不请求 HostReview。实施段核验后，由督导重建并暂存累计包，再派零改动官方 HostReview。

本裁决不是受理，不授权 T02，不豁免 P2，不扩 REQ/AC。

## 授权

- 操作员原话：`直接A，如果修了以后再有其他新问题问题或者不收敛，换一个调查worker，codex astra再次调查`。
- `capability_ref = operator@2026-12-09T18:36:40+08:00:t01-second-bounded-repair#DRW-0064/T01`。
- 若本轮修后再出现新问题或不收敛，停止盲补，改派 codex / gpt-6.2-astra / 只读独立调查；不自行开第三轮。

## 实施范围

生产修改仅限以下 T01 已声明路径：

1. `src/codist/supervisor_handover.py`、`src/codist/supervisor.py`：暖交接/接管锁内 `gate_view` 重验，租约轮换与账本追加同锁序；`--check` 保持只读。
2. `src/codist/gate_adjudication.py`：裁决事件自身可见性、候选集与有效时刻授权窗口统一约束，覆盖 milestone/drawing register/drawing close/closure_debt。
3. `src/codist/ledger_time_view.py`、`src/codist/closure_debt.py`、`src/codist/closure.py`：本地日期连续前缀助手与 `.date()` 派生比较收口。
4. `src/codist/supervisor_loop.py`：先排除已有物理终态轮次，再采集补丁。
5. `tests/test_ledger_time_view.py`：F-01–F-04 正反例、25×4 矩阵、隐藏 `finding.adjudicated@2` 反例、`.date()` AST 传播与登记表同步。

## 硬约束

- 先补真实红测并保存原始输出，再改生产；不得删断言、skip/expectedFailure、force 后门、放宽校验器或改写历史账本。
- `supervisor.py` ≤400、`closure_debt.py` ≤428、`supervisor_loop.py` ≤400、`closure.py` ≤1500，单函数 ≤150；不得分号压缩或删注释凑行数。
- 不改 PRD、ARCH、图纸机器块、注册表、正式评审报告、`.codist/agents.json` 或 Git。
- 若必须新增模块、升图、越出上述写集，或 AST 扩追暴露写集外生产违规，立即停止并返回 `propose_pending`。
- 实施段只写实现、测试、运行证据与收据；不写 canonical `report.md`，不写 `review-request-*` / `review-result-*`，不请求 HostReview。

## 制品归档与替换

- 旧官方复核段 `task_guidance.md`、`review-request-1.json`、`review-result-1.json`、`report.md` 归档到 `dispatch/DRW-0064/T01/review-runs/D-f3a7d6876e5244aa81c54a84a98ee303/`。
- 旧 `receipt.md` 复制到同一归档目录；canonical 收据保留并追加第二轮实施节。
- 新 `task_guidance.md` 作为第二轮实施段唯一增量指引；旧 guidance 的 seq 2105 绑定字节以上归档副本为准。

## 后续

实施段结束并核验后：督导重建 24 路径累计 bundle/diff，冻结工作树并暂存，再派零改动官方 HostReview。验收仍要求 P0/P1=0、旧六项不复发、F-04/F-05 关闭；正式 accepted 后立即精确提交、push 并更新 PR #6。
