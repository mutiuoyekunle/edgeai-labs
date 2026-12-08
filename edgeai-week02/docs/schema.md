# Week 3 - InfluxDB Data Schema

## 1. Measurements

### system_monitor
- Created by: Week 2 Python monitor
- Tags: device
- Allowed device value: edgeai
- Fields:
  - mem_percent: memory usage (%)
  - cpu_temp_c: CPU temperature (°C), optional
- Timestamp: Original publisher UTC timestamp

### system_monitor_nr
- Created by: Week 3 Node-RED flow
- Tags:
  - device: edgeai
  - source: node-red
- Fields:
  - mem_percent: memory usage (%)
  - cpu_temp_c: CPU temperature (°C), optional
- Timestamp: Original publisher UTC timestamp

## 2. Derived MQTT Output

- Topic: edgeai/edgeai/system_nr
- Additional properties:
  - source: node-red
  - over_temp_limit: Boolean derived from temperature

## 3. Series Count

[Prediction and verification to be completed]

## 4. Retention

- Bucket: cpu_data
- Configured retention: 7 days
- Actual retention verification: Pending

## 5. Storage and Export Plan

[To be completed after checking disk space]
