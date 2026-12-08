"""Connections shared by the Week 2 telemetry scripts."""
import os
import socket
from datetime import datetime, timezone
from pathlib import Path

import paho.mqtt.client as mqtt
from dotenv import load_dotenv
from influxdb_client import InfluxDBClient
from influxdb_client.client.write_api import SYNCHRONOUS

load_dotenv(Path(__file__).resolve().parent / ".env")
DEVICE = socket.gethostname().lower().replace(" ", "-")
ORG = os.getenv("INFLUX_ORG", "edgeai-lab")
BUCKET = os.getenv("INFLUX_BUCKET", "cpu_data")


def utc_now():
    return datetime.now(timezone.utc)


def setting(key):
    value = os.getenv(key, "")
    if not value or "CHANGE_ME" in value:
        raise RuntimeError(f"Set {key} in your .env file")
    return value


def influx_connection():
    return InfluxDBClient(
        url="http://127.0.0.1:8086",
        token=setting("INFLUX_TOKEN"),
        org=ORG,
        timeout=5000,
    )


def mqtt_connection(kind, report_status=False):
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"w02-{DEVICE}-{kind}",
    )
    client.username_pw_set(
        setting("MQTT_USER"), setting("MQTT_PASS")
    )
    if report_status:
        client.will_set(
            f"edgeai/{DEVICE}/status", "offline",
            qos=1, retain=True
        )
    client.reconnect_delay_set(min_delay=1, max_delay=30)
    client.connect("127.0.0.1", 1883, keepalive=30)
    client.loop_start()
    if report_status:
        send(
            client, f"edgeai/{DEVICE}/status",
            "online", retain=True
        )
    return client


def send(client, topic, message, retain=False):
    info = client.publish(topic, message, qos=1, retain=retain)
    info.wait_for_publish(timeout=5)
    if not info.is_published():
        raise RuntimeError("MQTT publish was not acknowledged")


def store(influx, point):
    influx.write_api(write_options=SYNCHRONOUS).write(
        bucket=BUCKET, org=ORG, record=point
    )
