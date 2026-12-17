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
print('CHECKED_BULLETS', sum(1 for line in text.splitlines() if line.startswith('- [x]') or line.startswith('- [X]')))
print('ALL_CHECKBOX_BULLETS', sum(1 for line in text.splitlines() if line.startswith('- [')))
start = text.index(TITLE)
end = text.index('\n## ', start)
readme = []
for line in text[start:end].splitlines():
    m = ENTRY_RE.match(line)
    if m:
        readme.append((m.group(1), int(m.group(2)), m.group(3)))

print('CURRENT_TODO_COUNT', len(current))
print('README_TODO_COUNT', len(readme))
