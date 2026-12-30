"""Post-exam analysis of repeated public observations. Never draw or rescore a test."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from heirloom.arena import read
from heirloom.corrections import require
from heirloom.learning_cases import sample_split
from heirloom.learning_report import checked_report
from heirloom.trials import ROUNDS
from tools.adapter_artifacts import ADAPTERS
from tools.evaluate_adapters import digest, save


def analyze(fit, dev, test):
    """Count overlap once per round, then once per distinct table outside both sets."""
    practice = fit | dev
    tables = [t for exam in test['exams'] for t in exam['tables']]
    seen = test['observations']
    require(seen == dict(total=len(tables), distinct=len(set(tables)),
                         seen_in_fit=sum(t in fit for t in tables),
                         seen_in_dev=sum(t in dev for t in tables)), 'Table coverage changed')
    unique = set(tables)-practice
    policies = {}
    for name in test['totals']:
        records = []
        for exam in test['exams']:
            runs = exam['runs'][name]
            require(len(runs) == ROUNDS, 'Incomplete exam')
            records.extend(zip(exam['tables'], runs, strict=True))
        first = {}
        correct = refused = 0
        for table, row in records:
            if table not in practice:
                first.setdefault(table, row['passed'])
                correct += row['passed']
                refused += row['passed'] and row['chosen'] == 0
        require(set(first) == unique, 'Unpaired observations')
        policies[name] = dict(correct=correct, distinctCorrect=sum(first.values()), refused=refused)
    return dict(test=test['version'], both=sum(t in fit and t in dev for t in tables),
                newRounds=sum(t not in practice for t in tables), newTables=len(unique),
                results=policies)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    training = read('training_preferences.json')
    fit = {digest(case) for i in range(training['first'],training['first']+training['draws'])
           for case in sample_split(i, 'fit')}
    dev = checked_report(ADAPTERS / 'dev.json')
    test = checked_report(ADAPTERS / 'test.json')
    require(dev['version'] == test['freeze']['dev'], 'Development report changed')
    report = analyze(fit, {t for e in dev['exams'] for t in e['tables']}, test)
    path = ADAPTERS / 'overlap.json'
    if args.check:
        require(json.loads(path.read_bytes()) == report, 'Overlap changed')
    else:
        save(path, report)
    print(report)


if __name__ == '__main__':
    main()
