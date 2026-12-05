# M9-REVREC2：对**当前** `prd/PRD-0001.md`（rev40）重跑一次只读评审并落 `@2` 记录

上一轮的记录绑的是 rev42 的文件字节（`edf929fd…`），但按"已注册 rev39 + 1"把它重编号成 rev40 后
文件字节变了（`revision` 与版本记录行）。`@2` 记录的完整性就是那个字节绑定，**所以不能改记录里的 sha256**，
只能对当前字节重跑一次评审再落记录。

## 要做的事

1. **跑评审**（只读，不改文件）：
   ```powershell
   cd F:\codist; $env:PYTHONIOENCODING="utf-8"
   Get-Content dispatch/M9/REVIEW-PRD39/task-rev42.md -Raw -Encoding UTF8 |
     codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist `
       -o dispatch/M9/REVIEW-PRD39/astra-r5-rev40-final.md -
   ```
   （任务书里的对象编号是 rev42，但评审对象是**当前文件**；评审者读的是文件本身，编号差异在报告里说明即可。）
2. **落 `@2` 记录**：把你上一轮已经写好的 `reviews/PRD-0001.rev40.review.json` 里
   `input.artifact` 的 `sha256` / `bytes_len` / `rev` / `label` 与 `input.materials["prd/PRD-0001.md"]`
   **按当前文件字节重算**（`hashlib.sha256(open('prd/PRD-0001.md','rb').read())`），
   并把 `exits` 的第 5 轮 `r5` 追加进去（`file=…astra-r5-rev40-final.md`、`verdict/counts` 取 r5 的真实值）。
   `conclusion` 若 r5 是 pass 就保持 `pass`；若 r5 报了新的 P0/P1，**如实写 fail 并停手报我**。
3. **旧记录**：如果还留着 `reviews/PRD-0001.rev42.review.json`（我上一轮改名可能没成功），删掉它，
   只保留 `reviews/PRD-0001.rev40.review.json` 与 `reviews/PRD-0001.rev39.review.json`。

## 验收（贴真实输出）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.review check reviews/PRD-0001.rev40.review.json
py -X utf8 -c "import hashlib,json;d=json.load(open('reviews/PRD-0001.rev40.review.json',encoding='utf-8'));print(d['input']['artifact']['sha256']);print(hashlib.sha256(open('prd/PRD-0001.md','rb').read()).hexdigest())"
py -X utf8 -m codist.prd check prd/PRD-0001.md
```

- `review check` exit 0；
- 两个 sha256 **必须相同**；
- `prd check`：目标是 **只剩 `E_PRD_BASELINE_PIN`**（我随后重冻）+ 既有 109 条契约债 warn + 51 条 `E_AC_UNREACHABLE` warn；
  若有别的 block，全贴出来。

## 不许

改 `prd/`（一个字都不许）、`src/`、`ledger/`、`docs/`、`reqdiscuss/`、`arch/`、`drawings/`；
改评审结论；为了让 sha256 对上去改记录而不重跑评审。

产物：`dispatch/M9/REVREC2/{receipt.md, report.md, gates.log}`。
