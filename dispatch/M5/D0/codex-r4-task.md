# 任务：PRD-0001 rev22 原子性结论（REQ-78，只读）

**只读：不改任何文件、不写账本、不 git。**

下面是 `checklist`/`prd_duplicates.atomicity_candidates` 从 PRD 机器块机械生成的 102 条候选。
候选只是信号，不是结论。请读 `prd/PRD-0001.md` 中对应 REQ 的 statement 与 acceptance，逐条给出：

- `req_id`：候选编号（逐字）；
- `conclusion`：`split`（应拆成多条 REQ）/ `merge`（应与另一条 REQ 合并）/ `keep`（保持一条）；
- `reason`：一句话，说明为什么；
- `split` 或 `merge` **必须**再给 `owner` 与 `due`（可复核的欠账：owner 写角色/人名，due 写里程碑 id 或日期）。

判定口径：

- `split`：一条 REQ 里含两个及以上可分别验收、可分别失败的义务，且拆开后各自能挂 AC；
- `merge`：与另一条 REQ 表达同一义务，保留会形成双权威；
- `keep`：多条义务共用一个不可分的验收面，拆开反而制造伪独立 AC。
- 不要因为「句子长」或「有并列连词」就机械 split；以能否分别验收为准。

候选清单：

- REQ-01｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-02｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-03｜signals=compound_sentence｜overlaps=-
- REQ-04｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-05｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-06｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-07｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-08｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-09｜signals=compound_sentence｜overlaps=-
- REQ-10｜signals=compound_sentence｜overlaps=-
- REQ-100｜signals=compound_sentence｜overlaps=-
- REQ-101｜signals=source_refs｜overlaps=-
- REQ-102｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-103｜signals=compound_sentence｜overlaps=-
- REQ-105｜signals=compound_sentence｜overlaps=-
- REQ-106｜signals=compound_sentence｜overlaps=-
- REQ-107｜signals=compound_sentence｜overlaps=-
- REQ-11｜signals=source_refs,acceptance,compound_sentence｜overlaps=-
- REQ-12｜signals=source_refs｜overlaps=-
- REQ-13｜signals=compound_sentence｜overlaps=-
- REQ-14｜signals=source_refs｜overlaps=-
- REQ-17｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-18｜signals=compound_sentence｜overlaps=-
- REQ-19｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-20｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-21｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-22｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-23｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-24｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-25｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-26｜signals=compound_sentence｜overlaps=-
- REQ-27｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-28｜signals=compound_sentence｜overlaps=-
- REQ-29｜signals=source_refs,acceptance,compound_sentence｜overlaps=-
- REQ-30｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-31｜signals=compound_sentence｜overlaps=-
- REQ-32｜signals=compound_sentence｜overlaps=-
- REQ-33｜signals=compound_sentence｜overlaps=-
- REQ-34｜signals=compound_sentence｜overlaps=-
- REQ-35｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-36｜signals=compound_sentence｜overlaps=-
- REQ-37｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-38｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-39｜signals=compound_sentence｜overlaps=-
- REQ-40｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-42｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-43｜signals=compound_sentence｜overlaps=-
- REQ-44｜signals=compound_sentence｜overlaps=-
- REQ-45｜signals=compound_sentence｜overlaps=-
- REQ-46｜signals=compound_sentence｜overlaps=-
- REQ-47｜signals=compound_sentence｜overlaps=-
- REQ-48｜signals=compound_sentence｜overlaps=-
- REQ-50｜signals=compound_sentence｜overlaps=-
- REQ-51｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-52｜signals=source_refs,compound_sentence,overlap｜overlaps=REQ-53
- REQ-53｜signals=source_refs,overlap｜overlaps=REQ-52
- REQ-54｜signals=compound_sentence｜overlaps=-
- REQ-55｜signals=compound_sentence｜overlaps=-
- REQ-56｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-57｜signals=compound_sentence｜overlaps=-
- REQ-58｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-59｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-60｜signals=compound_sentence｜overlaps=-
- REQ-61｜signals=source_refs,acceptance,compound_sentence｜overlaps=-
- REQ-62｜signals=compound_sentence｜overlaps=-
- REQ-63｜signals=compound_sentence｜overlaps=-
- REQ-64｜signals=compound_sentence｜overlaps=-
- REQ-65｜signals=compound_sentence｜overlaps=-
- REQ-66｜signals=compound_sentence｜overlaps=-
- REQ-67｜signals=compound_sentence｜overlaps=-
- REQ-68｜signals=compound_sentence｜overlaps=-
- REQ-69｜signals=compound_sentence｜overlaps=-
- REQ-70｜signals=compound_sentence｜overlaps=-
- REQ-71｜signals=compound_sentence｜overlaps=-
- REQ-72｜signals=compound_sentence｜overlaps=-
- REQ-73｜signals=compound_sentence｜overlaps=-
- REQ-74｜signals=compound_sentence｜overlaps=-
- REQ-75｜signals=compound_sentence｜overlaps=-
- REQ-76｜signals=compound_sentence｜overlaps=-
- REQ-77｜signals=compound_sentence｜overlaps=-
- REQ-78｜signals=compound_sentence｜overlaps=-
- REQ-79｜signals=compound_sentence｜overlaps=-
- REQ-80｜signals=compound_sentence｜overlaps=-
- REQ-81｜signals=compound_sentence｜overlaps=-
- REQ-82｜signals=compound_sentence｜overlaps=-
- REQ-83｜signals=compound_sentence｜overlaps=-
- REQ-84｜signals=compound_sentence｜overlaps=-
- REQ-85｜signals=compound_sentence｜overlaps=-
- REQ-86｜signals=compound_sentence｜overlaps=-
- REQ-87｜signals=compound_sentence｜overlaps=-
- REQ-88｜signals=compound_sentence｜overlaps=-
- REQ-89｜signals=compound_sentence｜overlaps=-
- REQ-90｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-91｜signals=source_refs,compound_sentence｜overlaps=-
- REQ-92｜signals=compound_sentence｜overlaps=-
- REQ-93｜signals=compound_sentence｜overlaps=-
- REQ-94｜signals=compound_sentence｜overlaps=-
- REQ-95｜signals=compound_sentence｜overlaps=-
- REQ-96｜signals=compound_sentence｜overlaps=-
- REQ-97｜signals=compound_sentence｜overlaps=-
- REQ-98｜signals=compound_sentence｜overlaps=-
- REQ-99｜signals=compound_sentence｜overlaps=-

## 输出

只输出一个 JSON 对象，不要围栏、不要解释：

```json
{"candidates": [{"req_id": "REQ-01", "conclusion": "split", "reason": "…", "owner": "supervisor", "due": "M6"}]}
```
