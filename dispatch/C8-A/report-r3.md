STATUS: done

## 修复结果

- **P1-1** 永久时钟例外绑定源码路径、顶层函数名及最近语句的 `ast.unparse`。回归覆盖同一行的判定和时间戳赋值、单独的 `enabled = time.time() > 0`、核准语句追加比较，以及四条原样语句通过 rev20、rev21、rev100。
- **P1-2** 结构校验和评审范围复用同一次钉版 PRD 核验。正文首次可读且后续读取会失败时，只覆盖 `REQ-02` 的报告因缺 `REQ-94` 被拒，正文访问计数为 1。首次读取就失败时，注册及独立评审门均返回 `E_ARCH_REQ_UNREADABLE`。核验成功且 PRD 未声明 `REQ-94` 时才发 `W_ARCH_SCOPE_UNRESOLVED`。
- **P3-1** 架构检查输出和码表旁的现行处理说明均使用「复核审批依据与行数上限」。表格的 `fix` 由范围外的 `drawing_codes.py` 提供，保留原投影以通过逐行一致性检查。**Propose** 在允许修改 `drawing_codes.py` 的一轮同步该 `fix` 并增加仅供展示历史收据的 `E_ARCH_RATCHET_OVERDUE` 说明。该码继续处于现行闭集之外。

## 验证

使用 Python 3.12.9，在仓库根目录执行。

```powershell
$env:PYTHONPATH = '.;src'
& $py -m unittest tests.test_arch_clock_shape tests.test_arch_register tests.test_review_record_gate tests.test_arch_v4_gates tests.test_arch_review tests.test_drawing_codes_have_fix -q
& $py -m codist.arch check arch/ARCH-0001.md
```

- 定向测试共 99 项，98 项通过。Windows 缺少创建目录符号链接的权限（WinError 1314），对应 1 项跳过。
- `arch check` 退出 2，唯一 error 仍是基线的 `E_ARCH_PRD_NOT_LATEST`。ARCH 钉 PRD rev33，已注册最新版为 rev34。
- 用 `arch_clock.check(Path('.'), revision)` 扫描真实源码。rev20 无错误，rev21 和 rev100 各有 8 条限期例外到期错误，四条永久例外在三个修订均通过。
- 改动文件的 `git --no-optional-locks diff --check` 通过。`arch_clock.py`、`arch_register.py`、`arch_schema.py` 分别为 121、477、489 行。
