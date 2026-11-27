# DRW-0038 首注册干跑记录

- 图纸：`DRW-0038` rev1（独立 repair 图，M9）
- 候选稿 drawing_hash：`b3576564750b007d8b71dcd868f6afa5bd7211363ec0dccce94b5b5e287d962d`
- 干跑命令：`{python} -m codist.drawing check drawings/DRW-0038.md --stage full --at 2026-11-28T02:47:00+08:00`
- 期望：`E_PLACEHOLDER_MISSING` 之外的发现为空（placeholder 由注册时写入 `reviews/DRW-0038.rev1.placeholder.json`）
- 写集：`src/codist/channel_adapter.py`、`tests/test_channel_adapter.py`
- 范围：`REQ-170` / `AC-196`（c1–c3 三条 case 在 C-03/C-04/C-05 逐条点名）
- 授权：`operator@2026-11-27:unattended-M9#DRW-0038-probe-contract`
