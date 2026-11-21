**结论：无 P0/P1；有 1 项 P2，建议修改后提交。** 编码写法正确，问题在于把 RUN10B 的 **64 条**写成了所有图纸的固定报错数。

- **P2｜报错数量。** `skills/codist-drawing/SKILL.md:107` 写“编码写坏会报 64 条”。`src/codist/checklist.py:149` 按固定位置逐字比较 `q`，每个不匹配项各报一条 `E_CHECKLIST_MISSING`；只坏一项，就只因此报一条。建议原位改为：“八问的 `q` 按固定位置逐字比较；RUN10B 首轮因编码损坏报了 64 条 `E_CHECKLIST_MISSING`，遇到同类错误先查编码再改内容。”
- **编码规则。** `skills/codist-drawing/SKILL.md:105` 明确要求图纸使用 UTF-8 无 BOM。PowerShell 5.1 的默认 `>` / `Out-File` 写 UTF-16LE 带 BOM，不符合要求，但不会仅因 UTF-16LE 就把中文变成 `?`。`Set-Content -Encoding utf8` 在 7 中不加 BOM，在 5.1 中加 BOM；正文把该命令限定在 7，给 5.1 推荐 Python `write_text(..., encoding="utf-8")`，没有推荐带 BOM 的写法。**P3：**可把默认文件编码与写入链路中的 `?` 替换分开表述。([learn.microsoft.com](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_Character_Encoding?utm_source=openai))
- **位置与断言。** 新增恰好 3 行，位于 `skills/codist-drawing/SKILL.md:103` 的「当前 `@7` 必读判据」内；全片 168 行，未超 200，未复制码表、字段表或机器块。`tests/test_skills_inventory.py:139` 只给 C11 追加 `UTF-8`、`BOM`、`Set-Content` 三个教学词，原词项和 `assertIn` 均保留，断言没有放宽；C12 未改。
- **证据自洽。** `run/01` 可数出 65 个测试名、65 个 `ok`，末行 `OK`；`run/02` 的 doctor 清单记 drawing 为 168/200 行；`run/03` 记录 `contract_offenders=[]`、168/200 行、`has_bom=False`。我另行只读复算得到 168 行，文件头为 `2D 2D 2D`，不是 UTF-8 BOM。三份输出与收据、报告一致；退出码 0 来自收据，不是本次重跑结果。

本次没有运行测试套件，没有修改文件，也没有写账本。

**不建议督导按现状提交；将“64 条”明确限定为 RUN10B 首轮实例后，建议提交。**