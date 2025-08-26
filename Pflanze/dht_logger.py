import time
import board
import adafruit_dht
import sqlite3
import os
from datetime import datetime

DB_PATH = '/home/worker2/python_scripts/data/dht_data.db'

# Sensoren initialisieren
sensoren = {
    "Pflanze Schatten": adafruit_dht.DHT22(board.D4),
    "Pflanze Licht": adafruit_dht.DHT22(board.D24),
}

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS dht_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            sensor TEXT NOT NULL,
            temperature REAL,
            humidity REAL
        )
    ''')
    conn.commit()
    conn.close()

def log_to_db(timestamp, sensor, temperature, humidity):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO dht_readings (timestamp, sensor, temperature, humidity)
        VALUES (?, ?, ?, ?)
    ''', (timestamp, sensor, temperature, humidity))
    conn.commit()
    conn.close()

def read_and_log(sensor, name):
    try:
        temp = sensor.temperature
        hum = sensor.humidity
        if temp is not None and hum is not None:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"[{name}] {timestamp} - Temp: {temp:.1f}°C, LF: {hum:.1f}%")
            log_to_db(timestamp, name, temp, hum)
    except RuntimeError as e:
        print(f"[{name}] Fehler: {e}")

init_db()
print("Starte Messung...")

while True:
    for name, sensor in sensoren.items():
        read_and_log(sensor, name)
    time.sleep(60)
