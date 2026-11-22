# M7B T4-FIX2 r1 定向复审任务（有界静态审查）

## 评审范围与强约束
- **纯静态审查**：不要调用任何 shell/文件工具，不要跑测试套件（所有改动代码已完整内联）。
- **只判定以下 11 项（源自 `dispatch/M7B/T4-FIX1/review/codex-r4.md`）是否闭环及本次改动是否引入回归**。
- **Q2 明确不采纳（`rejected-overengineering`）**：操作员派工单第 2 节已正式裁定 `arch_impact.py:1296-1297,1337` 不做优化（账本 ~300 事件、毫秒级、零实测延迟、改动核心加载路径风险大于收益，已留 owner/到期复评）。请勿因 Q2 判 fail。
- **新发现规则**：若在 10 项修复之外发现新问题，必须附**可复现输入（夹具/调用序列）**，且只计入 **P2 advisory**，不阻断本轮。
- **结尾格式**：`P0=X P1=Y P2=Z P3=W` 与 `CONCLUSION: pass` / `CONCLUSION: fail`（pass 判据：`P0=0` 且 10 项 `P1=0`）。

## 规模对照表（`arch check` 退出 0）
| 文件 | 改前 | 改后 | 上限 |
|---|---:|---:|---:|
| `src/codist/alignment.py` | 339 | 333 | 340 |
| `src/codist/impact_points.py` | 400 | 400 | 400 |
| `src/codist/arch_impact.py` | 1564 | 1565 | 1567 |
| `src/codist/closure.py` | 1438 | 1439 | 1440 |
| `src/codist/drawing_prd.py` | 357 | 360 | 400 |

## 11 项处置与回归用例映射（134 项定向测试全绿）
- **F1** (`alignment.py`): `_task_retire_targets` 仅解析 `pmap` 内模块；表外模块标 `unresolved` 不合成 `src/codist/{m}.py`，且阻止单模块回退；旧文档具体文件单独入 `files`。回归：`test_r4_f1_f2_q1_f5_retire_target_precision`（覆盖 `ghost#run` 拒 vs `deliverables=[custom/worker_mod.py]` 放行）。
- **F2** (`alignment.py`): `_path_matches_target` 删除无 `.` 猜目录，非 `/` 结尾只精确匹配 `p == tp`。回归：`test_r4_f1_f2_q1_f5_retire_target_precision`（`bin/worker` 拒 `bin/worker/unused`、接受 `bin/worker`）。
- **Q1** (`alignment.py`): 显式目录前缀 `tp.endswith('/')` 改为 `p == tp[:-1] or p.startswith(tp)`。回归：`test_r4_f1_f2_q1_f5_retire_target_precision`（`src/codist/pkg/` 接受 `src/codist/pkg` 与 `src/codist/pkg/old.py`，拒 `src/codist/pkg2/old.py`）。
- **F3** (`alignment.py` + `impact_points.py` + `arch_impact.py`): `has_new_align_work` 核对普通任务撤出的 `drop_r`/`drop_a` 均被候选 `align` 承接，或由经账本哈希核验的 `prd_block` 证明条款已删、已从 `block` 移除且有合格新增/变更 `align` 对旧目标声明退役谓词。回归：`test_r4_f3_non_align_shrink_requires_takeover_or_verified_retire`（撤仍有效 `AC-04` 无论删不删 scope 均拒；移交 `AC-01` 放行；PRD rev3 真删 `AC-04`+针对 `run` 退役放行、只写 `additive_only` 拒）。
- **F4** (`alignment.py`): `pending` 遍历 `revs_seq` 时先构造本版完整 align 表 `cur_sub`，对比 `prev_sub` 更新 `changed_at`，再整体令 `prev_sub = cur_sub`，剔除消失或非 align 的 ID。回归：`test_r4_f4_f7_f8_recreated_align_mixed_cone_and_bool_exit`（rev2→受理→rev3 消失或转 build→rev4 原样重建拒；rev4 后重新受理放行）。
- **F5** (`alignment.py`): `_task_retire_targets` + `_retire_matches_target` 绑定旧侧具体 `symbol`/`literal`/`file` 目标，同文件无关名不得清账。回归：`test_r4_f1_f2_q1_f5_retire_target_precision`（`beta.py` 上 `never_existed`/`NEVER_EXISTED` 拒，`old_b` 放行；旧侧 `absent_file` 拒无关符号、接受 `absent_file`）。
- **F6** (`drawing_prd.py`): `previous_prd_block` 先不过滤 pin 选最近前图，再对该图判 pin/回退/拒证。回归：`test_r4_f6_prior_drawing_without_pin_does_not_skip_to_older_rev`（rev2 无 pin 走回退选 PRD rev2 拒 `additive_only`；rev2 畸形/异 ID pin 返回 `None` 拒 `additive_only`）。
- **F7** (`alignment.py`): `rem_m = (cone_m - al_m) | (cone_m & rm_m)`，无归属模块不随最后一张图清零。回归：`test_r4_f4_f7_f8_recreated_align_mixed_cone_and_bool_exit`（混合锥仅 `alpha` 图对齐后仍留 `beta` 且 `is_cleared=False`）。
- **F8** (`closure.py`): `_ac_passed` 用非布尔整数检查 `actual_exit`/`expect_exit`。回归：`test_r4_f4_f7_f8_recreated_align_mixed_cone_and_bool_exit`（command 与 cases 均拒 `False`/`True`，放行 `0`）。
- **Q3** (`tests/test_alignment_flow.py`): L1602-1608 带实质新增 align `T03`，仅改 `revision` 成对断言拒/放行。回归：`test_r3_p1_and_p2_full_regression`。
- **Q2** (`arch_impact.py`): `rejected-overengineering`（派工单第 2 节裁定，本轮不做）。

