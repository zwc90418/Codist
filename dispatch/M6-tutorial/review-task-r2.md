# M6-tutorial 自评审 r2（只读）

r1 结论：**FAIL，P0=0 / P1=0 / P2=7 / P3=2**（`dispatch/M6-tutorial/codex-r1.md`）。
本轮按 r1 逐条修改，请核验每条是否真的关闭（给 file:line），并重新做一遍四项评审。
仍然只读：**不要跑测试套件或任何门禁**，不要改文件、不要 Git。

## r1 的 P0/P1/P2 与对应修改

| r1 编号 | 问题 | 本轮改动 |
|---|---|---|
| P2-1 | `@5` 漏讲单跳字符串仍被接受 | `SKILL.md` 的 `resolution_by`「形状」条改成「多跳必须数组；单跳仍接受字符串」，并引 `drawing_schema.py:462-478` |
| P2-2 | 把漏跳归给 `E_RESOLUTION_ORDER` | 新增「覆盖优先于排序」：漏跳先报 `E_ENTRY_CROSS_AUTHORITY`（`entry_authority.py:190-192`），凑数/换序才是 `E_RESOLUTION_ORDER`（`:233-257`） |
| P2-3 | 闭包说明漏「至少一个可用生产者」 | `SKILL.md` 闭包段改成「闭包内生产者通过；否则本任务合规 step 证据通过；两者都没有才报错」，并写明跨任务只看 `depends_on`、步骤编号先后不修复跨任务判定 |
| P2-4 | `E_ARCH_STALE` 讲成版本号驱动 | 改成三条件（内容 hash / 生效点 / 影响面），引 `drawing_arch_pin.py:199-234` |
| P2-5 | 测试拦不住语义漂移 | `tests/test_skill_tutorial_matches_tool.py` 新增：用纯函数 `_check_step_intent` 跑教程示例（含去掉入口点名、换 CLI 命令两条变异必须红）；`MAX_RESOLUTION_HOPS` 常量绑定；码表小节号从 `DRAWING-CODES.md` 实际行解析后比对；`not_consumed` 三个码必须在同一个「不豁免」句子里；`check_created_coverage` 的版本门与 `_existing_declared`/`_ast_has_method` 在函数体内核验 |
| P2-6 | 报告规则无法判定写入先后 | `docs/DISPATCH-TEMPLATE.md` 硬规矩 3：评审前只能写 `blocked.md`（`STATUS: blocked`），`report.md` 在全部评审落盘后一次性写成；报告引用评审文件与 `run/review-r*.log` 的 mtime；验收人比对 mtime 顺序，评审前出现 `report.md` 直接判违规 |
| P2-7 | `gates.log` 无法辨别人工仿写 | 硬规矩 4：每个工具行必须引用同一次调用的原始输出 `run/<n>-<slug>.out` 与 sha256；只能追加，旧行前缀哈希可核；`ANNOTATION` 行禁止精确时刻 |
| P3-1 | 「二选一」易读成互斥 | 改成「至少写一个；两个都写时分别校验」 |
| P3-2 | 外层三反引号与内层冲突 | 模板外层改四个反引号 |

## 请重点复核（r1 点名的可绕过路径）

1. 教程示例被改成 `entrypoint:EP-99`（不存在的入口）时，新测试是否仍能通过？
2. 实现 `MAX_RESOLUTION_HOPS` 改成 9 时，新测试是否失败？
3. 教程引用的小节号从 §8.16 改成 §8.99 时，新测试是否失败？
4. 把「不豁免 `E_ARTIFACT_UNPRODUCED`」改成「豁免……」时，新测试是否失败？
5. 移除 `check_created_coverage` 里的版本门时，新测试是否失败？
6. 模板两条硬规矩现在是否**可由验收人按文件与 mtime 逐条判定**？还有没有自相矛盾或不可观测的要求？

## 输出格式

第一行给结论：`PASS` / `PASS-WITH-NOTES` / `FAIL`，随后 `P0=n / P1=n / P2=n / P3=n`。
然后一张表：问题级别、位置（file:line）、现象、依据（实现或模板 file:line）。
最后列出「r1 各项是否关闭」与「已核对且成立」的断言。
