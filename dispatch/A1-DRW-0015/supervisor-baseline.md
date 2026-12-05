# 督导：DRW-0015 rev3 已注册（seq276），三条基线要随注册事实更新

我已注册：`drawing check --stage full` = pass，账本 **seq276**，`drawing_hash=58b5ecee…`，
`sha256=c96d8b73…` / 93700 B，`review check` records=ok。你的 `pass-with-notes`（F2 降为 note）我认了，
已记 TODO。

注册后全量套件 **3039 条里 3 条红**，全部是「最后一张历史图也钉到 rev33」带来的基线，不是回归：

1. `tests/test_contract_e2e.py::test_first_line_matches_entrypoint`
   EP-02 现在输出只有 `pass\n`，historical 段**整段消失**（12/12 都钉 rev33 了）。
   把 `assertIn("historical: 1 张已收口图不追溯")` 与 `for drawing_id in ("DRW-0015",)` 那段
   改成 `self.assertNotIn("historical:", ep02.stdout)`，并在注释里写清「A① 完成后所有已收口图都钉最新
   PRD，historical 段不再出现」。
2. `tests/test_audit_fixes.py::UpstreamPin::test_c3_historical_drawing_pin`
   它拿 `drawings/DRW-0015.md` 当「钉住旧版 PRD 的历史图」样本；现在 DRW-0015 是 rev3/rev33，
   前提 `pinned_rev < latest` 直接假。**不要删测试、不要 skip**：改成用**历史 revision** 证明 REQ-37——
   从账本取 `DRW-0015` 的 `drawing.validated` rev2 那条事件的 `payload.prd`（rev22 + hash），
   断言 `arch_impact.prd_hash_of(events, 22, "PRD-0001")` 等于该 hash、且
   `prd/PRD-0001.rev22.json` 存在且其 `prd_hash` 与之相等。这样证明的是「历史版本仍可取 hash、
   仍可校验」，比原来更强（原来只看当前文件）。
3. `tests/test_t12fix2_write_isolation.py::MilestoneCheckOnCopyTest::test_m6_check_adds_no_prd_resigned_to_copy_ledger`
   报 `E_MILESTONE_NOT_READY … case c3 实际退出 1，期望 0；AC-138 不通过` —— 这是上面两条红**级联**
   进来的（AC-138/c3 在副本里跑到的用例红了）。修完 1、2 之后复跑确认。

## 写权

只许改这两个测试文件：`tests/test_contract_e2e.py`、`tests/test_audit_fixes.py`。
**不许**动 `src/**`、其它 `tests/**`、图纸、`ledger/`、`prd/`、`arch/`、`docs/PROGRESS.md`。
不许删断言、不许 skip、不许改期望值迁就实现——这三条都是「注册事实变了，判据要跟着换更强的表述」。

## 复跑并记录

```
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m unittest discover -s tests -p "test_contract_e2e.py" -t .        > dispatch\A1-DRW-0015\run\06-contract-e2e.out 2>&1
py -m unittest discover -s tests -p "test_audit_fixes.py" -t .         > dispatch\A1-DRW-0015\run\07-audit-fixes.out 2>&1
py -m unittest discover -s tests -p "test_t12fix2_write_isolation.py" -t . > dispatch\A1-DRW-0015\run\08-t12fix2.out 2>&1
```

三个都 exit 0 才算完；把 `Ran N` 与退出码写进 `report.md` 末尾「注册后基线」一节。
**不要跑全量套件**（我跑）。做完回一句 `基线已改`。
