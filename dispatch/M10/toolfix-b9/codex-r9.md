三条已修复，[report-r9.md](F:/codist/dispatch/M10/toolfix-b9/report-r9.md) 标记为 `STATUS: done`。

- 图纸注册按锁内日期检查 RUN-DEBT。债务到期时注册退 `2`，账本事件数和产物字节均无变化。只读检查仍接受注入的 `today`。把注册判定日改回调用方 `today` 后，回归用例成功捕获误放行。
- 空账本检查只忽略普通 `.lock` 文件。带残留的 `.lock/` 实测返回 `E_SEGMENT_TAMPERED`。当前 Windows 会话缺少创建符号链接的权限，符号链接分支通过模拟验证。
- `milestones confirm` 对缺省 `--now` 和显式空串给出不同诊断。

三组必跑单测共 **179 例通过**。ARCH 校验和 `git diff --check` 均退出 `0`，DRW-0056 返回 `pass`。指定保护文件的 SHA-256 前后一致。