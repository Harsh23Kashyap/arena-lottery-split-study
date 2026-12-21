"""Check the public saved-world projection and primary endpoints without fitting a lottery.

Uses only Python's standard library, saved worlds and historical validation input hashes.
It does not reconstruct vote-level splits, repeat model calls or certify raw-vote provenance.
"""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import math
import statistics

ROOT = Path(__file__).resolve().parent.parent


def percentile(values, probability):
    ordered = sorted(values)
    index = (len(ordered) - 1) * probability
    lower = int(index)
    fraction = index - lower
    return ordered[lower] + fraction * (ordered[min(lower + 1, len(ordered) - 1)] - ordered[lower])


def summary(values):
    return {'mean': statistics.fmean(values), 'p2.5': percentile(values, .025),
            'p97.5': percentile(values, .975), 'sd': statistics.stdev(values),
            'n': len(values), 'share_positive': sum(v > 0 for v in values) / len(values)}


def validate(worlds, endpoints, data):
    problems = []
    if len(worlds) != 10000 or [w.get('seed') for w in worlds] != list(range(20000000, 20010000)):
        return ['primary world membership/order differs']
    if hashlib.sha256(json.dumps({k: v for k, v in data.items() if k != 'data_sha256'}, sort_keys=True).encode()).hexdigest() != data['data_sha256']:
        problems.append('projected data self-hash differs')
    gains = {'session': [], 'rows': []}
    for i, world in enumerate(worlds):
        for rule in gains:
            block = world['rules'][rule]
            for lottery in ('rho=0.0', 'rho=0.4', 'rho=1.0', 'model=13'):
                for side in ('train', 'test'):
                    vector = block[lottery][side]
                    if len(vector) != 5 or not all(type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 100 for v in vector):
                        problems.append(f'world {i}: invalid {rule}/{lottery}/{side} vector')
            gains[rule].append(min(block['rho=0.4']['test'][:4]) - min(block['rho=0.0']['test'][:4]))
    contrast = [a - b for a, b in zip(gains['session'], gains['rows'])]
    blocks = [(endpoints['primary'][rule]['worst_group_gain_rho0.4_vs_rho0'], summary(gains[rule])) for rule in gains]
    blocks.append((endpoints['primary']['leakage_contrast_session_minus_rows'], summary(contrast)))
    fields = 0
    for recorded, recomputed in blocks:
        for key, value in recomputed.items():
            if key not in recorded:
                continue
            fields += 1
            tolerance = 0 if key == 'n' else .000500001
            if abs(recorded[key] - value) > tolerance:
                problems.append(f'primary endpoint {key} differs: {recorded[key]} vs {value}')
    seen = set()
    for shown in data['worlds']:
        i = shown['index']
        if type(i) is not int or i in seen or not 0 <= i < len(worlds):
            problems.append('duplicate/unknown projected world'); continue
        seen.add(i)
        original = worlds[i]
        if shown['seed'] != original['seed']:
            problems.append(f'projected seed differs for {i}')
        for rule, key in [('session', 's'), ('rows', 'r')]:
            source = original['rules'][rule]
            for field, lottery in [('rho0', 'rho=0.0'), ('rho04', 'rho=0.4'), ('gemini', 'model=13')]:
                if shown[key][field] != [round(v, 2) for v in source[lottery]['test']]:
                    problems.append(f'projected {rule}/{field} differs for {i}')
            if shown[key]['gain'] != round(gains[rule][i], 2):
                problems.append(f'projected {rule} gain differs for {i}')
    if len(data['worlds']) != 419 or data['worlds_total'] != len(worlds):
        problems.append('projection coverage differs')
    if data['negative_session_worlds'] != sum(v <= 0 for v in gains['session']):
        problems.append('negative-world count differs')
    for key, rule in [('s', 'session'), ('r', 'rows')]:
        histogram = data['gain_bins'][key]; bins = [0] * len(histogram['counts'])
        for value in gains[rule]:
            index = max(0, min(len(bins) - 1, int((value - histogram['lo']) // histogram['width'])))
            bins[index] += 1
        if bins != histogram['counts']:
            problems.append(f'{rule} histogram differs')
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out')
    args = parser.parse_args()
    record = json.loads((ROOT / 'results/extension-validation.json').read_text())
    source = ROOT / 'results/extension/primary_sessions.jsonl'
    pins = {digest for name, digest in record['inputs'].items() if name.endswith('/primary_sessions.jsonl')}
    assert pins == {hashlib.sha256(source.read_bytes()).hexdigest()}, 'saved primary worlds differ from recorded hashes'
    worlds = [json.loads(line) for line in source.open()]
    endpoints = json.loads((ROOT / 'results/extension/endpoints.json').read_text())
    data = json.loads((ROOT / 'website/public/data.json').read_text())
    problems = validate(worlds, endpoints, data)
    corruptions = []
    def reject(name, changed_worlds=worlds, changed_endpoints=endpoints, changed_data=data):
        if changed_data is not data:
            changed_data['data_sha256'] = hashlib.sha256(json.dumps({k: v for k, v in changed_data.items() if k != 'data_sha256'}, sort_keys=True).encode()).hexdigest()
        detected = validate(changed_worlds, changed_endpoints, changed_data)
        corruptions.append({'name': name, 'rejected': bool(detected), 'first_problem': detected[:1]})
    reject('world order', [worlds[1], worlds[0], *worlds[2:]])
    reject('missing world', worlds[:-1])
    reject('duplicate world', [worlds[0], worlds[0], *worlds[2:]])
    changed = copy.deepcopy(endpoints); changed['primary']['session']['worst_group_gain_rho0.4_vs_rho0']['mean'] += 1
    reject('endpoint score', changed_endpoints=changed)
    changed = copy.deepcopy(endpoints); changed['primary']['session']['worst_group_gain_rho0.4_vs_rho0']['p2.5'] += 1
    reject('interval bound', changed_endpoints=changed)
    changed = copy.deepcopy(data); changed['worlds'][0]['s']['rho0'][0] += 1
    reject('projected win rate', changed_data=changed)
    changed = copy.deepcopy(data); changed['worlds'][0]['s']['gain'] += 1
    reject('projected gain', changed_data=changed)
    changed = copy.deepcopy(data); changed['worlds'][0]['seed'] += 1
    reject('projected seed', changed_data=changed)
    changed = copy.deepcopy(data); changed['gain_bins']['s']['counts'][0] += 1
    reject('histogram count', changed_data=changed)
    result = {'scope': __doc__.strip(), 'passed': not problems and all(x['rejected'] for x in corruptions),
              'primary_saved_worlds': len(worlds), 'projected_worlds': len(data['worlds']),
              'problems': problems, 'corruption_tests': corruptions, 'source_sha256': next(iter(pins))}
    if args.out:
        with open(args.out, 'x') as output:json.dump(result, output, indent=2)
    print(json.dumps({k: v for k, v in result.items() if k != 'scope'}, indent=2))
    raise SystemExit(0 if result['passed'] else 1)


if __name__ == '__main__':
    main()
