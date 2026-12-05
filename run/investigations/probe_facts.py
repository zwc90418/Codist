import io, json, sys
sys.path.insert(0, 'src')
from codist import next as next_mod

base = next_mod.Path('.').resolve() if hasattr(next_mod, 'Path') else None
print('module file', next_mod.__file__)
facts_fn = [n for n in dir(next_mod) if 'fact' in n.lower()]
print(facts_fn)
