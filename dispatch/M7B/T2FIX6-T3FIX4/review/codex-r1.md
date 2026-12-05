两条历史发现均可关项。本轮只读核验，未运行测试套件、未改文件或写 Git。

- **T2 r5 P1 已关闭。** 真实 `DRW-0002.rev23` 投影的原始字节 SHA-256 与第 137 条 `drawing.validated` 事件的 `json_hash` 一致，解析出的依赖为 `DRW-0001.rev25`。在内存中删除 `EP-09`、`EP-10` 整行，保留 `drawing_hash` 并重算制品及材料摘要后，形状解析仍认作空依赖，但错误的 rev30 绑定返回 `False`，唯一 finding 是 `/input/pins` 的 `E_FIELD_MISSING`。另以真实 `DRW-0022.rev1` 验证：投影失配时，从正文恢复出的块与登记 `drawing_hash` 一致。整行删除回归见 `tests/test_slice_digest.py:1278`。
- **T3 r7 P2 已关闭。** 正常写基线在 `tests/test_impact_cone.py:418` 调用公开 `write_record`。`tests/test_impact_cone.py:947` 和 `tests/test_impact_cone.py:1262` 保留原校验器断言，并直接断言公开入口的异常码和原子写零调用。以真实 `r2@306` 独立复核：缺省 `ledger_seq` 得 `E_IMPACT_SHAPE`，回退至 `r3@304` 得 `E_IMPACT_CONE_MISMATCH`，两次原子写调用均为 0。影响锥生产文件指纹与开工快照一致。

P0=0 P1=0 P2=0 P3=0
CONCLUSION: pass