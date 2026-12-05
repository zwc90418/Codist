你是 FIX-UTF8 r2 的独立只读复审。只读、不改文件、不写账本、不跑测试套件；
输出由 `codex -o` 保存。

## 本轮只复审 r1 的 P2

r1 判 P2：`skills/codist-drawing/SKILL.md:107` 把“编码写坏会报 64 条”写成固定报错数。
要求改成“RUN10B 首轮因编码损坏报了 64 条”，并说明八问 `q` 按固定位置逐字比较。

## 对象

`git diff HEAD -- skills/codist-drawing/SKILL.md`（只应有第 107 行一行变化，且第 105/106
行、C11/C12 不变），`dispatch/FIX-UTF8/report-r2.md`、`receipt-r2.md`、`run/04`–`06`。
r1 原文 `dispatch/FIX-UTF8/codex-r1.md`。

## 必须回答

1. 第 107 行是否已把 64 条限定为 RUN10B 首轮实例，且“固定位置逐字比较”与
   `src/codist/checklist.py` 一致。
2. 是否只改了这一行；105/106 的编码规则、C11/C12、168 行、无 BOM、无内联契约是否都未变。
3. `run/04` 65 项、`run/05` 168 行、`run/06` offenders/BOM 是否自洽。
4. 是否还有 P0/P1/P2；P3 可只记录。
5. 明确说明没有跑测试套件、没有改文件。
6. 最后一句：是否建议督导提交。
