**R36 未收口。4 项目标通过 3 项，8 项冻结失败的名称和顺序逐行一致。** 文档套件共 38 项，8 个失败、1 个错误。

剩余错误出在计划首读夹具。它删除计划后启动新操作，却要求新操作返回旧计划的 `["M1"]`。独立验证确认，同一次操作在首次读出计划后即使文件被删除，仍能算出 `["M1"]`。ARCH 正常影响面为 `["core"]`，篡改后以 `E_REVIEW_RECORD_STALE` 阻断。夹具断言保留，待督导裁定。 [阻塞报告](/F:/codist/dispatch/DRW-0056/T02/blocked-r36.md)

`git diff --check -- src/codist tests` 通过。M6 的 66 项仍有 3 个发布权限失败，93 项关联回归仍有 15 个失败、3 个错误，与 R35 记录一致，需在支持硬链接和 junction 的 Windows 环境复跑。

测试文件只补了 `Mapping` 导入，未改任何断言。未改账本、图纸、ARCH 或 `reviews/`，未碰 0058/0059，未提交 Git。 [施工报告](/F:/codist/dispatch/DRW-0056/T02/report-r36.md)