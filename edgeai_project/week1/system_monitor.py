
import psutil, time, json, paho.mqtt.client as mqtt

client = mqtt.Client()
client.connect("localhost", 1883, 60)

while True:
    cpu_temp = psutil.sensors_temperatures()['cpu_thermal'][0].current
    mem = psutil.virtual_memory().percent
    data = {"cpu_temp": cpu_temp, "mem_usage": mem}
    client.publish("pi/system", json.dumps(data))
    print(data)
    time.sleep(5)