## 1. `src/codist/alignment.py`（L37-115 & L155-204）
```python
37: def _non_align_edit_ok(old_t: Mapping[str, Any], new_t: Mapping[str, Any]) -> bool:
38:     (or_, oa), (nr, na) = _task_refs(old_t), _task_refs(new_t)
39:     ot, nt = (t.get("traces") if isinstance(t.get("traces"), Mapping) else {} for t in (old_t, new_t))
40:     return canonical_bytes({k: v for k, v in old_t.items() if k != "traces"}) == canonical_bytes({k: v for k, v in new_t.items() if k != "traces"}) and nr <= or_ and na <= oa and canonical_bytes({k: v for k, v in ot.items() if k not in ("prd", "req_refs", "ac_refs")}) == canonical_bytes({k: v for k, v in nt.items() if k not in ("prd", "req_refs", "ac_refs")})
41: 
42: def has_new_align_work(block: Mapping[str, Any] | None, prior_block: Mapping[str, Any] | None, *, is_existing: bool = False, drawing_id: str | None = None, prd_block: Mapping[str, Any] | None = None) -> bool:
43:     """校验 ``--reason align`` 必绑定同一已注册图当前注册头、为合法后继版本、引入实质 align 变更且不夹带普通任务增删改或无承接撤认领。"""
44:     if not (is_existing and isinstance(block, Mapping) and isinstance(prior_block, Mapping)):
45:         return False
46:     bid, pid, brev, prev = block.get("drawing_id"), prior_block.get("drawing_id"), block.get("revision"), prior_block.get("revision")
47:     if not (isinstance(bid, str) and bid and bid == pid and (drawing_id is None or bid == drawing_id) and _is_rev(prev) and _is_rev(brev) and int(brev) == int(prev) + 1):
48:         return False
49:     pt = {t["task_id"]: t for t in (prior_block.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)}
50:     ct = {t["task_id"]: t for t in (block.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)}
51:     new_aligns, drop_r, drop_a = [], set(), set()
52:     for ot, nt in ((pt.get(tid), ct.get(tid)) for tid in set(pt) | set(ct)):
53:         if nt is None or (ot is None and nt.get("kind") != "align") or (ot is not None and ot.get("kind") == "align" and nt.get("kind") != "align") or (ot is not None and ot.get("kind") != "align" and not _non_align_edit_ok(ot, nt)):
54:             return False
55:         if ot is None or (ot.get("kind") == "align" and _subst(ot) != _subst(nt)):
56:             new_aligns.append(nt)
57:         elif ot.get("kind") != "align":
58:             (or_, oa), (nr, na) = _task_refs(ot), _task_refs(nt)
59:             drop_r, drop_a = drop_r | (or_ - nr), drop_a | (oa - na)
60:     cand_a = [t for t in ct.values() if t.get("kind") == "align"]
61:     rem_r, rem_a = drop_r - (set().union(*(_task_refs(t)[0] for t in cand_a)) if cand_a else set()), drop_a - (set().union(*(_task_refs(t)[1] for t in cand_a)) if cand_a else set())
62:     if not new_aligns or not (rem_r or rem_a):
63:         return bool(new_aligns)
64:     bp = block.get("prd") if isinstance(block.get("prd"), Mapping) else None
65:     if not isinstance(prd_block, Mapping) or (bp is not None and (prd_block.get("prd_id") != bp.get("id") or prd_block.get("revision") != bp.get("rev"))):
66:         return False
67:     vr, va = {r["req_id"] for r in (prd_block.get("requirements") or ()) if isinstance(r, Mapping) and isinstance(r.get("req_id"), str)}, {a["ac_id"] for a in (prd_block.get("acceptance") or ()) if isinstance(a, Mapping) and isinstance(a.get("ac_id"), str)}
68:     doc_r, doc_a, ret_ok = *_drawing_refs(block), [t for t in new_aligns if not validate_retires(t)]
69:     return not ((rem_r & (vr | doc_r)) or (rem_a & (va | doc_a))) and all(any(_task_retires_target(t, _pdoc_retire_targets(prior_block, {r}, set())) for t in ret_ok) for r in rem_r) and all(any(_task_retires_target(t, _pdoc_retire_targets(prior_block, set(), {a})) for t in ret_ok) for a in rem_a)
70: 
71: def align_claimed_acs(block: Mapping[str, Any] | None) -> set[str]:
72:     return {a for t in (block.get("tasks") or ()) if isinstance(t, Mapping) and t.get("kind") == "align" and isinstance(tr := t.get("traces"), Mapping) for a in (tr.get("ac_refs") or ()) if isinstance(a, str) and a.strip()} if isinstance(block, Mapping) else set()
73: def is_existing_drawing(drawing_id: Any, events: Iterable[Mapping[str, Any]] | None) -> bool:
74:     return bool(isinstance(drawing_id, str) and drawing_id and any(isinstance(ev, Mapping) and ev.get("type") == "drawing.validated" and isinstance(p := ev.get("payload"), Mapping) and p.get("drawing_id") == drawing_id for ev in (events or ())))
75: def drawing_cross_targets(block: Mapping[str, Any] | None) -> tuple[set[str], set[str]]:
76:     if not isinstance(block, Mapping):
77:         return set(), set()
78:     sid, arch = (block.get("drawing_id") if isinstance(block.get("drawing_id"), str) else None), (block.get("architecture") if isinstance(block.get("architecture"), Mapping) else {})
79:     ref_d = {tid for ep in (arch.get("entrypoints") or ()) if isinstance(ep, Mapping) and isinstance(ref := ep.get("ref"), Mapping) and isinstance(tid := ref.get("drawing_id"), str) and tid and tid != sid}
80:     deps = [p for t in (block.get("tasks") or ()) if isinstance(t, Mapping) for d in (t.get("depends_on") or ()) if (p := drawing_schema.dependency_ref(d)) is not None and p[0] is not None and p[0] != sid]
81:     return ref_d | {p[0] for p in deps}, {f"{p[0]}/{p[1]}" for p in deps}
82: 
83: def _doc_modules(doc: Mapping[str, Any] | None) -> set[str] | None:
84:     return {m["id"] for m in mods if isinstance(m, Mapping) and isinstance(m.get("id"), str) and m["id"]} if isinstance(doc, Mapping) and isinstance(arch := doc.get("architecture"), Mapping) and isinstance(mods := arch.get("modules"), list) else None
85: def _mod_path_map(doc: Mapping[str, Any] | None) -> dict[str, set[str]]:
86:     mods = doc["architecture"].get("modules") if isinstance(doc, Mapping) and isinstance(doc.get("architecture"), Mapping) else ()
87:     out: dict[str, set[str]] = {}
88:     for m in (m for m in (mods or ()) if isinstance(m, Mapping) and isinstance(m.get("id"), str) and m["id"].strip()):
89:         mid, pp = m["id"].strip(), m.get("path_prefix")
90:         out.setdefault(mid, set()).update({f"src/codist/{mid}.py"} if pp is None else ({pp} if (is_safe_rel_path(pp) or (isinstance(pp, str) and pp.endswith("/") and is_safe_rel_path(pp[:-1]))) else ()))
91:     return out
92: def _task_retire_targets(task: Mapping[str, Any], pmap: Mapping[str, set[str]]) -> tuple[set[tuple[str, str, str | None]], bool]:
93:     decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
94:     dls = [dl for dl in (task.get("deliverables") or ()) if isinstance(dl, Mapping)]
95:     spec = {("symbol", p, s) if it.get("kind") == "absent_symbol" and isinstance(s := it.get("symbol"), str) and s else (("literal", p, l) if it.get("kind") == "absent_literal" and isinstance(l := it.get("literal"), str) and l else ("file", p, None)) for it in (decl.get("retires") if isinstance(decl.get("retires"), list) else ()) if isinstance(it, Mapping) and is_safe_rel_path(p := it.get("path")) and ((it.get("kind") == "absent_symbol" and isinstance(it.get("symbol"), str) and it["symbol"]) or (it.get("kind") == "absent_literal" and isinstance(it.get("literal"), str) and it["literal"]) or it.get("kind") == "absent_file")}
96:     refs = [i for i in (decl.get("authority_of") or ()) if isinstance(i, str) and "#" in i] + [p["ref"] for dl in dls for p in (dl.get("produces") or ()) if isinstance(p, Mapping) and isinstance(p.get("ref"), str) and "#" in p["ref"]]
97:     spec |= {("symbol", tp, sym) if sym else ("any", tp, None) for mod, sym in (r.split("#", 1) for r in refs) if mod in pmap for tp in pmap[mod]}
98:     files = {("any", p, None) for p in (*(dl.get("name") for dl in dls), *(x.get("path") if isinstance(x, Mapping) else x for k in ("created", "modified") for x in (decl.get(k) or ()))) if is_safe_rel_path(p)}
99:     return (spec or files), any(r.split("#", 1)[0] not in pmap for r in refs)
100: def _pdoc_retire_targets(pdoc: Mapping[str, Any] | None, ref_r: set[str], ref_a: set[str]) -> set[tuple[str, str, str | None]]:
101:     pmap = _mod_path_map(pdoc) if isinstance(pdoc, Mapping) else {}
102:     res = [_task_retire_targets(t, pmap) for t in (pdoc.get("tasks") or ()) if isinstance(t, Mapping) and ((_task_refs(t)[0] & ref_r) or (_task_refs(t)[1] & ref_a))] if isinstance(pdoc, Mapping) else []
103:     tgts = set().union(*(t for t, _ in res)) if res else set()
104:     return tgts if tgts else ({("any", tp, None) for tp in next(iter(pmap.values()))} if len(pmap) == 1 and not any(u for _, u in res) else set())
105: def _path_matches_target(p: str, tp: str) -> bool:
106:     return (p == tp[:-1] or p.startswith(tp)) if tp.endswith("/") else (p == tp)
107: def _retire_matches_target(item: Mapping[str, Any], tgt: tuple[str, str, str | None]) -> bool:
108:     k, p, (tk, tp, tv) = item.get("kind"), item.get("path"), tgt
109:     return isinstance(p, str) and _path_matches_target(p, tp) and (k == "absent_file" or (tk == "any" and k in ("absent_symbol", "absent_literal")) or (tk == "symbol" and k == "absent_symbol" and item.get("symbol") == tv) or (tk == "literal" and k == "absent_literal" and item.get("literal") == tv))
110: def _task_retires_target(task: Mapping[str, Any], targets: set[tuple[str, str, str | None]]) -> bool:
111:     decl = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
112:     return bool(targets) and any(isinstance(i, Mapping) and any(_retire_matches_target(i, tgt) for tgt in targets) for i in (decl.get("retires") if isinstance(decl.get("retires"), list) else ()))
113: def _changed_drawing_refs(block: Mapping[str, Any], prior_block: Mapping[str, Any]) -> tuple[set[str], set[str]]:
114:     (cr, ca), (pr, pa) = _drawing_refs(block), _drawing_refs(prior_block)
115:     pt, ct = ({t["task_id"]: t for t in (d.get("tasks") or ()) if isinstance(t, Mapping) and isinstance(t.get("task_id"), str)} for d in (prior_block, block))
...
155:             rdoc = doc if rev_k == doc.get("revision") else rev_docs.get((did, rev_k))
156:             if not isinstance(rdoc, Mapping):
157:                 missing_hist = True
158:                 continue
159:             cur_sub = {t["task_id"]: _subst(t) for t in (rdoc.get("tasks") or ()) if isinstance(t, Mapping) and t.get("kind") == "align" and isinstance(t.get("task_id"), str)}
160:             for tid, s in cur_sub.items():
161:                 if not (tid in base_t and base_t[tid].get("kind") != "align") and prev_sub.get(tid) != s:
162:                     changed_at[tid] = ord_k
163:             prev_sub = cur_sub
164:         if missing_hist and revs_seq:
165:             changed_at = {tid: revs_seq[-1][0] for tid in changed_at}
166:         align_tasks = [t for t in (doc.get("tasks") or ()) if isinstance(t, Mapping) and t.get("kind") == "align" and t.get("task_id") in changed_at]
167:         doc_r, doc_a = _drawing_refs(doc)
168:         if did in fo_d:
169:             pr, pa = _drawing_refs(pdoc) if isinstance(pdoc, Mapping) else (set(), set())
170:             need_r, need_a = (doc_r | pr) & fo_r, (doc_a | pa) & fo_a
171:             if (fo_r or fo_a) and not (need_r or need_a):
172:                 continue
173:         else:
174:             so_tids = {t.split("/", 1)[1] for t in so_t if t.startswith(f"{did}/")}
175:             so_ts = [t for src in (doc, pdoc) if isinstance(src, Mapping) for t in (src.get("tasks") or ()) if isinstance(t, Mapping) and t.get("task_id") in so_tids]
176:             if so_tids and not so_ts:
177:                 continue
178:             need_r, need_a = (set().union(*(_task_refs(t)[0] for t in so_ts)) if so_ts else set()), (set().union(*(_task_refs(t)[1] for t in so_ts)) if so_ts else set())
179:         del_tgts = _pdoc_retire_targets(pdoc, need_r - doc_r, need_a - doc_a) if ((need_r - doc_r) or (need_a - doc_a)) else set()
180:         rel = [t for t in align_tasks if (_task_refs(t)[0] & need_r) or (_task_refs(t)[1] & need_a) or (del_tgts and _task_retires_target(t, del_tgts))] if (need_r or need_a) else align_tasks
181:         acc = accepted.get(did, set())
182:         if not (rel and all(any(o >= changed_at[t["task_id"]] and (cone_seq is None or o > cone_seq) for o, at in acc if at == t["task_id"]) for t in rel)):
183:             continue
184:         miss_r, miss_a = need_r - set().union(*(_task_refs(t)[0] for t in rel)), need_a - set().union(*(_task_refs(t)[1] for t in rel))
185:         if not (miss_r or miss_a) or (not ((miss_r & doc_r) or (miss_a & doc_a)) and all(any(_task_retires_target(t, _pdoc_retire_targets(pdoc, {r}, set())) for t in rel) for r in miss_r) and all(any(_task_retires_target(t, _pdoc_retire_targets(pdoc, set(), {a})) for t in rel) for a in miss_a)):
186:             aligned_d.add(did)
187:     rem_d, rem_t = cone_d - aligned_d, {t for t in cone_t if t.split("/", 1)[0] not in aligned_d}
188:     al_m = set().union(*(m for d in aligned_d for m in (_doc_modules(docs.get(d)), _doc_modules(pdocs.get(d))) if m is not None)) if aligned_d else set()
189:     rem_pairs = [(_doc_modules(docs.get(d)), _doc_modules(pdocs.get(d)) if d in pinned_revs else set()) for d in rem_d]
190:     rem_m = set(cone_m) if ((rem_d or rem_t) and (not all(lm is not None and pm is not None for lm, pm in rem_pairs) or (not rem_d and rem_t))) else ((cone_m - al_m) | (cone_m & (set().union(*(lm | pm for lm, pm in rem_pairs if lm is not None and pm is not None)) if rem_pairs else set())))
191:     return {"drawings": sorted(rem_d), "tasks": sorted(rem_t), "modules": sorted(rem_m), "reqs": sorted(fo_r), "acs": sorted(fo_a), "aligned_drawings": sorted(cone_d & aligned_d)}
192: 
193: def is_cleared(cone: Mapping[str, Any], pend: Mapping[str, Any]) -> bool:
194:     return isinstance(cone, Mapping) and cone.get("status") == "complete" and not (pend.get("drawings") or ()) and not (pend.get("tasks") or ()) and not (pend.get("modules") or ())
195: def dispatch_conflicts(pend: Mapping[str, Any], *, drawing_id: str | None = None, task: str | None = None, modules: Iterable[str] | None = ()) -> list[str]:
196:     p_d, p_t, p_m = set(pend.get("drawings") or ()), set(pend.get("tasks") or ()), set(pend.get("modules") or ())
197:     if not (p_d or p_t or p_m):
198:         return []
199:     if drawing_id is None:
200:         return ["派工目标无法定位图纸，且存在待对齐集合（fail-closed）"]
201:     reasons = ([f"图纸 {drawing_id} 仍在待对齐集合中，请先完成 kind:align 任务"] if drawing_id in p_d else []) + ([f"任务 {task} 仍在待对齐集合中"] if (task is not None and task in p_t) else [])
202:     if modules is None:
203:         reasons.append(f"读不到 {drawing_id} 声明的模块集合，无法证明与待对齐模块无交集")
204:     elif touched := sorted(set(modules) & p_m):
```

