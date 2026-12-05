已完成 T03。图纸激活按 `(drawing_id, revision)` 幂等写入，仅督导可发起。代码派工缺少图纸版本或该版本未激活时，返回 `E_DRAWING_NOT_ACTIVE`，只记录 `dispatch.requested`，runner 调用 0 次。

C-01 按预期失败，C-02、AC-175 五例、W-14 和 298 项指定回归全部通过。命令、退出码与事件差异见 `dispatch/DRW-0021/T03/receipt.md:1`。

独立评审进程因 Windows 权限错误未能启动。额外形状测试发现既有正例表缺少 `dispatch.started` 和 `dispatch.deferred`，已在收据记录。

STATUS: done