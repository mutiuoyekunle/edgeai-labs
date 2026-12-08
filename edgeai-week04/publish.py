"""Publish one completed run using the existing Week 2 credentials."""
import argparse
import json
import os
import socket
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
import paho.mqtt.publish as mqtt_publish
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

p = argparse.ArgumentParser()
p.add_argument('manifest')
args = p.parse_args()
load_dotenv(Path.home()/'edgeai-week02'/'.env')
r = json.loads(Path(args.manifest).read_text())

def required(key):
    value = os.getenv(key)
    if not value:
        raise ValueError(f'Missing {key} in Week 2 .env')
    return value

s = r['summary']
fields = dict(
    invoke_median_ms=float(s['invoke_ms']['median']),
    invoke_p95_ms=float(s['invoke_ms']['p95']),
    total_median_ms=float(s['total_ms']['median']),
    total_p95_ms=float(s['total_ms']['p95']),
    throughput_hz=float(s['throughput_hz']),
    accuracy=float(s['accuracy']),
    evaluation_images=int(s['evaluation_images']),
    runs=int(r['method']['runs_measured']),
    run_id=r['run_id'],
    model_sha256=r['model_sha256']
)

for key in ['before','after']:
    temp = r[key]['temp_c']
    if temp is not None:
        fields[f'temp_{key}_c'] = float(temp)

payload = dict(
    schema='edgeai.week04.v1',
    device=r['device'],
    ts=r['ts'],
    model='mobilenet_v2',
    model_kind=r['kind'],
    **fields
)

# Preserve the original run timestamp so repeat writes are idempotent.
point = (
    Point('ai_benchmark_summary')
    .tag('device', r['device'])
    .tag('model', 'mobilenet_v2')
    .tag('model_kind', r['kind'])
    .time(datetime.fromisoformat(r['ts']))
)

for key, value in fields.items():
    point = point.field(key, value)

with InfluxDBClient(
    url='http://127.0.0.1:8086',
    token=required('INFLUX_TOKEN'),
    org=required('INFLUX_ORG')
) as db:
    db.write_api(write_options=SYNCHRONOUS).write(
        bucket=required('INFLUX_BUCKET'),
        org=required('INFLUX_ORG'),
        record=point
    )

print('InfluxDB write confirmed')

socket.setdefaulttimeout(15)

mqtt_publish.single(
    f"edgeai/{r['device']}/inference_bench",
    payload=json.dumps(payload),
    hostname='127.0.0.1',
    port=1883,
    qos=1,
    retain=False,
    auth=dict(
        username=required('MQTT_USER'),
        password=required('MQTT_PASS')
    )
)

print('MQTT publication confirmed')