## 2. `src/codist/drawing_prd.py`（L88-142）
```python
88: def previous_prd_block(
89:     block: Mapping[str, Any],
90:     prd_block: Mapping[str, Any],
91:     events: Iterable[Mapping[str, Any]] | None,
92:     artifact_dir: str | Path | None,
93: ) -> dict[str, Any] | None:
94:     """定位与 ``block`` 对比的上一版已注册 PRD 并核验其 ID、revision 与注册摘要（注册/收口共用）。"""
95:     prd_id, curr_rev = prd_block.get("prd_id"), prd_block.get("revision")
96:     if not is_str(prd_id) or not isinstance(curr_rev, int) or isinstance(curr_rev, bool) or curr_rev < 2 or artifact_dir is None:
97:         return None
98:     ev_list = list(events) if events is not None else []
99:     reg_prd: dict[int, str | None] = {}
100:     for ev in ev_list:
101:         if is_dict(ev) and ev.get("type") == "prd.registered" and is_dict(p := ev.get("payload")) and p.get("prd_id") == prd_id and isinstance(p.get("revision"), int) and not isinstance(p.get("revision"), bool) and p["revision"] < curr_rev:
102:             r = int(p["revision"])
103:             h = p.get("prd_hash") if is_str(p.get("prd_hash")) and p["prd_hash"] else None
104:             reg_prd[r] = h if h is not None else reg_prd.get(r)
105:     prev_rev: int | None = None
106:     expected_hash: str | None = None
107:     did, rev = block.get("drawing_id"), block.get("revision")
108:     if is_str(did) and isinstance(rev, int) and not isinstance(rev, bool) and rev >= 2:
109:         prior_evs = [
110:             (int(p["revision"]), idx, p.get("prd"))
111:             for idx, ev in enumerate(ev_list)
112:             if is_dict(ev) and ev.get("type") == "drawing.validated" and is_dict(p := ev.get("payload"))
113:             and p.get("drawing_id") == did and isinstance(p.get("revision"), int) and not isinstance(p.get("revision"), bool) and p["revision"] < rev
114:         ]
115:         if prior_evs:
116:             _drev, _idx, pin = max(prior_evs, key=lambda x: (x[0], x[1]))
117:             if pin is not None:
118:                 if not (is_dict(pin) and pin.get("id") == prd_id and isinstance(pin.get("rev"), int) and not isinstance(pin.get("rev"), bool) and 1 <= pin["rev"] <= curr_rev):
119:                     return None
120:                 if pin["rev"] < curr_rev:
121:                     prev_rev, pin_hash = int(pin["rev"]), pin.get("hash")
122:                     reg_hash = reg_prd.get(prev_rev)
123:                     if reg_hash is not None and is_str(pin_hash) and pin_hash != reg_hash:
124:                         return None
125:                     expected_hash = reg_hash or (pin_hash if is_str(pin_hash) and pin_hash else None)
126:     if prev_rev is None:
127:         if not reg_prd:
128:             return None
129:         prev_rev = max(reg_prd)
130:         expected_hash = reg_prd[prev_rev]
131:     if not expected_hash:
132:         return None
133:     path = Path(artifact_dir) / f"{prd_id}.rev{prev_rev}.json"
134:     try:
135:         data = json.loads(path.read_text(encoding="utf-8"))
136:     except (OSError, UnicodeDecodeError, json.JSONDecodeError):
137:         return None
138:     machine = data.get("machine") if isinstance(data, dict) else None
139:     if not is_dict(machine) or machine.get("prd_id") != prd_id or machine.get("revision") != prev_rev:
140:         return None
141:     return machine if prd_hash(machine) == expected_hash else None
142: 
```

