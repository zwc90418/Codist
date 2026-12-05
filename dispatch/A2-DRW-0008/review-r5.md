**P0：0；P1：0；P2：0。可以注册为 DRW-0008 rev5。**

| 项 | 结论 | 实测证据 |
|---|---|---|
| P1 收据 | 已关闭 | T01/C-02、T03/C-01 均指向[同一收据第 1 行](F:/codist/dispatch/A2-DRW-0008/run/11-r3-register.out:1)。命令末段逐字等于 `python -m unittest tests.test_arch_register`，整模块 11 项 `OK`，末行为 `[exit 0; expected 0]`。两处 `done_when.fail` 均已删除“尚未产生收据”条目。 |
| P2 交付物措辞 | 已关闭 | [T05/D-01 的 `shape`](F:/codist/drawings/DRW-0008.md:1070) 明写上下文注入是 `G-3 / M3` 目标、本稿未实现，且不得单凭交付物判定注入已验。 |
| 哈希绑定 | 一致 | 评审绑定的机器块 `drawing_hash` 重算前缀为 `8351a14b`，与[干跑记录](F:/codist/dispatch/DRW-0008/dry-run.md:67)一致，旧前缀已移除。整份 Markdown 的原始字节 SHA-256 前缀为 `a1a29774`。 |
| 连带改动 | 未发现 | 5 个任务的 18 项 `evidence` 均有对应收据，引用行均匹配任务和检查项。仅在内存中撤回指定修订，机器块哈希即恢复旧前缀 `86a7dfcd`。 |
| `--stage list` | 仅余预期占位门禁 | 本次实跑退出 `2`，唯一 finding 为 `E_PLACEHOLDER_MISSING`，由督导落评审记录关闭。 |

在仓库根目录用 PowerShell 复现：

```powershell
$env:PYTHONPATH = 'src'
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -B -m codist.drawing check drawings/DRW-0008.md --stage list
$LASTEXITCODE
```

最小修复面：无