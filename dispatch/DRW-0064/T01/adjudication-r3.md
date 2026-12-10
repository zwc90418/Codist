# DRW-0064/T01 rev3 环境阻塞裁决

## 结论

worker 在 C-01 前被 codex `workspace-write` 沙箱的仓外临时目录 ACL 阻断，零产品代码改动；这是既有 D7/B1/B9 的同一环境缺陷，不是 T01 代码失败。批准一次续派，使用临时 `custom-cli` 配置直接调用同一 codex CLI，但显式 `--sandbox danger-full-access`；不修改 T01 禁改的 `channel_adapter.py`，不改 AC-236 或 C-01–C-08。

## 证据

- `blocked.md` rev3 段与 `preflight-temp.out`：launcher TEMP 独占创建 `PermissionError(errno=13)`，仓内回退 `WinError 5`，`doctor._temp_check` 5 秒超时。
- `denylist.json`：`changes=[]`、`errors=[]`。
- `dispatch/M10/dispatch-channel-rule.md:62-89`：同类问题已实测，施工轮口径为 `danger-full-access`，评审仍 `read-only`。
- 临时配置已通过 `supervisor check-config`；真实 live probe 成功；同一路由在系统 TEMP 完成“创建文件→写入 ok→删除”，回执 `TEMP_WRITE_OK`、exit 0。

## 边界

- 仅临时改 `.codist/agents.json` 的 `worker.code` 首组为 `custom-cli`，argv 仍为 codex `gpt-6.2-sol/high`，显式 `danger-full-access`；评审组不变。
- custom-cli 缺少原生 codex 的终态回执校验，因此督导须额外核 worker 真实输出、退出码、写集与门禁；不得把 exit 0 单独当验收。
- T01 受理后恢复原生 worker 配置；常设化修复仍归 B9，另走图纸与评审。

## 后续

记录 terminal continue，归档唤醒包，重跑 preflight，由受管督导按 rev3 重派。仍须独立 astra @2 与督导复跑，P0/P1 未清零不得受理或开 T02。
