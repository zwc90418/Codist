# PR #5 Drive Review 核验与修复记录

- PR：[zwc90418/Codist#5](https://github.com/zwc90418/Codist/pull/5)
- 分支：`sync/drive-review-skill-20261207` → `main`
- 报告绑定 head：`491b077471da7b1c3ae7433ac124d2cd0a51d770`
- 修复 head：`8ebd52038a0980a217103485f665c87c99730f42`
- 详细报告：[PR5_第1次审查_sync-drive-review-skill-20261207.md](https://docs.google.com/document/d/1tbQvfdBsP6IYQTpulRV7MyLM-C9EvA4Mk2FzfFEZwIE/edit)
- 原结论：P0=0、P1=1、P2=3、P3=1；原 head 不合并。

## 逐项处置

| Finding | 判定 | 修复与证据 |
|---|---|---|
| P1-1 顶层 `import yaml` 导致干净环境测试崩溃 | A 立即修 | 删除顶层第三方依赖；`load_dsh_secret()` 改为纯标准库、有边界解析 DSH `records.client-connection/browser-session.payload.secret`，保留原缺失记录/secret 错误文案。`python -X utf8 -B -S -m unittest -v test_watch`：9/9 通过；真实凭据形状解析得到 32 bytes，未输出密钥。 |
| P2-1 `resolve_gws` 拒绝 POSIX 无扩展名可执行文件 | A 顺手修 | Windows 保留 `.exe` 限制，POSIX 接受 `shutil.which` 返回值；新增离线反例。 |
| P2-2 `gws` 子进程无超时 | A 顺手修 | 新增 `gws_timeout_sec`（默认 60）；捕获 `TimeoutExpired` 返回退出码 4 与结构化错误，轮询可继续。 |
| P2-3 模板真实 Folder ID、状态文档本机盘符、无变化重复写 state | A 顺手修 | 模板 Folder ID 改为占位符；三处被点名状态记录改为 `<skill-export-dir>`；无变化分支只记日志、不覆写 `state.json`，新增回归测试。 |
| P3-1 错别字与 README 过时说明 | A 顺手修 | 改为“在 DSH 终端或会话里执行”；README 同步为“读取报告与 A/B/C 裁决”，并标明零第三方依赖。 |

## 验证

- `python -X utf8 -B -S -m unittest -v test_watch`：Ran 9 tests，OK。
- `python -X utf8 -B -S -c "import watch; ... load_dsh_secret()"`：真实凭据解析成功，仅输出字节长度。
- `python -X utf8 -B -S -m py_compile watch.py test_watch.py`：退出 0。
- `codist.rules check`：退出 0，规则块一致。
- `codist.ledger verify --full`：退出 0。
- `codist.plan --check`：退出 0，`docs/PROGRESS.md` 与派生结果一致。
- `git diff --check`：退出 0。
- `codist.portability check --paths-from run/pr5-portability-tools.txt`：`清理 0 处，冻结 0 处`。
- 全量 `codist.portability check --all` 仍被既有 `run/investigations/ch-full-suite.out` 非 UTF-8 输入阻断；状态文档历史行 4400/4555/4637 亦有既有路径命中。均不冒充本轮全绿，保留为治理债。

## 续推与合并门

- 本轮修复未暂停 DRW-0064/T01 最终证据收尾轮；PR #5 的合并门只阻断 PR #5。
- 原报告绑定 `491b0774`，修复后 head 已变为 `8ebd5203`，因此原报告不能作为新 head 的合并放行依据。等待绑定新 head 的复审/放行文档，期间继续本地计划。
- 操作员终点不变：T01 正式 accepted 并完成 GitHub 同步后停止，不派 T02。