## 3. `src/codist/closure.py`（L908-924）
```python
908: def _ac_passed(ac_node: Mapping[str, Any], res: Mapping[str, Any] | None, *, root: Path, milestone: str, today: date | None) -> bool:
909:     v = ac_node.get("verify") if isinstance(ac_node.get("verify"), Mapping) else {}
910:     kind = v.get("kind")
911:     if kind == "manual":
912:         return today is not None and checklist.manual_status(root, str(ac_node.get("ac_id") or ""), milestone, today=today) == "passed"
913:     if not isinstance(res, Mapping) or res.get("self_skipped"):
914:         return False
915:     exit_ok = lambda a, e: isinstance(a, int) and not isinstance(a, bool) and isinstance(e, int) and not isinstance(e, bool) and a == e
916:     if kind == "command":
917:         return exit_ok(res.get("actual_exit"), v.get("expect_exit")) and (v.get("expect_code") is None or res.get("actual_code") == v.get("expect_code"))
918:     if kind == "file":
919:         return res.get("actual") is True
920:     if kind == "cases" and not res.get("setup_failed"):
921:         cmap, cases = (res.get("cases") if isinstance(res.get("cases"), Mapping) else {}), (v.get("cases") if isinstance(v.get("cases"), list) else [])
922:         return bool(cases) and all(isinstance(c, Mapping) and isinstance(cid := c.get("id"), str) and isinstance(cr := cmap.get(cid), Mapping) and not cr.get("self_skipped") and exit_ok(cr.get("actual_exit"), c.get("expect_exit")) and (c.get("expect_code") is None or cr.get("actual_code") == c.get("expect_code")) for c in cases)
923:     return False
924: 
```

