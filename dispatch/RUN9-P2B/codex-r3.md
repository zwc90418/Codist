**P0=0、P1=0、P2=0、P3=0（0/0/0/0）。r2 的唯一 P3 已关闭。**

- [c5 新注释](F:/codist/tests/test_review_model.py:185)准确：已注册 rev1 时，旧算法 target=2；修复后采用声明版本，target=1。
- c5 仍构造注册 rev1 与同内容工作稿，并断言 `target=1`、`previous=[]`、`baseline`、`revision_source=declared`、报告 `input.artifact.rev=1`，符合要求。
- 本次核查范围内未发现新问题。未提供 r2 文件快照，且未执行 Git，因此无法独立确认“除此 docstring 外无其他改动”。

未运行测试、修改文件或执行 Git；其余沿用 r2 已关闭结论。