import json,pathlib,re
p=pathlib.Path('drawings/DRW-0016.md')
t=p.read_text(encoding='utf-8')
lines=t.splitlines()
def allidx(n): return [i+1 for i,l in enumerate(lines) if n in l]
block=json.loads(re.search(r'```codist-drawing\n(.*?)\n```',t,re.S).group(1))
for task in block['tasks']:
    tid=task['task_id']
    start=t.find(f'"task_id": "{tid}"')
    seg=t[start:]
    pre=seg.find('"prd_registered(PRD-0001,31)"')
    rev=seg.find('"rev": 31')
    base=t.count('\n',0,start)+1
    print(tid,'task@',base,'prereq@',base+seg[:pre].count('\n'),'traces.prd@',base+seg[:rev].count('\n'))
print('T07 D01 shape',allidx('能力表一处判定；评审者只读'))
print('T08 do/action',allidx('64 KB/40 条/brief 上限、同一输入快照'))
print('T08 X01',allidx('ReviewAxes 的 c1…c4 与 ReviewReport 的 c1…c4 全绿'))
print('W08 negative',allidx('断开收据模型时 case 的期望退出码不符'))
print('EP03 invoke',allidx('"id": "EP-03"'))
print('rev4 json exists', pathlib.Path('drawings/DRW-0016.rev4.json').exists())
print('dry-run rev4 head', pathlib.Path('dispatch/DRW-0016/dry-run.md').read_text(encoding='utf-8').count('\n',0,pathlib.Path('dispatch/DRW-0016/dry-run.md').read_text(encoding='utf-8').find('## rev4 干跑'))+1)
