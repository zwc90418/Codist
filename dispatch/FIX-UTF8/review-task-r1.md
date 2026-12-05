你是 FIX-UTF8 的独立只读评审。只读、不改文件、不写账本、不跑测试套件；
输出由 `codex -o` 保存到指定原文。

## 对象

`git diff HEAD -- skills/codist-drawing/SKILL.md tests/test_skills_inventory.py`，
以及 `dispatch/FIX-UTF8/report.md`、`receipt.md`、`run/01`–`03`。

## 背景

RUN10B 首轮 64 条 `E_CHECKLIST_MISSING` 是把 `属主` 写成 `??`、`错误码` 写成 `???`
的编码损坏；恢复 UTF-8 后 list=0。本轮在 drawing 片加硬规则，防止下一次再被编码坑主导。

## 必须回答

1. 新增 3 行是否准确：
   - 图纸必须 UTF-8 无 BOM；
   - PowerShell 5.1 默认 `>` / `Out-File` 会写坏中文；
   - PowerShell 7 的 `Set-Content -Encoding utf8` 与 5.1 同名选项的区别（5.1 会加 BOM）；
   - 八问 `q` 是中文逐字比较，编码坏会报 64 条 `E_CHECKLIST_MISSING`。
   有没有把“5.1 的 Set-Content 会加 BOM”说错，或建议了会加 BOM 的写法。
2. 是否放在「当前 `@7` 必读判据」内，是否仍 ≤200 行，是否没有复制码表/字段表/机器块。
3. C11 新增 `UTF-8` / `BOM` / `Set-Content` 是否只是锁定教学词，是否放宽了原断言；
   C12 是否未改。
4. `run/01`（65 项）、`run/02`（doctor）、`run/03`（contract offenders/行数/BOM）是否自洽。
5. 残余 P0/P1/P2/P3；P3 可只记录。明确说明没有跑测试套件、没有改文件。
6. 最后一句：是否建议督导提交。
