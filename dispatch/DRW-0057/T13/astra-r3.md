verdict: fail

| R2 项 | 第 3 轮独立静态复核 |
|---|---|
| **P1 · #1/#3 文件与目录排除** | `assets/__pycache__` 普通文件和 `assets/.lock/` 目录两个原例已修复，但临时目录规则仍不区分类型。`src/codist/ledger_store.py:67` 将仓内 `TEMP`、`TMP`、`TMPDIR` 路径加入排除表，不验证它是目录；`src/codist/waiver_snapshot.py:52` 对同名普通文件也返回排除。若临时目录配置已失效、原路径现为普通文件，该文件不会进入执行副本，修改它也不会改变评审基线或锁内摘要。 |
| **P1 · #2 无尾斜杠 workspace** | `workspace: ["order"]` 原例已修复，但精确文件声明仍有两套路径语义。例如 `order/./cfg.json`：`src/codist/waiver_snapshot.py:28` 只清理开头的 `./`，因此 `src/codist/waiver_snapshot.py:71` 不会把树中已有的 `order/cfg.json` 加锁；执行侧 `src/codist/closure.py:628` 却用 `resolve()` 将两者视为同一可写文件。同一命令暂改后恢复，`src/codist/closure.py:1028` 的事后比较看不到变化。应让锁表与执行侧消费同一规范路径，或一致拒绝非规范声明。 |
| **P1 · #1 遍历失败** | **原 P1 已闭环，另有 P2 错误处理回归。** `src/codist/ledger_store.py:71` 会重抛目录枚举错误，签发不会再接受截断摘要。但 `_collect` 只在首次复制时转换异常；副本在命令间重扫（`src/codist/closure.py:1073`）或最终重扫（`src/codist/closure.py:1075`）遇到 `PermissionError`，仍会向外抛出原始异常，而非报告 `E_HEAD_MISMATCH`。这条路径不会误写账本，但也不是施工说明所称的受控拒绝。 |
| **P2 · #2 大小写敏感卷测试** | **已闭环。** `tests/test_m10_waiver.py:1450` 使用同拼写路径，无条件断言写保护与零写；`tests/test_m10_waiver.py:1460` 只在小写路径确实可见时运行异形拼写用例。大小写敏感卷不再把“读不到文件”误当作写保护。 |

#4、#5、#6、#8、#9 在合同八文件内未见本轮回归。#7 按操作员裁定单列记债（owner=`supervisor`，到期 `2026-12-15`），不计入结论。**本轮未改文件，未运行测试或门禁；C-47～C-49 仅为施工方自证。**