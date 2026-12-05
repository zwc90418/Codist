发现 **P2=1、P3=1**；未发现 P0/P1。r2 的末级断链问题已修复，但存在性探测失败仍会被误当成“尚未创建”。

- **P2 — [src/codist/drawing_checks.py:1151](F:/codist/src/codist/drawing_checks.py:1151)：`lexists=False` 不足以证明文件不存在。**  
  `lexists()` 会吞掉 `lstat()` 的 `OSError`。父目录无遍历权限，或父路径存在链接循环时，也会返回假。若路径已有同任务或更早任务的 `created` 覆盖，就会直接跳过方法检查，得到零 finding。  
  已做纯内存只读探测：向 `os.lstat` 分别注入 `PermissionError(EACCES)`、`OSError(ELOOP)`，两者均得到 `lexists=False、findings=[]`。这将“无法确认”错误地视为 REQ-125 的“尚未创建”。建议直接调用 `lstat()`，仅对明确的不存在错误豁免；权限、循环及其他探测错误应拒绝并给出 finding，补对应回归。

- **P3 — [dispatch/DRW-0018/T02/receipt.md:99](F:/codist/dispatch/DRW-0018/T02/receipt.md:99)：收据仍混有 r2 口径。**  
  此处仍写 `target.exists()` 为假才豁免；第 31 行仍将 `evidence-r2.txt` 标为“最终”。应同步为 r3 实际实现和证据，避免收据内部矛盾。

其余核对结果：

- 断链回归确实能捕获 `lexists` 退回 `exists`；普通目录及 FIFO 会进入非文件拒绝分支。父目录缺失仍可豁免。
- 文件级两向检查、`authority_of` 不算创建、同任务不判步骤先后均保留；已有文件仍检查 AST。
- 删除 AST、晚创建者、无创建者分支，分别会使 c1、c4、c3 失败。新增测试没有空断言、跳过或吞失败。
- m5b 只修改 `CreatedCoverage`，原七个方法及断言未改。按约定排除 `AGENTS.md`、`scripts/` 后，差异未越权。
- 已核对现有日志：2488 条、1 条失败；既有失败归因有 T01 收据支持，本轮未独立复跑。

全程未修改仓库、未 commit/push、未运行测试套件；只读探测使用 `-B` 禁止写入字节码。

结论：不可收