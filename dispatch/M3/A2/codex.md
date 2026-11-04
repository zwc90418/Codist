P0=0 / P1=0 / P2=1

- [P2] [dispatch/M3/A2/criteria.md:180](<仓库根>/dispatch/M3/A2/criteria.md:180) 同一物理行多句共享判定，属已登记限制 → 按现有安排由 supervisor 在 A2 合并后下一轮处理，不阻断本轮。

**未发现未处置 P0/P1。** 上轮 4 项 P1 已修复；指定 10 组、14 条判定及理由逐条核对通过。

- proposed strict、非 strict、正式 claims、sources：全部 exit 0。
- 指定三个测试类：45 项全部通过。
- 29 个内存反例通过，覆盖要求的拒绝条件；`to_prd` 不认领 REQ，`text`／`kind` 不一致均报 `E_CLAIM_SHAPE`。
- 1129 个 id 与正式 claims 完全一致；697 条 `prd`、432 条 `out_of_scope`；90/90 REQ 有未漂移认领，`undecided=0`、`to_prd=0`。

全程只读，禁用字节码写入；未运行全量测试，未修改文件、账本或 Git。