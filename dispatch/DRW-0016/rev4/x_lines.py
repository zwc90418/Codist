import json,pathlib,re
p=pathlib.Path('drawings/DRW-0016.md')
t=p.read_text(encoding='utf-8')
lines=t.splitlines()
def find_all(needle):
    return [i+1 for i,l in enumerate(lines) if needle in l]
def first(needle):
    r=find_all(needle)
    return r[0] if r else -1
print('rev line',first('（rev4，codist/drawing@7）'))
print('header pin',first('PRD-0001 rev31'))
print('scope heading',first('## 1. 范围：22 条 REQ / 23 条 AC'))
print('pin table',first('| PRD-0001 | rev31 |'))
print('task table T01',first('| T01 | REQ-115、REQ-116 / AC-139、AC-140、AC-141 |'))
print('sec5 head',first('## 5. 已知边界'))
print('sec5 c01',first('**C-01 已整步删除'))
print('sec5 drw0019',first('DRW-0019'))
print('sec5 ep03',first('EP-03 原是'))
print('sec5 static',first('静态检查的边界'))
print('block prd',first('"rev": 31'))
print('block arch',first('"revision": 17'))
print('scope AC-141 lines',find_all('      "AC-141",'))
print('T01 title',first('cases 契约与 command/manual 边界落地'))
print('T01 authority',find_all('"closure_model#case_and_manual_policy"'))
print('T01 D-08',first('"id": "D-08"'))
print('T01 C-02',first('"id": "C-02"'))
print('T01 C-05',first('"id": "C-05"'))
print('T01 X-03',first('"id": "X-03"'))
print('T01 mustnot closure',first('不得把 `closure check` 本身写成步骤命令'))
print('T02 action',first('ReviewRecord 的 c1…c6'))
print('T02 D-04',first('补齐 ReviewRecord（c1…c6）'))
print('T07 D-01 shape need',first('run/check/status/request/tick/argue/waive'))
print('T07 mustnot',first('不得让评审者改制品或账本：评审命令只写报告'))
print('T08 do',first('同一输入快照下报告本身的校验与序列化'))
print('dry-run binding rev4',first('绑定 **rev4**'))
# per task pin/prereq
block=json.loads(re.search(r'```codist-drawing\n(.*?)\n```',t,re.S).group(1))
print('--- per task ---')
for task in block['tasks']:
    tid=task['task_id']
    start=t.find(f'"task_id": "{tid}"')
    seg=t[start:start+60000]
    # approximate: line of task_id, prerequisite, traces rev
    base=t.count('\n',0,start)+1
    print(tid,'task_id@',base,'prereq@',base+seg[:seg.find('prd_registered')].count('\n'))
