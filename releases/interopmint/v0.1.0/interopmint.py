"""Build, verify and exercise a standards-based portable trained model kit."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import onnx
from onnx import TensorProto as T, helper as h, numpy_helper as nh
from onnx.reference import ReferenceEvaluator

CREDIT = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
FEATURES = 'area perimeter compactness kernel_length kernel_width asymmetry groove_length'.split()
LABELS = ['Kama', 'Rosa', 'Canadian']


def encode(obj):
    return (json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_data(file):
    samples = {}
    for line in Path(file).read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        *features, target = line.split()
        x, y = tuple(map(float, features)), int(target) - 1
        if len(x) != 7 or y not in range(3) or not np.all(np.isfinite(x)):
            raise ValueError('bad measured row')
        if x in samples:
            raise ValueError('duplicate measured feature vector')
        samples[x] = y
    if any(list(samples.values()).count(y) != 70 for y in range(3)):
        raise ValueError('expected exactly 70 measurements per class')
    return samples


def split(samples):
    train, hold = [], []
    for lab in range(3):
        group = sorted((x for x in samples if samples[x] == lab), key=lambda x: digest(encode(x)))
        train.extend((x, lab) for x in group[:50])
        hold.extend((x, lab) for x in group[50:])
    return train, hold


def fit(train):
    rows = np.asarray([x for x, _ in train], dtype=np.float64)
    scale = rows.std(axis=0)
    if not np.all(scale > 0):
        raise ValueError('zero training variance')
    centroids = np.asarray([rows[50*i:50*i+50].mean(axis=0) for i in range(3)])
    # Nearest scaled centroid is equivalent to this affine score after dropping
    # the squared input norm, which is identical for all classes.
    return ((2*centroids/scale**2).T.astype(np.float32),
            (-(centroids**2/scale**2).sum(axis=1)).astype(np.float32),
            centroids, scale)


def graph(matrix, bias, data_sha):
    g = h.make_graph([h.make_node('MatMul', ['features', 'W'], ['linear']),
                      h.make_node('Add', ['linear', 'b'], ['scores']),
                      h.make_node('ArgMax', ['scores'], ['class_index'], axis=1, keepdims=0)],
                     'InteropMint wheat geometry classifier',
                     [h.make_tensor_value_info('features', T.FLOAT, ['N', 7])],
                     [h.make_tensor_value_info('class_index', T.INT64, ['N'])],
                     [nh.from_array(matrix, 'W'), nh.from_array(bias, 'b')])
    model = h.make_model(g, producer_name='Synthicsoft Labs LLC / StackWeft InteropMint',
                         ir_version=9, opset_imports=[h.make_opsetid('', 18)])
    h.set_model_props(model, {'attribution': CREDIT, 'dataset_sha256': data_sha,
                              'features': ','.join(FEATURES), 'labels': ','.join(LABELS)})
    onnx.checker.check_model(model, full_check=True)
    return model


def spdx(raw, weights, data_sha):
    return {'spdxVersion': 'SPDX-2.3', 'dataLicense': 'CC0-1.0',
            'SPDXID': 'SPDXRef-DOCUMENT', 'name': 'StackWeft InteropMint trained model',
            'documentNamespace': f'https://github.com/mitty93-lang/StackWeft/spdx/{digest(raw)}',
            'creationInfo': {'created': '2026-12-14T23:39:00Z',
                             'creators': ['Organization: Synthicsoft Labs LLC', 'Tool: InteropMint-0.1.0']},
            'files': [{'fileName': name, 'SPDXID': 'SPDXRef-'+key,
                       'checksums': [{'algorithm': 'SHA256', 'checksumValue': sh}],
                       'licenseConcluded': lic, 'licenseInfoInFiles': [lic], 'copyrightText': 'NOASSERTION'}
                      for name,key,sh,lic in [
                          ('./model.onnx','ONNX',digest(raw),'MIT'),
                          ('./weights.json','Weights',digest(weights),'MIT'),
                          ('../data/seeds_dataset.txt','Data',data_sha,'CC-BY-4.0')]],
            'relationships': [{'spdxElementId':'SPDXRef-DOCUMENT','relationshipType':'DESCRIBES',
                               'relatedSpdxElement': 'SPDXRef-'+key} for key in ('ONNX','Weights','Data')]}


def build(data):
    source_sha = digest(Path(data).read_bytes())
    train, hold = split(read_data(data))
    matrix, bias, centroids, scale = fit(train)
    model = graph(matrix, bias, source_sha)
    raw = model.SerializeToString(deterministic=True)
    x_out = np.asarray([x for x, _ in hold], dtype=np.float32)
    y_out = np.asarray([y for _, y in hold])
    observed = ReferenceEvaluator(model).run(None, {'features': x_out})[0]
    check = ((x_out[:, None, :] - centroids[None, :, :]) / scale)**2
    independent = np.argmin(check.sum(axis=2), axis=1)
    if not np.array_equal(observed, independent):
        raise ValueError('ONNX and independent squared-distance predictions differ')
    only_area = ((x_out[:, None, 0].astype(np.float64) - centroids[None, :, 0])**2).argmin(axis=1)
    weights = encode({'W': matrix.tolist(), 'b': bias.tolist(), 'features': FEATURES,
                      'labels': LABELS, 'dataset_sha256': source_sha, 'attribution': CREDIT})
    result = {'source_sha256': source_sha, 'heldout_sha256': digest(encode(hold)),
              'train_records': len(train), 'heldout_records': len(hold),
              'holdout': {'top1': int(np.sum(observed == y_out)),
                          'area_only': int(np.sum(only_area == y_out)), 'majority': 20},
              'reference_parity': len(hold),
              'confusion_rows_actual_columns_predicted':
                  [[int(np.sum((y_out == i) & (observed == j))) for j in range(3)] for i in range(3)]}
    example = {'cases': [list(hold[i][0]) for i in (0,20,40)]}
    receipt = {'labels': [LABELS[i] for i in observed[[0,20,40]]], 'model_sha256': digest(raw)}
    return {'model.onnx': raw, 'weights.json': weights, 'evaluation.json': encode(result),
            'model.spdx.json': encode(spdx(raw, weights, source_sha)),
            'example.json': encode(example), 'example-result.json': encode(receipt)}


def verify(data, directory):
    expected = build(data)
    if any((Path(directory)/name).read_bytes() != raw for name, raw in expected.items()):
        raise ValueError('kit differs from regenerated standard assets')
    return expected


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('command', choices=('build', 'verify', 'predict'))
    p.add_argument('data', type=Path)
    p.add_argument('directory', type=Path)
    p.add_argument('input', type=Path, nargs='?')
    args = p.parse_args()
    try:
        if args.command == 'build':
            result = build(args.data)
            args.directory.mkdir()
            for name, data in result.items():
                with (args.directory/name).open('xb') as f:
                    f.write(data)
        else:
            result = verify(args.data, args.directory)
        if args.command == 'predict':
            if args.input is None:
                raise ValueError('predict requires a JSON case file')
            doc = json.loads(args.input.read_bytes())
            cases = doc['cases']
            if not isinstance(cases, list) or not 1 <= len(cases) <= 1024:
                raise ValueError('expected 1..1024 cases')
            if any(not isinstance(row, list) or len(row) != 7
                   or any(type(v) not in (int,float) or not np.isfinite(float(v))
                          or abs(v) > 10000 for v in row) for row in cases):
                raise ValueError('expected seven finite numeric geometry measurements per case')
            model = onnx.load_from_string(result['model.onnx'])
            idx = ReferenceEvaluator(model).run(None, {'features': np.asarray(cases,dtype=np.float32)})[0]
            report = {'labels': [LABELS[i] for i in idx], 'model_sha256': digest(result['model.onnx'])}
        else:
            report = json.loads(result['evaluation.json'])
        sys.stdout.buffer.write(encode(report))
    except (ValueError, OSError, TypeError, KeyError, OverflowError) as exc:
        print(f'InteropMint: {exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
