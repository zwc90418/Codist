import io

p = 'tests/test_review_lenses.py'
s = io.open(p, encoding='utf-8').read()
if '\nimport unittest\n' not in s:
    s = s.replace('\nfrom unittest.mock import patch\n', '\nimport unittest\nfrom unittest.mock import patch\n', 1)
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('import added')
else:
    print('already imported')
