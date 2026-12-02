已修复 `write-set-margin`：治理内的 `modified` 源文件缺失、读取失败或 UTF-8 解码失败时，`detail` 都会点名相对路径。错误码仍为 `E_FIELD_OUT_OF_RANGE`，缺失提示和其它项文案不变。见 `src/codist/doctor.py:261`。

新增非法 UTF-8 回归用例，修复前仅路径断言失败，修复后通过；既有断言未改。四组测试全部通过（2/2、28/28、27/27、11/11），图纸检查返回 `pass`。

证据已记入 `dispatch/DRW-0048/T05/draft.md:1`（`STATUS: draft`）。未写 `report.md`，未执行 Git 写操作。