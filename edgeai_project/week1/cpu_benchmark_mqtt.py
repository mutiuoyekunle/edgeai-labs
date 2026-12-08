
import numpy as np
import time
import json
import paho.mqtt.client as mqtt

broker = "localhost"
topic = "pi/benchmark"
client = mqtt.Client()
client.connect(broker, 1883, 60)

sizes = [500, 1000, 2000, 3000]
for size in sizes:
   A = np.random.rand(size, size)
   B = np.random.rand(size, size)
   start = time.time()
   _=A@B
   duration = time.time() - start
   result = {"matrix_size": size, "time_s": duration}
   print(result)
   client.publish(topic, json.dumps(result))

print("Benchmark complete. Results published to MQTT.")
