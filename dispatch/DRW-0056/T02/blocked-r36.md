# DRW-0056/T02 R36 阻塞

`test_verified_machine_facts_on_all_entries` 在 `tests/test_doc_review_run.py:6318` 要求新操作返回旧计划的 `milestones == ["M1"]`。`SnapshotSession.plan()` 的规则是每个操作采用该操作的第一次读取。夹具先让 `in_first` 跑完，再删除唯一的计划文件，最后用 `in_moved` 开启新操作。此时既没有计划文件，也没有 `milestones.confirmed` 事件或图纸能提供 `REQ-02 → M1`。

本轮已实测，正常 ARCH 影响面为 `["core"]`，删掉 `req_refs` 后按 `E_REVIEW_RECORD_STALE` 阻断。随后断言落到 `KeyError: 'milestones'`，因为第二个操作的计划首读是缺件，按现行合同返回空影响面。

请督导裁定夹具的 (b) 小节。要验证计划首读状态，应在同一次 `document_receipt_inputs` 内，在计划字节首次读出后移走文件，再断言该操作仍算出 `["M1"]`。也可以保留两个操作，并分别断言第一次得到影响面、第二次看到缺件。现有断言保留，生产代码未引入跨操作计划缓存。

M6 的 66 项和关联回归的 93 项也缺全绿收据。设置工作区 `TEMP` 与 `TMP` 后，M6 仍有 R35 已记录的 3 个发布权限失败。关联回归仍有 15 个失败、3 个错误，报错涉及评审发布权限、硬链接和 junction。按 [R35 阻塞记录](blocked-r35.md) 的步骤，在支持这些操作的 Windows 工作区复跑两条合同命令。
