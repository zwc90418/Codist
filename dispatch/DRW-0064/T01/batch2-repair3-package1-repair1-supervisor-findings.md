# DRW-0064/T01 Batch 2 Repair 3 包一修正督导复核

> 时间：2026-12-10T16:51:55+08:00  
> 状态：`blocked` / `fail`  
> 结论：P0=0、P1=1、P2=0（督导动态探针确认；独立复审未再启动）  
> 处置：按操作员 2026-12-10T16:17:25+08:00 指令，推送当前代码现状到 PR #6 后停止；不再修补、不合并、不进入后续批次或 T02。

## R-33（P1）ARCH committed 同端点记录与投影一致性篡改仍被接受

### 触发条件

1. ARCH 账本存在一个已发布版本，且显式 rebuild 已生成带非空 `orphans` 的 committed 发布记录；
2. 攻击者同时修改：
   - 发布记录 `input.orphans` 为另一个合法、排序后的孤儿名；
   - 发布记录 `targets[*].sha256` 为伪造投影字节的 SHA-256；
   - `arch/REGISTRY.json` 为包含同一伪造 orphan 的字节；
3. 在相同端点再次执行 `arch rebuild`。

### 实际行为

督导动态探针确认：第二次 rebuild 返回 `ok=True`，随后覆盖并修复了被篡改的发布记录与 REGISTRY。

探针输出：

```text
first_rebuild_ok= True []
good_orphans= ['ratchet-baselines/ARCH-0001.rev99.json']
second_rebuild_ok= True []
record_preserved= False
registry_preserved= False
PROBE_RESULT=ACCEPTED_CONSISTENT_ORPHAN_TAMPER
```

探针脚本：`run/t01-supervisor-verify-batch2-repair3-repair1-20261210/probe_arch_committed_orphan_dual_tamper.py`  
SHA-256：`6fe3c1d6c4fd3f2de22f5d27cb839ac6251bf320f7970de9422badf1cac3da40`

### 期望行为

同端点 committed 记录必须按旧端点从账本与确定性构建器重新计算目标字节，并与记录清单比较。记录与投影被一致性篡改时，重算结果应不同于记录，必须 fail-closed 并保留可疑字节；不得把记录中的 `input.orphans` 当作真值注入重建。

### 根因

`src/codist/arch_snapshot.py:329-343` 的 `_verify_old` 在 committed 分支调用 `registry_document` 后，直接执行：

```python
if rec["input"]["orphans"]:
    old_doc["orphans"] = rec["input"]["orphans"]
else:
    old_doc.pop("orphans", None)
```

因此 committed 旧端点核验信任记录自带的 orphan 列表，而不是使用同一确定性 ratchet/orphan 构建器重算。只要记录中的 orphan、目标哈希和投影字节三者一致，`_verify_existing_record` 就会把它当作可修复投影并接受。

### 为什么现有测试没拦住

- R-28 的 ARCH committed 用例只修改 `targets[0].sha256`，没有同时修改投影字节；
- R-28 的双篡改用例只覆盖 `prepared + 新端点`；
- 没有覆盖 `committed + 同端点 + 非空 orphans + 记录/投影一致性篡改`。

### 影响

发布记录的完整性与审计保证仍可被一致性篡改绕过，违反 R-28“同端点重算目标必须与 prepared/committed 清单比较、ARCH 不得例外”的明确要求。这是行为/完整性 P1，不能按历史证据或工程严谨性缺口豁免。

### 最小修复方向（本轮不实施）

committed 旧端点核验必须使用与普通注册重放、显式 rebuild 相同的确定性目标构建器重新计算 orphans 和 REGISTRY 字节；不得把 `rec["input"]["orphans"]` 直接注入作为真值。补充上述一致性篡改反例，并要求记录与投影字节均保留。

## 督导复核其余结果

- 收据 12 个文件哈希、22 个证据哈希全部匹配；
- 1,161 个受保护对象除官方账本 HEAD/current 前进外零漂移；
- 9 个生产文件行数、LF、分号增量全部达标；
- ARCH 正本与 rev75 均为预期 exit 2，23 条错误全部落入三项精确单模块例外，0 条意外错误；
- 仓内发布记录与 sidecar `.lock` 均为 0；
- 共享发布模块运行时未泄漏导入 `ledger_store`、`ratchet_inputs`、`arch_snapshot` 等反向依赖；
- 督导首轮 AST SCC 扫描把既有 `_ledger_recover ↔ ledger_store` 环误纳入新发布域，已修正为只检查 `projection_publication` / `projection_lock` 所在 SCC；这是督导审计脚本口径修正，不是生产代码改动。

## 停止决定

R-33 已由督导动态探针确认，触发操作员“这次如果还有问题，就将代码现状推一次 PR 然后停下来”的止损条件。当前不派下一轮修复、不启动独立复审、不请求 HostReview、不受理 T01；先保存当前代码与证据，更新 PR #6，然后停止本班推进。
