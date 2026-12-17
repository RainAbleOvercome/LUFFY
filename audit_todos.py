import re
import subprocess
from pathlib import Path

TITLE = '### 📝 Complete TODO List'
TODO_RE = re.compile(r'#\s*TODO\b\s*:?\s*(.*?)\s*$')
ENTRY_RE = re.compile(r'^- \[ \] \*\*(.+?):(\d+)\*\* - (.*)$')

files = subprocess.check_output(['git', 'ls-files', '*.py'], text=True).splitlines()
current = []
for path in files:
    text = Path(path).read_text(encoding='utf-8')
    for i, line in enumerate(text.splitlines(), 1):
        m = TODO_RE.search(line)
        if m:
            current.append((path, i, m.group(1).strip()))

text = Path('README.md').read_text(encoding='utf-8')
start = text.index(TITLE)
end = text.index('\n## ', start)
readme = []
for line in text[start:end].splitlines():
    m = ENTRY_RE.match(line)
    if m:
        readme.append((m.group(1), int(m.group(2)), m.group(3)))

print('CURRENT_TODO_COUNT', len(current))
print('README_TODO_COUNT', len(readme))

# Compare by path and description, ignoring line number.
from collections import Counter
cur_by_path = {}
for p, l, d in current:
    cur_by_path.setdefault(p, []).append((l, d))
rm_by_path = {}
for p, l, d in readme:
    rm_by_path.setdefault(p, []).append((l, d))

missing = []
for p, todos in cur_by_path.items():
    rm = rm_by_path.get(p, [])
    rm_desc = Counter(d for _, d in rm)
    for l, d in todos:
        if rm_desc[d] > 0:
            rm_desc[d] -= 1
        else:
            missing.append((p, l, d))
extra = []
for p, todos in rm_by_path.items():
    cur = Counter(d for _, d in cur_by_path.get(p, []))
    for l, d in todos:
        if cur[d] > 0:
            cur[d] -= 1
        else:
            extra.append((p, l, d))

print('MISSING_FROM_README', len(missing))
for x in missing[:100]: print('MISSING', x)
print('EXTRA_IN_README', len(extra))
for x in extra[:100]: print('EXTRA', x)

# Line-number mismatches for matching descriptions in changed files.
for p in ['luffy/deepscaler/utils.py', 'luffy/verl/verl/protocol.py']:
    print('PATH', p)
    for l, d in cur_by_path.get(p, []):
        match = [rl for rl, rd in rm_by_path.get(p, []) if rd == d]
        print('CURRENT', l, 'README_LINES', match, d)

# Sort check
prev = None
unsorted = []
for e in readme:
    key = (e[0], e[1])
    if prev is not None and key < prev:
        unsorted.append((prev, key))
    prev = key
print('UNSORTED_PAIRS', len(unsorted))
for x in unsorted[:20]: print('UNSORTED', x)
