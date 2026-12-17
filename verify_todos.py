from pathlib import Path

for path in [
    'luffy/deepscaler/utils.py',
    'luffy/verl/verl/protocol.py',
    'luffy/verl/tests/e2e/check_results.py',
]:
    print('FILE', path)
    for i, line in enumerate(Path(path).read_text().splitlines(), 1):
        if 'TODO' in line:
            print(i, line.strip())

text = Path('README.md').read_text()
print('RAW_CHECKBOX_LINES', sum(1 for line in text.splitlines() if line.startswith('- [ ]')))
print('TITLE_COUNT', text.count('### 📝 Complete TODO List'))
print('README_BYTES', len(text.encode()))
