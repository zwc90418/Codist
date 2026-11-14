结论：fail  
P0: 0 / P1: 0 / P2: 1 / P3: 0

r12 原问题已关闭。68 条既有探针符合预期，真实清单 31 条命令通过，27 份证据哈希一致。本轮未修改文件、写账本或运行测试套件。

## P0（阻断，必须修）

无。

## P1

无。

## P2

- [src/codist/doctor.py:603](F:/codist/src/codist/doctor.py:603)：未配对的反引号吞掉后续合法行内 span，误拒合法命令。

  单行复现：
  
  ````text
  A lone ` before ``{python} -m codist.sources check``
  ````

  按 CommonMark，前面的单反引号是普通文本，后面的双反引号构成合法代码 span；命令参数应为 `check`，真实 argparse 接受。

  实际 `_code_spans()` 将首个未配对反引号到行尾全部当作代码，提取出的参数变成 ``check````。内存注入 `check_skills()` 后报告 `SKILL_DRIFT`；移除前面的孤立反引号即通过。这会阻断符合 plain 单行命令契约的 skill，因此为 P2。

  修复：找不到等长闭合反引号时，将当前反引号串作为普通文本跳过，继续寻找后续合法 span；补充上述复现及单双反引号互换的回归检查。

## P3（记录，不阻断）

无。