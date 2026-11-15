"""One-off: shorten T01/D-02 shape under the 300-char ceiling."""
from pathlib import Path

p = Path("dispatch/DRW-0020/run/build_drawing.py")
t = p.read_text(encoding="utf-8")

old = (
    '"Types 类：c1…c4 四条 case 断言（业务码逐条点名），另加三条**形状错误**负例"\n'
    '            "（test_worker_type_not_string_rejected / test_artifact_kind_not_string_rejected / "\n'
    '            "test_skill_drift_reported，与 W-01/W-02/W-03 的 negative.cmd 逐字一致）"\n'
    '            "供 wiring 绑定已登记拒绝码；c4 经 `codist.doctor` 的检查表验证接线，"\n'
    '            "不直接调 worker_config 的私有函数。PromptDocs 类：c1…c4 四条 case + "\n'
    '            "test_md_hash_binding_tampered 形状负例",'
)
new = (
    '"Types：c1…c4 四条 case（业务码点名）+ 三条形状负例（test_worker_type_not_string_rejected / "\n'
    '            "test_artifact_kind_not_string_rejected / test_skill_drift_reported，与 W-01…W-03 逐字一致）；"\n'
    '            "c4 经 doctor 检查表验证接线。PromptDocs：c1…c4 + test_md_hash_binding_tampered 形状负例",'
)

if old not in t:
    print("MISS")
t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("done")
