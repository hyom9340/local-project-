"""Document observed Azure field structures without inventing schema descriptions."""
import json
from pathlib import Path
from collections import defaultdict, Counter

SOURCE = Path(r'C:\Users\James\Downloads\OneDrive_1_2026-9-10')
OUTPUT = Path(__file__).resolve().parents[1] / 'KEY_FIELDS_FROM_DOWNLOADED_JSON.md'

def main():
    groups = defaultdict(list)
    for path in sorted(SOURCE.glob('*.json')):
        groups[path.stem.split('-')[0]].append(path)
    lines = ['# Key Fields Extracted from Azure JSON', '',
             f'Source directory: `{SOURCE}`', '',
             'This document lists observed field names and types from `contents[].fields`. '
             'These are model outputs, not the analyzer schema: descriptions, requiredness, '
             'and permitted enum values cannot be recovered from them. '
             'Document type values below are observed predictions only. No PDF references are included.', '']
    structures = {}
    for group, paths in sorted(groups.items()):
        fields = defaultdict(lambda: {'types': set(), 'keys': set(), 'count': 0})
        labels = Counter()
        def visit(node, prefix):
            fields[prefix]['types'].add(node.get('type', '(missing)'))
            fields[prefix]['keys'].update(k for k in node if k.startswith('value'))
            fields[prefix]['count'] += 1
            for child in node.get('valueArray', []):
                visit(child, prefix + '[]')
            for name, child in node.get('valueObject', {}).items():
                visit(child, prefix + '.' + name)
        for path in paths:
            data = json.loads(path.read_text(encoding='utf-8-sig'))
            for content in data.get('contents', []):
                for name, node in content.get('fields', {}).items():
                    visit(node, name)
                for node in content.get('fields', {}).get('document_type', {}).get('valueArray', []):
                    if 'valueString' in node:
                        labels[node['valueString']] += 1
        structures[group] = {p: sorted(v['types']) for p,v in fields.items()}
        lines += [f'## {group}', '', f'Files: {len(paths)}', '',
                  'Observed document_type values: ' + ', '.join(f'`{k}` ({v})' for k,v in sorted(labels.items())), '',
                  '| Field path | Observed type | Observed value keys | Occurrences |',
                  '|---|---|---|---:|']
        for name, info in sorted(fields.items()):
            lines.append(f"| `{name}` | {', '.join(sorted(info['types']))} | {', '.join('`'+k+'`' for k in sorted(info['keys'])) or '(none observed)'} | {info['count']} |")
        lines += ['']
    same = all(s == next(iter(structures.values())) for s in structures.values())
    lines += ['## Comparison', '', f'Total files: {sum(map(len, groups.values()))}.', '',
              f'Identical observed field paths and types across prefix groups: {str(same).lower()}.', '',
              'Prefixes are filename groups, not verified document classifications. '
              'An absent value key means no value was recorded; it does not establish absence in the image. '
              'Values of 0 and false are valid values. Array child counts refer to elements, not documents.', '']
    OUTPUT.write_text('\n'.join(lines), encoding='utf-8')
    print(json.dumps({'files': sum(map(len,groups.values())), 'groups': {k:len(v) for k,v in groups.items()}, 'same_fields_and_types':same}))

if __name__ == '__main__':
    main()
