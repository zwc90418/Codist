# DRW-0064/T01 rev3 r17：官方 HostReview 剩余 6 项修复

## 结论

官方 HostReview 报告 `reviews/D-993d32c5e3fc4576b8b9f9c42784d226.json`，SHA-256 `b38d2fdf97075148bd739e0164d9532e2275de43725778a285a2abe6a80b2132`，receipt completed，review check 通过。结论 **fail**：P1=3、P2=3。

批准一次有界修复续派，逐条修复 F-01–F-06 并补回归；修复后重建 bundle 并再次运行官方 HostReview。本裁决不是受理。

| ID | 级别 | 位置 | 必须修复 |
|---|---|---|---|
| F-01 | P1 | `closure.py` | M10C 等两位数字里程碑的教学复核必须传入锁内有效时刻，字符串比较不得关闭时间上限。 |
| F-02 | P1 | `supervisor_wake.py` | 常驻验收分类必须在锁内有效时刻完成，不能先用 tick at 判过期并提前 repair。 |
| F-03 | P1 | `evidence_waiver.py` / `drawing.py` | 图纸注册/关图只能引用可见前缀内的 waiver_seq，禁止物理历史与原始 at 绕过。 |
| F-04 | P2 | `supervisor_adhoc.py` | requested 已落盘、started 未落盘时保留恢复材料与 running 状态，同 id 可恢复。 |
| F-05 | P2 | AST 门 | 覆盖 `list(prefix_effective_times(...))` 等物化包装后的局部时间绑定。 |
| F-06 | P2 | `supervisor_authority.py` | 旧式撤销引用多候选时按授权查询口径保留歧义，不得移除全部候选。 |

## 执行要求

1. 每条 finding 补真实回归测试，覆盖 M10C 教学未来记录、tick 回拨、不可见豁免、requested/started 间失败、AST list 包装与撤销歧义。
2. 保留 r6–r16 全部契约、行尾风格、journal 恢复、公开错误面与 90 项 C-06。
3. 已封顶文件净增 ≤0；`ledger_store.py` ≤423；新模块 ≤400；单函数 ≤150。不得删 case、skip/expectedFailure、留 force 后门。
4. 复跑 C-01–C-08、F-01–F-06 定向测试与相关兼容测试，保存真实输出。
5. 写 `dispatch/DRW-0064/T01/repair-r17.md`；不得请求宿主评审，由督导重建 bundle 后运行官方 HostReview。
6. 不写 Git、不手改账本/注册表/图纸机器块/正式评审报告。

## 证据

- 官方报告 `reviews/D-993d32c5e3fc4576b8b9f9c42784d226.json` 与 receipt completed，review check 通过。
- 当前 bundle `68a0c86a1c1117aece22b72e96d8111d0fefd1185a559e8051763eb2053009a0`，24 路径、undeclared=[]、byte diff 425,493 B。
- 行尾归一化已保持，后续不得重新引入 CRLF/LF 噪声。

## 后续

修复后仍须官方 HostReview 与督导复跑；P0/P1 未清零不得受理或开 T02。T01 accepted 后先恢复原生 worker 配置并完成逐任务 GitHub 同步。
