"""一次性补丁：把 make_drw0045.py 的 scope/trace/接线/期望 改到 REQ-182/AC-208 口径。"""

from pathlib import Path

p = Path("dispatch/M9/make_drw0045.py")
s = p.read_text(encoding="utf-8")


def sub(old, new):
    global s
    assert old in s, old[:60]
    s = s.replace(old, new, 1)


sub('"scope": {"req_refs": [], "ac_refs": []},',
    '"scope": {"req_refs": ["REQ-182"], "ac_refs": ["AC-208"]},')
sub('"req_refs": [],\n                "ac_refs": [],',
    '"req_refs": ["REQ-182"],\n                "ac_refs": ["AC-208"],')
sub('    "entry": "T01",\n',
    '    "entry": "T01",\n'
    '    "handover": [\n'
    '        {"module": "review_channel", "to_drawing": "DRW-0045", "to_task": "T01",\n'
    '         "capability_ref": "operator@2026-11-29:review-bridge#DRW-0045-handover"},\n'
    '        {"module": "worker", "to_drawing": "DRW-0045", "to_task": "T01",\n'
    '         "capability_ref": "operator@2026-11-29:review-bridge#DRW-0045-handover"},\n'
    '        {"module": "worker_prompt", "to_drawing": "DRW-0045", "to_task": "T01",\n'
    '         "capability_ref": "operator@2026-11-29:review-bridge#DRW-0045-handover"},\n'
    '    ],\n')
sub('                "consumes": [{"kind": "symbol", "ref": "review_channel#HostReview"}],\n', '')
sub('        "wiring": [\n',
    '        "wiring": [\n')
# 追加 EP-02 与 W-03：arch check 作为入口，避免步骤命令不可解析
sub('            },\n        ],\n    },\n    "entry": "T01",',
    '            },\n        ],\n    },\n    "entry": "T01",')
s = s.replace('''        "entrypoints": [
            {
                "id": "EP-01",''', '''        "entrypoints": [
            {
                "id": "EP-02",
                "kind": "cli",
                "created_by": "T01",
                "invoke": "{python} -m codist.arch check arch/ARCH-0001.md --root . --json",
                "auth": "none",
                "limits": {"timeout_s": 300},
                "e2e": {"cmd": "{python} -m codist.arch check arch/ARCH-0001.md --root . --json",
                        "expect_exit": 0},
            },
            {
                "id": "EP-01",''', 1)
s = s.replace('''            {
                "id": "W-02",''', '''            {
                "id": "W-03",
                "from": "entrypoint:EP-02",
                "to": "review_channel#HostReview",
                "negative_case": "宿主评审写入不得越过既有架构边界：worker/worker_prompt/review_channel 的依赖方向与行数棘轮被破坏时，arch check 必须非零退出。",
                "e2e": {"cmd": "{python} -m codist.arch check arch/ARCH-0001.md --root . --json", "expect_exit": 0},
                "negative": {"cmd": "{python} -m unittest tests.test_review_bridge", "expect_exit": 0,
                             "error_code": "E_FIELD_OUT_OF_RANGE"},
            },
            {
                "id": "W-02",''', 1)
sub('''                "不得执行任何 Git 写操作",
                "不得在测试里访问网络或依赖真实 reviewer 通道",''',
    '''                "不得执行任何 Git 写操作，不得在测试里访问网络或依赖真实 reviewer 通道",''')
# AC-208 用例点名
sub('"C-01 退出 1：失败信息点名 test_bad_binding_rejected 等断言；红证在首次改实现前采集。"',
    '"C-01 退出 1：失败信息点名 test_bad_binding_rejected（AC-208/c1）等断言；红证在首次改实现前采集。"')
sub('"C-02 退出 0：EP-01 全绿，请求→报告→回执闭环，拒绝分支零进程。"',
    '"C-02 退出 0：EP-01 全绿，请求→报告→回执闭环（AC-208/c1、c2、c3、c4），拒绝分支零进程。"')
sub('"C-03 退出 0：AC-176/c1–c4 与既有评审路径零改动全绿。"',
    '"C-03 退出 0：AC-176/c1–c4 与既有评审路径零改动全绿（AC-208/c4 的回归面同时成立）。"')
sub('"C-04 退出 0：arch check findings=[]。"',
    '"C-04 退出 0：arch check findings=[]（AC-208/c3 的收尾不越过架构边界）。"')
sub('''                    {
                        "path": "tests/test_worker_contract.py",''',
    '''                    {
                        "path": "tests/test_review_channel.py",
                        "reason": "T01 只当回归跑道跑一遍，一行不改",
                    },
                    {
                        "path": "tests/test_worker_contract.py",''')
p.write_text(s, encoding="utf-8", newline="\n")
print("patched")