## 4. `src/codist/impact_points.py`（L343-390）
```python
343: def alignment_gate(
344:     decision: Mapping[str, Any], point: str, events: Iterable[Mapping[str, Any]] | None, *,
345:     modules: Iterable[str] | None = (), drawing_id: str | None = None, drawing_closed: bool = False,
346:     milestone: str | None = None, milestones: Iterable[str] | None = (), task: str | None = None,
347:     reason: str | None = None, task_kind: str | None = None, block: Mapping[str, Any] | None = None,
348:     prior_block: Mapping[str, Any] | None = None, cone_drawings: Mapping[str, Mapping[str, Any]] | None = None,
349:     pinned_drawings: Mapping[str, Mapping[str, Any]] | None = None, drawing_revs: Mapping[tuple[str, int], Mapping[str, Any]] | None = None, prd_block: Mapping[str, Any] | None = None, grant_lookup: Callable[..., dict[str, Any] | None] = grant_allows,
350: ) -> tuple[list[dict[str, str]], dict[str, Any] | None] | None:
351:     """M7B T4 对齐流局部隔离与收敛动作放行（纯领域判定，返回 None 表示沿用旧 @1 路径）。"""
352:     state, wanted = decision["state"], milestone_context(milestone, milestones)
353:     if state.get("bootstrap"):
354:         return None
355:     if is_converging_action(point, reason=reason, task_kind=task_kind):
356:         if point == "drawing_register" and not alignment.has_new_align_work(block, prior_block, is_existing=alignment.is_existing_drawing(drawing_id, events), drawing_id=drawing_id, prd_block=prd_block):
357:             return [mk_finding(CODE_ALIGN_REQUIRED, "/tasks", "drawing amend --reason align 须绑定同一已注册图当前注册头、引入实质 align 变更且不夹带普通任务增删改")], None
358:         return [], {"kind": "align", "impact": state["level"]}
359:     if cone_blocks := cone_block_findings(state, point):
360:         return cone_blocks + ([mk_finding(CODE_ALIGN_REQUIRED, f"/{point}", "影响面 impact@2 校验未通过：常规 build/fix 一律冻结")] if point in ("drawing_register", "dispatch_request") else []), None
361:     rec, problems = (state.get("record") if isinstance(state.get("record"), Mapping) else {}), (state.get("problems") or ())
362:     if state.get("v2_blocked") or (point in ("drawing_register", "dispatch_request") and (state.get("missing") or problems)):
363:         detail = ((problems or state.get("findings") or [{}])[0]).get("message") or f"缺少合规 {SCHEMA_V2} 记录"
364:         msg = f"必须先落合规 {SCHEMA_V2} 记录（通道与 grant 均不可放行）：{detail}" if state.get("v2_blocked") else detail
365:         hold = [mk_finding("E_IMPACT_HOLD", f"/{point}", msg)]
366:         return hold + ([mk_finding(CODE_ALIGN_REQUIRED, f"/{point}", "影响面记录缺失或不合规：常规 build/fix 一律冻结")] if point in ("drawing_register", "dispatch_request") else []), None
367:     if rec.get("schema") != SCHEMA_V2:
368:         return None
369:     cone = rec.get("cone") if isinstance(rec.get("cone"), Mapping) else {}
370:     if cone.get("status") != "complete":
371:         if point in ("drawing_register", "dispatch_request"):
372:             msg = f"冲击锥状态为 {cone.get('status')!r}（非 complete）：常规 build/fix 一律冻结"
373:             return [mk_finding("E_IMPACT_HOLD", f"/{point}", msg), mk_finding(CODE_ALIGN_REQUIRED, f"/{point}", msg)], None
374:         return None
375:     pend = alignment.pending(cone, events, cone_drawings or {}, pinned_drawings=pinned_drawings, drawing_revs=drawing_revs)
376:     grant = grant_lookup(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=wanted)
377:     if channel_available(decision, "②"):
378:         return [], gate_of(decision, point, True, grant=grant, drawing_closed=drawing_closed, wanted=wanted)
379:     if point == "milestone_close":
380:         return ([], {"kind": "align", "impact": state["level"]}) if (state["level"] != "major" and alignment.is_cleared(cone, pend)) else None
381:     if point not in ("dispatch_request", "drawing_register"):
382:         return None
383:     if point == "drawing_register" and drawing_closed:
384:         return [], {"kind": "closed", "impact": state["level"]}
385:     pol = ([mk_finding(CODE_ALIGN_REQUIRED, "/dispatch_request", "；".join(rs))] if (rs := alignment.dispatch_conflicts(pend, drawing_id=drawing_id, task=task, modules=modules)) else []) if point == "dispatch_request" else alignment.check_drawing_policy(block, cone, pend, reason=reason, is_existing=alignment.is_existing_drawing(drawing_id, events), drawing_id=drawing_id, modules=modules, prior_block=prior_block, prd_block=prd_block)
386:     if not pol:
387:         return None if state["level"] == "major" else ([], (gate_of(decision, point, True, grant=grant, drawing_closed=drawing_closed, wanted=wanted) if grant is not None else {"kind": "impact", "impact": state["level"]}))
388:     why = point_hold(decision, point, modules=modules, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=wanted, task=task, grant_lookup=grant_lookup)
389:     return ([mk_finding("E_IMPACT_HOLD", f"/{point}", why)] if why else []) + pol, None
390: 
```

