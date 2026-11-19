**P2 一项。** AC-138/c3 的新断言能证明某个 PRD 版本已注册，但漏掉了“当前图纸仍使用它在注册时钉住的版本”。[test_audit_fixes.py:1203](F:/codist/tests/test_audit_fixes.py:1203)

账本里，`DRW-0015 rev2` 钉 `PRD-0001 rev22`，`DRW-0015 rev3` 钉 `rev33`。如果当前图纸整体回退到已注册的 `rev2`，`22 >= 22` 和 PRD 哈希比较都会通过。`--stage list` 的版本检查也接受哈希相符的历史 revision。建议从账本取 `DRW-0015` 最新的 `drawing.validated` 事件，逐项比较当前图纸的 `revision` 和完整 `prd`。这样既能检出回退，也允许 PRD 继续升版。[rev2 注册事件](F:/codist/ledger/current.jsonl:188) · [rev3 注册事件](F:/codist/ledger/current.jsonl:276) · [版本检查](F:/codist/src/codist/drawing_schema.py:712)

其余三项 `pass`。两个 `--now` 由 `REQ-84` 直接认领有据，393 项计数与三条负例均保留。EP-02 的三行约束锁定了唯一豁免记录。OWNERS 按注册顺序物化全表，并用重写前保存的字节验证幂等。仅做只读核对，未运行测试套件。