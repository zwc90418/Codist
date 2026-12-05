- **F1**
  - `severity`: resolved
  - `path`: [drawings/DRW-0015.md:814](F:/codist/drawings/DRW-0015.md:814)
  - `message`: `X-03` 已改为 `kind: manual` 且无 `run`；C-03 只证明四类事实的一致分支，不一致分支明确归 T01/D-01 实现、T01/D-02 的 `tests/test_next.py` 验证。
  - `summary`: run 绑定歧义已消除。

- **F2**
  - `severity`: P2（note）
  - `path`: [drawings/DRW-0015.md:2123](F:/codist/drawings/DRW-0015.md:2123)
  - `message`: 候选侧已由 T07/C-03 机器断言 `no_drawing_mapping=true`、文案、exact diff 与注册索引来源。记录侧缺声明拒收仍未实现，图纸已明确降为 X-05 manual 检查点，并由 D-07 承接下一施工轮；`must_not` 与 `done_when.fail` 仍保留该失败条件。X-02 内仍有“记录缺声明即拒收”的交叉描述，建议下一版把它收窄为候选侧事实。
  - `summary`: r1 的 P1 在本轮硬约束下可降为 note；当前不能宣称记录消费者已被机器证明。

若该要求必须在本轮保持机器断言，则应修改：

- [src/codist/impact.py](F:/codist/src/codist/impact.py:393) 的 `check()`，把候选侧 `no_drawing_mapping` 传入记录校验；
- [src/codist/impact_prd.py](F:/codist/src/codist/impact_prd.py:162) 的 `floor_findings()`，在空下限时仍检查记录声明并缺失即返回 `E_IMPACT_PRD_FLOOR`；必要时同步调整记录形状校验所在的 `src/codist/arch_impact.py`。

`conclusion`: **pass-with-notes**  
计数：**P0=0，P1=0，P2=1，P3=0**。