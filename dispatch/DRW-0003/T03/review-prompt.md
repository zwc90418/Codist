# 独立只读评审：DRW-0003 / T03

你是独立评审者，只读。仓库根：`F:\codist`。不要改文件、不要跑写命令。

对象：`dispatch/DRW-0003/codes.md` 与 `dispatch/DRW-0003/T03/receipt.md`（T03，码面判定）。
合同：`drawings/DRW-0003.md` 的 T03。实现：`src/codist/closure.py` / `closure_model.py`（T02）。

请核对：
1. codes.md 列的六种拒绝情形，是否与 `closure.py` / `closure_model.py` 的实际码与出口码一致；
   有没有漏掉的拒绝路径或“未登记码”。
2. “本图不新增错误码”的结论是否成立；`E_MILESTONE_NOT_READY` 的一码两义是否被如实写出。
3. T03 是否真的没改 `drawing_codes.py` / `docs/DRAWING-CODES.md` / 测试（看 `git status` / `git diff`）。
4. 有没有把 T04 的冻结门写成“已实现”（它当时还没落地）；有没有把幂等成功写成错误。

输出 P0/P1/P2 + `文件:行` + 最后一句 **能收** 或 **不能收**。
