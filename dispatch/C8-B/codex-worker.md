C8-B 已消除 7 条越层导入中的 5 条，允许清单也删去对应 5 行。`plan_model.fold` 已提取并通过离线测试。

第 6、7 条仍阻塞。隔离复现确认，新增 `drawing_inputs` 和 `plan_inputs` 会触发 `E_ARCH_MODULE_UNMAPPED` 和 `E_ARCH_LAYER_IMPORT_INPUT`。已在报告中提交 `propose(repair)`，请督导在 rev21 将这两个 IO 模块与源码同批验收。

`arch check` 前后均为 9 条 error、6 条 warning，新增 finding 为 0。定向测试 730 项，726 项通过，4 项失败均在迁移前复现。

决策、签名变化和证据索引见 [C8-B 报告](F:/codist/dispatch/C8-B/report.md:1)。