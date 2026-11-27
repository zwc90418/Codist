import io, json, re
t = io.open('drawings/DRW-0028.md', encoding='utf-8').read()
m = re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", t, re.S)
blk = json.loads(m.group(1))
bad = [(c, hex(ord(c))) for c in t if 0xE000 <= ord(c) <= 0xF8FF]
print('rev', blk['revision'], 'hash', blk['confirmation']['drawing_hash'])
print('private-use in drawing file:', len(bad))
d = json.load(io.open('drawings/REGISTRY.json', encoding='utf-8'))
print('registry tail:', json.dumps(d['entries'][-1], ensure_ascii=False))
t01 = [x for x in blk['tasks'] if x['task_id'] == 'T01'][0]
print('row ok:', t01['declarations']['modified'][-1]['reason'][:20])
