"""Create synthetic Label Studio fixtures; never assert real document absence."""
import copy
import json
from pathlib import Path
from export_reviewed_keyfields import convert

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'demo' / 'absent-export-check'

def main():
    source = json.loads((ROOT / 'archive/label-studio/verified_labelstudio_export.json').read_text(encoding='utf-8'))
    task = {
        'id': 1,
        'data': source[0]['data'],
        'meta': {
            'synthetic_test': True,
            'warning': 'Simulated annotation; not verified ground truth.',
            'field_status': {'payment_due_date': 'not_detected_needs_review'},
        },
        'annotations': [],
        'predictions': [],
    }
    assert convert([task]) == [], 'Unreviewed metadata must not become ground truth'
    result = {
        'id': 'absence-test', 'from_name': 'confirmed_absent',
        'to_name': 'image', 'type': 'choices',
        'value': {'choices': ['payment_due_date']},
    }
    prediction_task = copy.deepcopy(task)
    prediction_task['predictions'] = [{'model_version': 'synthetic-test', 'result': [result]}]
    assert convert([prediction_task]) == [], 'Predictions must not become human confirmation'
    task['annotations'] = [{'id': 1, 'was_cancelled': False, 'result': [result]}]
    reviewed = convert([task])
    assert reviewed[0]['confirmed_absent'] == ['payment_due_date']
    assert reviewed[0]['evidence'] == [], 'Absence requires no fabricated box'
    conflict = copy.deepcopy(task)
    conflict['annotations'][0]['result'].append({
        'id': 'region-test', 'from_name': 'label', 'to_name': 'image',
        'type': 'labels', 'value': {'labels': ['payment_due_date']},
    })
    try:
        convert([conflict])
    except ValueError:
        pass
    else:
        raise AssertionError('Contradictory presence and absence must fail')
    OUT.mkdir(parents=True, exist_ok=True)
    for filename, value in [('simulated_labelstudio_export.json', [task]),
                            ('simulated_reviewed_fields.json', reviewed)]:
        (OUT / filename).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    print('PASS: metadata ignored; predictions ignored; absence preserved; conflicting evidence rejected.')
    print('Synthetic fixtures only. Live UI export has not been tested.')
    print(OUT)

if __name__ == '__main__':
    main()
