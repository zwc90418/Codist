STATUS: done

- S-01：出图片新增「当前 `@7` 必读判据」；五项对照链接权威契约，不必加载 flow。
- S-02：评审片新增「三轴是机器事实」；区分材料、形状、覆盖、放行依据。
- 新增 `test_c11_drawing_skill_carries_at7_criteria`、`test_c12_review_skill_teaches_machine_axes`。
- `run/` 退出码：01 doctor `0`、02 inventory `0`、03 tutorial `0`、04 worker `0`、05 契约探针 `0`。`py` 找不到解释器，改用已安装的 Python 3.12。
- `05-slice-contract.out`：drawing `lines=165/200`、review `lines=137/200`，两片 `_contract_offenders=[]`。
- 未证明：冷启动单片实跑、独立复审；worker 有 1 个子测试因符号链接不可用跳过。未跑 RUN10B，未写 Git，等督导复审。