## 5. `src/codist/arch_impact.py`（L18-23 & L1327-1342）
```python
18: from . import alignment as _alignment, arch_snapshot, impact_cone
19: from .arch_schema import content_digest, parse as parse_arch
20: from .canonical import content_hash, prd_hash, sha256_hex
21: from .drawing_parse import parse_document as parse_drawing
22: from .drawing_schema import drawing_hash
23: from .impact_points import (
...
1327:     align_mods = () if modules is _UNSET else modules
1328:     if point == "dispatch_request":
1329:         reg_doc = _registered_drawing_doc(root, events, drawing_id) if drawing_id else None
1330:         task_kind = _registered_task_kind(reg_doc, drawing_id, task)
1331:         if modules is _UNSET:
1332:             align_mods = sorted(reg_m) if (reg_m := _alignment._doc_modules(reg_doc)) is not None else None
1333:     elif point == "drawing_register" and modules is _UNSET:
1334:         align_mods = sorted(blk_m) if (blk_m := _alignment._doc_modules(block)) is not None else None
1335:     prior_max = None if reason == "align" else (int(block["revision"]) - 1 if isinstance(block, Mapping) and _is_int(block.get("revision")) else None)
1336:     prior_doc = _registered_drawing_doc(root, events, drawing_id, max_rev=prior_max) if (point == "drawing_register" and drawing_id) else None
1337:     curr_prd = m if (point == "drawing_register" and reason == "align" and (eh := prd_hash_of(events, decision["pair"]["prd_rev"], decision["pair"]["prd_id"])) and (m := _prd_machine_from_artifact(root, decision["pair"]["prd_id"], decision["pair"]["prd_rev"])) is not None and m.get("prd_id") == decision["pair"]["prd_id"] and m.get("revision") == decision["pair"]["prd_rev"] and prd_hash(m) == eh) else None
1338:     latest_docs, pinned_docs, rev_docs = _cone_drawing_docs(root, events, decision["state"])
1339:     if (aligned := _alignment_gate(decision, point, events, modules=align_mods, drawing_id=drawing_id, drawing_closed=drawing_closed, milestone=milestone, milestones=wanted, task=task, reason=reason, task_kind=task_kind, block=block, prior_block=prior_doc, cone_drawings=latest_docs, pinned_drawings=pinned_docs, drawing_revs=rev_docs, prd_block=curr_prd, grant_lookup=grant_allows)) is not None:
1340:         a_hold, a_gate = aligned
1341:         grant = grant_allows(decision["grants"], task=task, drawing_id=drawing_id, milestone=milestone, milestones=wanted) if not a_hold else None
1342:         return {"hold": a_hold + (list(decision["grant_findings"]) if a_hold and point != "milestone_confirm" and not _cone_block_findings(decision["state"], point) and not decision["state"].get("v2_blocked") else []), "gate": a_gate, "grant": grant, "level": decision["state"]["level"], "milestones": wanted}
```

## 6. `tests/test_alignment_flow.py`（Q3 改动段 L1602-1609）
```python
1602:             # P1-4b / Q3: 同一候选带实质新增 align（T03），仅改 revision，成对断言「当前头 revision=2 拒 / 当前头+1 revision=3 放行」
1603:             cand_same_rev = copy.deepcopy(cand_d1)
1604:             cand_same_rev["tasks"].append({**copy.deepcopy(cand_d1["tasks"][1]), "task_id": "T03"})
1605:             cand_next_rev = copy.deepcopy(cand_same_rev)
1606:             cand_next_rev["revision"] = 3
1607:             self.assertIn("E_ALIGNMENT_REQUIRED", _codes(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=_resign(cand_same_rev), now=NOW)))
1608:             self.assertEqual(arch_impact.check_hold(root, "drawing_register", events=ev, drawing_id="DRW-0001", modules=["alpha"], reason="align", block=_resign(cand_next_rev), now=NOW), [])
1609:             # P1-6: 新图 DRW-0099 缺候选块 block=None 且存在 pending 图 → 拒
```
