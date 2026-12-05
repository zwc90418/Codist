CONCLUSION: fail
FINDINGS: 3

| severity | id | path:line | 证据 | 为什么 | 怎么修 |
|---|---|---|---|---|---|
| P1 | F-02 | [src/codist/ownership.py:105](/F:/codist/src/codist/ownership.py:105) | `_settled_sources` 捕获账本损坏、读取失败等异常后返回 `None`；`handover_map` 将其解释为不限制移交来源。 | 已注册但收口任务未受理时，只要账本损坏，移交便可能重新生效。正常路径已修复，但 F-02 尚不能关闭。 | 区分“无账本夹具”与“已有账本不可验证”；后者必须拒绝判定。补损坏账本下 `owner_of`、注册检查均不得放行的反例。 |
| P1 | F-10 | [src/codist/ownership.py:615](/F:/codist/src/codist/ownership.py:615) | 新过滤读取 `root` 的账本，但 `_global_owner_drift` 第 740 行及 `_check_created_global` 第 801、815 行调用 `owner_of` 均未传 root；`scope_drift.check --root` 只传递图纸集合。 | 从其他目录检查目标仓库时，会用当前目录账本判断目标图的移交。有效移交可能被过滤，随后属主冲突被调用方吞掉，旧属主按本地声明获放行。 | 沿检查调用链传递目标 root，或统一注入该仓库已验证的收口事实；补 cwd 与 root 不同、两份账本状态相反的覆盖。 |
| P2 | F-11 | [drawings/DRW-0004.md:413](/F:/codist/drawings/DRW-0004.md:413) | 本轮新增修改 `ownership.py`，但整图模块与交付物均未声明该文件；T01 仅列 `plan_model.py` 和只复跑的 `tests/test_ownership.py`。 | 三个先前补充的交付物覆盖 dispatch/closure 改动，却未覆盖本轮移交门实现，施工合同再次落后于实际范围。 | 补 `ownership.py` 的任务归属、交付物、REQ-73 回指及验证证据，同步生成脚本并重新签认。 |

NOTES:

- F-09 可关闭：缺 `drawing_id` 的旧格式受理事件已按全局受理处理，与 `plan_model` 的归属规则一致。
- 正常账本下，两处入口均使用同一过滤；里程碑收口、收口任务受理两个分支齐全，无账本及无 milestone 的兼容分支保留。
- 对照 rev5，未发现原步骤命令、交付物、禁止项或追溯范围被删除；21 条步骤三件套齐全，已声明模块可达且层级匹配。
- 收口门仅约束有收口任务的图；派工门按最近收口与重开顺序判定。`expect_code` 未声明分支保留。
- PRD rev33、ARCH rev19 的哈希、pin 与注册事件一致。图纸计算哈希及签认均为 `59377cf1…b41d413`；签认晚于干跑记录及本轮输出 mtime。
- 本次仅静态只读核对，未运行测试、未写文件、未使用 Git。