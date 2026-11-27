import io

p = 'run/investigations/r29-guidance.md'
s = io.open(p, encoding='utf-8').read()
old = '`--prior-review reviews/D-5baee55ada1f489bb6b3a03d21a46d00.json`'
new = '`--prior-review` 加文末只读引用里第一条路径（原样拼成 `--prior-review <该路径>`）'
s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
body = s.split('## 只读引用')[0]
print('reviews/ occurrences in body:', body.count('reviews/'))
