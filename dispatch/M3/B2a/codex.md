P0=0 / P1=0 / P2=0

1. `pending` 有 `task.blocked`→`blocked` 出口；`dead_ends()` 拒绝终态出边、未知端点，并将仅有自环视为无合法出口。  
2. `handle_failure()` 档 4 校验 8 码闭集和对象范围，档 1–3 均不产生 `blocked`。  
3. `check_dead_ends`/`check_ladder` 显式调用 `states()`、`ladder()`、`blocked_codes()`（及 `tiers()`）并传入模型校验器。  
4. 三组测试均有具体断言和坏表/坏模型注入，未见假绿或放宽；报告记录 `DRW-0011.candidate.md` strict `--stage list` 已 exit 0/pass（`--stage full` 仅因 `E_CONFIRMATION_MISSING` 为 exit 2）。  

未发现未处置 P0/P1