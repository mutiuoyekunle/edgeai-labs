"""MobileNetV2 contracts for the two hash-checked teaching exports."""
import hashlib
import time
from pathlib import Path
import numpy as np
from PIL import Image
from ai_edge_litert.interpreter import Interpreter, OpResolverType

ROOT = Path(__file__).resolve().parent
HASHES = {
    'fp32': 'f579df740488a826ff3012f300b3d75d028ad3a3bd46fbdb36cc9614bf7b58d8',
    'uint8': 'f08d447cde49b4e0446428aa921aff0a14ea589fa9c5817b31f83128e9a43c1d',
}

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

class Model:
    def __init__(self, kind, threads=1):
        self.kind = kind
        self.path = ROOT / 'models' / f'{kind}.tflite'
        self.digest = sha(self.path)
        if self.digest != HASHES[kind]:
            raise ValueError('Model hash does not match its input/output contract')
        self.labels = (ROOT / 'labels.txt').read_text().splitlines()
        t = time.perf_counter_ns()
        self.itp = Interpreter(
            model_path=str(self.path), num_threads=threads,
            experimental_op_resolver_type=
            OpResolverType.BUILTIN_WITHOUT_DEFAULT_DELEGATES)
        self.itp.allocate_tensors()
        self.load_ms = (time.perf_counter_ns() - t) / 1e6
        self.ins = self.itp.get_input_details()[0]
        self.out = self.itp.get_output_details()[0]
        if list(self.ins['shape']) != [1, 224, 224, 3]:
            raise ValueError('Expected one RGB image at 224 x 224')
        if len(self.labels) != int(self.out['shape'][-1]):
            raise ValueError('Label count and output width differ')

    def run(self, path):
        t0 = time.perf_counter_ns()
        with Image.open(path) as source:
            img = source.convert('RGB')
        t1 = time.perf_counter_ns()
        x = np.asarray(img.resize((224, 224), Image.Resampling.BILINEAR),
                       dtype=np.float32)
        x = (x - 127.5) / 127.5
        dtype = self.ins['dtype']
        if np.issubdtype(dtype, np.integer):
            scale, zero = self.ins['quantization']
            if scale <= 0:
                raise ValueError('Missing input quantisation scale')
            limits = np.iinfo(dtype)
            x = np.clip(np.rint(x / scale + zero),
                        limits.min, limits.max).astype(dtype)
        self.itp.set_tensor(self.ins['index'], x[None].astype(dtype))
        t2 = time.perf_counter_ns()
        self.itp.invoke()
        t3 = time.perf_counter_ns()
        y = self.itp.get_tensor(self.out['index'])[0].astype(np.float32)
        if np.issubdtype(self.out['dtype'], np.integer):
            scale, zero = self.out['quantization']
            y = scale * (y - zero)
        # The fixed FP32 export ends in Softmax; the UINT8 export does not.
        if self.kind == 'uint8':
            y = np.exp(y - y.max())
            y = y / y.sum()
        index = int(np.argmax(y))
        score = float(y[index])
        t4 = time.perf_counter_ns()
        times = [t0, t1, t2, t3, t4]
        names = ['decode_ms', 'preprocess_ms', 'invoke_ms', 'postprocess_ms']
        result = {n: (times[i+1] - times[i]) / 1e6
                  for i, n in enumerate(names)}
        result.update(total_ms=(t4-t0)/1e6, top1_index=index,
                      top1_label=self.labels[index], top1_score=score)
        return result

if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--kind', choices=HASHES, default='fp32')
    p.add_argument('--image', default='test_images/dog.jpg')
    args = p.parse_args()
    model = Model(args.kind)
    print('Input:', model.ins['shape'], model.ins['dtype'],
          model.ins['quantization'])
    print('Output:', model.out['shape'], model.out['dtype'],
          model.out['quantization'])
    print('Load and allocation ms:', model.load_ms)
    print(model.run(ROOT / args.image))
