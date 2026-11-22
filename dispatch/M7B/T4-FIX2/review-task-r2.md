# M7B T4-FIX2 r2 定向复审任务（r1 唯一残项 F6 闭环验证）

## 评审范围与强约束
- **纯静态审查**：不要调用任何 shell/文件工具，不要跑测试套件。
- **r1 结果**：r1（`dispatch/M7B/T4-FIX2/review/codex-r1.md`）已确认 F1、F2、Q1、F3、F4、F5、F7、F8、Q3 共 9 项闭环，Q2 按 `rejected-overengineering` 不计缺陷，仅余 **1 个 P1（F6）**：`drawing_prd.py:123` 未区分「未提供 `hash`」与「显式提供了非字符串/空字符串 `hash`（如 `7`）」。
- **本轮仅改了 `src/codist/drawing_prd.py`（L117-130）与 `tests/test_alignment_flow.py`（F6 回归段）**；其余 9 项对应代码一字未动。
- 请重点复核 F6 改动是否彻底闭环、无回归，并按规则给出最终计数与结论（新发现若存在须附可复现输入且只计 P2 advisory）。
- **结尾格式**：`P0=X P1=Y P2=Z P3=W` 与 `CONCLUSION: pass` / `CONCLUSION: fail`。

## 规模对照表（`arch check` 退出 0）
| 文件 | 改前 | 改后 | 上限 |
|---|---:|---:|---:|
| `src/codist/alignment.py` | 339 | 333 | 340 |
| `src/codist/impact_points.py` | 400 | 400 | 400 |
| `src/codist/arch_impact.py` | 1564 | 1565 | 1567 |
| `src/codist/closure.py` | 1438 | 1439 | 1440 |
| `src/codist/drawing_prd.py` | 357 | 364 | 400 |

## F6 最小修复说明
- `src/codist/drawing_prd.py` L120-130：用 `has_hash = "hash" in pin` 区分「未提供 `hash`」与「显式提供 `hash`」；一旦 `"hash" in pin` 且值不是非空字符串（含整数 `7`、空串 `""`、`None` 等），直接 `return None`（无论 `pin["rev"] < curr_rev` 或 `== curr_rev`）。
- 未提供 `prd`（`pin is None`）仍保留既有 `max(reg_prd)` 回退。
- `tests/test_alignment_flow.py::test_r4_f6_prior_drawing_without_pin_does_not_skip_to_older_rev` 新增针对 `{"id": "PRD-0001", "rev": 1, "hash": 7}`、`hash: ""`、`hash: None` 与异 ID pin 的拒证断言，同时保留无 `prd` 回退选 rev2 的断言。

## 1. `src/codist/drawing_prd.py`（L88-146）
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
120:                 has_hash = "hash" in pin
121:                 pin_hash = pin.get("hash")
122:                 if has_hash and not (is_str(pin_hash) and pin_hash.strip()):
123:                     return None
124:                 if pin["rev"] < curr_rev:
125:                     prev_rev = int(pin["rev"])
126:                     reg_hash = reg_prd.get(prev_rev)
127:                     if reg_hash is not None and has_hash and pin_hash != reg_hash:
128:                         return None
129:                     expected_hash = reg_hash or (pin_hash if has_hash else None)
130:     if prev_rev is None:
131:         if not reg_prd:
132:             return None
133:         prev_rev = max(reg_prd)
134:         expected_hash = reg_prd[prev_rev]
135:     if not expected_hash:
136:         return None
137:     path = Path(artifact_dir) / f"{prd_id}.rev{prev_rev}.json"
138:     try:
139:         data = json.loads(path.read_text(encoding="utf-8"))
140:     except (OSError, UnicodeDecodeError, json.JSONDecodeError):
141:         return None
142:     machine = data.get("machine") if isinstance(data, dict) else None
143:     if not is_dict(machine) or machine.get("prd_id") != prd_id or machine.get("revision") != prev_rev:
144:         return None
145:     return machine if prd_hash(machine) == expected_hash else None
146: 
```

## 2. `tests/test_alignment_flow.py`（F6 回归段 L1810-1850）
```python
1810:             env = _seed_two_pair_repo(root, unclaimed_change=False)
1811:             p3 = copy.deepcopy(env["p1"])
1812:             p3["revision"] = 3
1813:             h3 = _register_prd(root, p3)
1814:             a6 = copy.deepcopy(env["a5"])
1815:             a6["revision"] = 6
1816:             a6["prd"] = {"id": "PRD-0001", "rev": 3, "hash": h3}
1817:             inst_a6 = support.append_arch(root, a6)
1818:             pin_a6 = {"arch_id": "ARCH-0001", "revision": 6, "hash": inst_a6["digest"]}
1819:             cand_r3 = _add_task_to_drawing(
1820:                 env["d1"], p3, pin_a6,
1821:                 task_id="T02", kind="align", req_refs=["REQ-01"], ac_refs=["AC-01"],
1822:                 ac_cmd="{python} -m unittest tests.test_alpha_v1.AlphaV1.test_ok", test_file="tests/test_alpha_v1.py",
1823:                 module="alpha", symbol="run_v3", retires=[{"kind": "additive_only"}], t1_ac_refs=["AC-04"],
1824:             )
1825:             cand_r3["revision"] = 3
1826:             cand_r3 = _resign(cand_r3)
1827:             base_ev = support.events(root)
1828:             # 1) rev2 已注册但 payload 无 prd pin → 走注册 PRD 回退选中 rev2（实质不同于 rev3），拒绝 additive_only
1829:             ev_no_pin = [*base_ev, {"seq": 99, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2}}]
1830:             prev_fb = drawing_prd.previous_prd_block(cand_r3, p3, ev_no_pin, root / "prd")
1831:             self.assertIsNotNone(prev_fb)
1832:             self.assertEqual(prev_fb["revision"], 2)
1833:             f_no_pin: list[dict[str, str]] = []
1834:             drawing_prd.check_align_tasks(cand_r3, p3, ev_no_pin, root / "prd", f_no_pin)
1835:             self.assertIn("E_ALIGN_RETIRE_REQUIRED", _codes(f_no_pin))
1836:             # 2) rev2 的 prd pin 畸形/异 ID/显式提供非法 hash（如整数 7、空串、None）→ 直接拒绝（返回 None），不得跳过 rev2 选 rev1
1837:             for bad_prd in ({"id": "PRD-OTHER", "rev": 1}, {"id": "PRD-0001", "rev": 1, "hash": 7}, {"id": "PRD-0001", "rev": 1, "hash": ""}, {"id": "PRD-0001", "rev": 1, "hash": None}):
1838:                 ev_bad_pin = [*base_ev, {"seq": 99, "type": "drawing.validated", "payload": {"drawing_id": "DRW-0001", "revision": 2, "prd": bad_prd}}]
1839:                 self.assertIsNone(drawing_prd.previous_prd_block(cand_r3, p3, ev_bad_pin, root / "prd"), bad_prd)
1840:                 f_bad_pin: list[dict[str, str]] = []
1841:                 drawing_prd.check_align_tasks(cand_r3, p3, ev_bad_pin, root / "prd", f_bad_pin)
1842:                 self.assertIn("E_ALIGN_RETIRE_REQUIRED", _codes(f_bad_pin), bad_prd)
1843: 
1844: 
1845: if __name__ == "__main__":  # pragma: no cover
1846:     unittest.main()
```
