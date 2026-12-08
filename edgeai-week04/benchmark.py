"""Save raw timings and a repeatable run manifest; no network in timed work."""
import argparse
import csv
import importlib.metadata as md
import json
import math
import platform
import socket
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from inference import Model, ROOT, sha


def command(args):
    try:
        return subprocess.check_output(
            args, text=True,
            stderr=subprocess.DEVNULL, timeout=5
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return 'unavailable'


def temperature():
    try:
        return float(
            Path('/sys/class/thermal/thermal_zone0/temp').read_text()
        ) / 1000
    except (OSError, ValueError):
        return None


def stats(values):
    ordered = sorted(values)
    return dict(
        median=statistics.median(values),
        p90=ordered[math.ceil(.90 * len(values)) - 1],
        p95=ordered[math.ceil(.95 * len(values)) - 1]
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--kind', choices=['fp32', 'uint8'], required=True)
    p.add_argument('--runs', type=int, default=200)
    p.add_argument('--warmup', type=int, default=10)
    p.add_argument('--threads', type=int, default=1)
    p.add_argument('--seconds', type=float, default=0)
    p.add_argument('--note', required=True,
                   help='Cooling, ambient conditions, and background workload')

    args = p.parse_args()

    if args.runs < 1 or args.warmup < 0 or args.threads < 1 or args.seconds < 0:
        p.error('Use positive runs/threads and non-negative warmup/seconds')

    data = list(csv.DictReader((ROOT / 'dataset.csv').open()))

    if not data:
        raise ValueError('dataset.csv is empty')

    for row in data:
        row['label_index'] = int(row['label_index'])
        if not 0 <= row['label_index'] < 1001:
            raise ValueError('Label index outside model output range')

    started = datetime.now(timezone.utc)
    run_id = started.strftime('%Y%m%dT%H%M%S%fZ') + '_' + args.kind
    target = ROOT / 'runs' / run_id
    target.mkdir(parents=True)

    before = dict(
        temp_c=temperature(),
        throttled=command(['vcgencmd', 'get_throttled'])
    )

    model = Model(args.kind, args.threads)
    first = model.run(ROOT / data[0]['image'])

    for i in range(args.warmup):
        model.run(ROOT / data[i % len(data)]['image'])

    rows = []
    start = time.perf_counter()

    while len(rows) < args.runs or time.perf_counter() - start < args.seconds:
        item = data[len(rows) % len(data)]
        result = model.run(ROOT / item['image'])

        result.update(
            sample=len(rows) + 1,
            image=item['image'],
            expected_index=item['label_index'],
            elapsed_s=time.perf_counter() - start,
            temp_c=temperature()
        )

        rows.append(result)

    wall_s = time.perf_counter() - start

    after = dict(
        temp_c=temperature(),
        throttled=command(['vcgencmd', 'get_throttled'])
    )

    # Evaluate each listed image once, outside the benchmark window.
    evaluation = []

    for item in data:
        r = model.run(ROOT / item['image'])

        evaluation.append(dict(
            image=item['image'],
            expected=item['label_index'],
            predicted=r['top1_index'],
            score=r['top1_score'],
            correct=r['top1_index'] == item['label_index']
        ))

    fields = [
        'decode_ms',
        'preprocess_ms',
        'invoke_ms',
        'postprocess_ms',
        'total_ms'
    ]

    summary = {
        key: stats([r[key] for r in rows])
        for key in fields
    }

    summary['throughput_hz'] = len(rows) / wall_s
    summary['accuracy'] = sum(r['correct'] for r in evaluation) / len(evaluation)
    summary['evaluation_images'] = len(evaluation)

    if args.seconds >= 120:
        summary['first_minute_total_p95_ms'] = stats(
            [r['total_ms'] for r in rows if r['elapsed_s'] <= 60]
        )['p95']

        summary['last_minute_total_p95_ms'] = stats(
            [r['total_ms'] for r in rows if r['elapsed_s'] >= wall_s - 60]
        )['p95']

    hardware = Path('/proc/device-tree/model')

    manifest = dict(
        run_id=run_id,
        ts=started.isoformat(),
        device=socket.gethostname().lower().replace(' ', '-'),
        kind=args.kind,
        model_sha256=model.digest,
        model_bytes=model.path.stat().st_size,
        labels_sha256=sha(ROOT / 'labels.txt'),
        dataset_sha256=sha(ROOT / 'dataset.csv'),
        images=[
            dict(file=r['image'], sha256=sha(ROOT / r['image']))
            for r in data
        ],
        scripts={
            f: sha(ROOT / f)
            for f in ['inference.py', 'benchmark.py']
        },
        hardware=hardware.read_text().strip('\0')
        if hardware.exists() else platform.machine(),
        os=platform.platform(),
        python=platform.python_version(),
        os_release=Path('/etc/os-release').read_text(),
        packages={
            n: md.version(n)
            for n in ['ai-edge-litert', 'numpy', 'Pillow']
        },
        pip_freeze=command([sys.executable, '-m', 'pip', 'freeze']),
        containers=command(['docker', 'ps', '--format', '{{.Names}} {{.Image}}']),
        method=dict(
            timer='perf_counter_ns',
            quantiles='nearest rank',
            runs_requested=args.runs,
            runs_measured=len(rows),
            first_inference_excluded=1,
            warmup_discarded=args.warmup,
            minimum_seconds=args.seconds,
            wall_seconds=wall_s,
            image_order='dataset.csv order, repeated cyclically',
            threads=args.threads,
            delegate='disabled; built-in CPU kernels',
            preprocessing='RGB bilinear 224x224, (pixel-127.5)/127.5',
            timed='decode; resize/normalise/set_tensor; invoke; get/decode output',
            throughput='measured samples / timed loop wall duration',
            exclusions='model load, first inference, warmup, network, evaluation'
        ),
        note=args.note,
        before=before,
        after=after,
        startup=dict(
            load_allocate_ms=model.load_ms,
            first_inference=first,
            scope='warm OS process; excludes Python startup and imports'
        ),
        summary=summary,
        evaluation=evaluation
    )

    with (target / 'samples.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    (target / 'manifest.json').write_text(json.dumps(manifest, indent=2))

    print(json.dumps(summary, indent=2))
    print('Saved:', target)


if __name__ == '__main__':
    main()
