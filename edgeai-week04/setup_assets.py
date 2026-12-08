"""Fetch the fixed teaching assets and check their SHA-256 hashes."""
import base64
import hashlib
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ('https://android.googlesource.com/platform/test/mlts/models/'
        '+/refs/tags/android-11.0.0_r31/')
ASSETS = [
    ('models/fp32.tflite', BASE +
     'assets/mobilenet_v2_1.0_224.tflite?format=TEXT', True,
     'f579df740488a826ff3012f300b3d75d028ad3a3bd46fbdb36cc9614bf7b58d8'),
    ('models/uint8.tflite', BASE +
     'assets/mobilenet_v2_1.0_224_quant.tflite?format=TEXT', True,
     'f08d447cde49b4e0446428aa921aff0a14ea589fa9c5817b31f83128e9a43c1d'),
    ('labels.txt', 'https://storage.googleapis.com/'
     'download.tensorflow.org/data/ImageNetLabels.txt', False,
     '536feacc519de3d418de26b2effb4d75694a8c4c0063e36499a46fa8061e2da9'),
    ('test_images/dog.jpg', 'https://storage.googleapis.com/'
     'download.tensorflow.org/example_images/YellowLabradorLooking_new.jpg',
     False,
     'd4cb12ea8a768582562e1f1c0c930ea6fc4757f5b66551b986b41498efd75ca1'),
]

def main():
    records = []
    for name, url, encoded, digest in ASSETS:
        path = ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            data = path.read_bytes()
        else:
            data = urllib.request.urlopen(url, timeout=60).read()
            if encoded:
                data = base64.b64decode(data)
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f'Hash mismatch: {name}. Do not use this file.')
        path.write_bytes(data)
        records.append(dict(file=name, url=url, sha256=digest))
        print('Verified', name)
    (ROOT / 'assets.json').write_text(json.dumps(records, indent=2))
    if not (ROOT / 'dataset.csv').exists():
        (ROOT / 'dataset.csv').write_text(
            'image,label_index\ntest_images/dog.jpg,209\n')
    licence = urllib.request.urlopen(
        BASE + 'LICENSE?format=TEXT', timeout=60).read()
    (ROOT / 'MODEL_LICENSE.txt').write_bytes(base64.b64decode(licence))

if __name__ == '__main__':
    main()
