import io, json, re
t = io.open('drawings/DRW-0028.md', encoding='utf-8').read()
m = re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", t, re.S)
blk = json.loads(m.group(1))
t01 = [x for x in blk['tasks'] if x['task_id'] == 'T01'][0]
row = t01['declarations']['modified'][-1]
print(json.dumps(row, ensure_ascii=False))
print('private-use:', [hex(ord(c)) for c in row['reason'] if 0xE000 <= ord(c) <= 0xF8FF])
print('len', len(row['reason']))
print('other rows clean:', all(not any(0xE000 <= ord(c) <= 0xF8FF for c in r['reason']) for r in t01['declarations']['modified'][:-1]))
