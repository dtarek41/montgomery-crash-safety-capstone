"""Bind the flagship slides to the current validated aggregate release."""
import argparse
import hashlib
import json
from pathlib import Path
import pandas as pd
from .validate_expanded import validate

TABLES = ['yearly', 'yearly_decomposition', 'user_types', 'coverage_by_year',
          'conditional_odds', 'hin_sensitivity', 'priority_sensitivity',
          'delivery_cases', 'governance_evidence', 'prediction_development_pooled',
          'prediction_development_metrics', 'prediction_2025_metrics', 'prediction_2025_gates']


def build(data_dir, output_path):
    root, target = Path(data_dir), Path(output_path)
    validate(root)
    inventory = json.loads((root / 'validated_output_inventory.json').read_text(encoding='utf-8'))
    result = {'as_of': '2026-09-09', 'source_inventory_sha256': hashlib.sha256((root / 'validated_output_inventory.json').read_bytes()).hexdigest(),
              'source_files': {name + '.csv': inventory['files'][name + '.csv'] for name in TABLES},
              'scope': 'Current aggregate evidence for the flagship deck. Historical presentation_data.json is not used.'}
    for name in TABLES:
        result[name] = json.loads(pd.read_csv(root / (name + '.csv')).to_json(orient='records', double_precision=15))
    for name in ['summary', 'supplemental_audit', 'prediction_selection', 'prediction_2025_result']:
        result[name] = json.loads((root / (name + '.json')).read_text(encoding='utf-8'))
        result['source_files'][name + '.json'] = inventory['files'][name + '.json']
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return {'source_files': len(result['source_files']), 'output_bytes': target.stat().st_size}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.data_dir, args.output)))
