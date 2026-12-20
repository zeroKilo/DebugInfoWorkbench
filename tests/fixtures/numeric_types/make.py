import string
from pathlib import Path
lines=['struct Pending;', 'Pending *pending;', 'struct Pair { unsigned x, y; };', 'Pair pair;', 'struct Dense {']
for i in range(4097):
    n=string.ascii_letters[i] if i<52 else 'f'+format(i,'x')
    lines.append('    unsigned long long '+n+';')
lines+=['};','Dense dense;', 'extern "C" int entry() { return int(pair.x + dense.f1000 + (pending != nullptr)); }']
Path('dense.cpp').write_text('\n'.join(lines)+'\n')
