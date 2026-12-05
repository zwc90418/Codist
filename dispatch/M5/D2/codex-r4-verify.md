**本次定点复核：P0=0 / P1=0 / P2=0，可进入督导复核。** 仅针对第 4 轮指定三项。

- **P1 已修复**：[next.py:518](/F:/codist/src/codist/next.py:518) 与 [next_model.py:156](/F:/codist/src/codist/next_model.py:156) 均推荐 `codist.milestones confirm docs/MILESTONES.draft.md`。实际调用 `parse_document` 解析该草稿成功：`findings=[]`，得到 6 个里程碑。
- **P2 候选图纸身份已修复**：内存回放至 seq186，候选为 `DRW-0015 rev2`，真实干跑文件被识别，未报缺失；模拟缺失时，缺口正确指向 `dispatch/DRW-0015/dry-run.md`。
- **P2 认领短语绑定已修复**：在生成认领前注入 `cli:codist.next#check`，该探针未被基线吸收、未被通用 `check` 认领，最终返回 `E_DELIVERABLE_NO_REQ`。

相关 4 项定点测试全部通过。全程只读，未修改文件，未执行确认写入或 Git 暂存、提交。