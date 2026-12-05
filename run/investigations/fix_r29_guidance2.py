import io
import re

p = 'run/investigations/r29-guidance.md'
s = io.open(p, encoding='utf-8').read()
s = s.replace('；不带会被工具拒绝（`/prior-review 需明确提供前报`）', '；不带会被工具以「前报缺失」为由拒绝')
io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
body = s.split('## 只读引用')[0]
bad = [token for token in re.split(r"[\s`'\"()（）{}<>,;；。，、：\[\]「」『』*]+", body) if token.startswith('/')]
print('leading-slash tokens in body:', bad)
