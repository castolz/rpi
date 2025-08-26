from flask import Flask, render_template, request, send_from_directory
import sqlite3
import pandas as pd
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import os
from time import time
import psutil

app = Flask(__name__)

DB_PATH = '/home/worker2/python_scripts/data/dht_data.db'
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static')
GRAPH_TEMP_PATH = os.path.join(STATIC_DIR, 'temperature_graph.png')
GRAPH_HUM_PATH = os.path.join(STATIC_DIR, 'humidity_graph.png')

# Datenbank laden
def load_data():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT timestamp, sensor, temperature, humidity FROM dht_readings", conn)
    conn.close()
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    return df

# Zeitbereich filtern
def filter_data(df, period):
    now = datetime.now()
    if period == 'week':
        return df[df['timestamp'] > now - timedelta(weeks=1)]
    elif period == 'month':
        return df[df['timestamp'] > now - timedelta(days=30)]
    elif period == 'year':
        return df[df['timestamp'] > now - timedelta(days=365)]
    else:
        return df[df['timestamp'] > now - timedelta(days=1)]

# Plots erstellen
def generate_plots(df, period):
    if df.empty:
        print("Keine Daten zum Plotten verfügbar.")
        return

    plt.figure(figsize=(12, 5))
    for sensor in df['sensor'].unique():
        sensor_df = df[df['sensor'] == sensor]
        plt.plot(sensor_df['timestamp'], sensor_df['temperature'], label=f'{sensor} (°C)')
    plt.title(f'Temp – {period}')
    plt.xlabel('Time')
    plt.ylabel('Temp (°C)')
    plt.legend()
    plt.grid(True)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(GRAPH_TEMP_PATH)
    plt.close()

    plt.figure(figsize=(12, 5))
    for sensor in df['sensor'].unique():
        sensor_df = df[df['sensor'] == sensor]
        plt.plot(sensor_df['timestamp'], sensor_df['humidity'], label=f'{sensor} (%)')
    plt.title(f'Humidity – {period}')
    plt.xlabel('Time')
    plt.ylabel('Humidity (%)')
    plt.legend()
    plt.grid(True)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(GRAPH_HUM_PATH)
    plt.close()

# Letzte Messungen pro Sensor
def fetch_latest():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT sensor, timestamp, temperature, humidity
        FROM dht_readings
        WHERE (sensor, timestamp) IN (
            SELECT sensor, MAX(timestamp) FROM dht_readings GROUP BY sensor
        )
    """)
    results = cursor.fetchall()
    conn.close()
    return {row[0]: row[1:] for row in results}  # Dictionary mit Sensorname als Schlüssel


def get_system_status():
    cpu_temp = None
    load_avg = None
    mem_usage = None
    cpu_usage = None

    try:
        with open("/sys/class/thermal/thermal_zone0/temp", "r") as f:
            temp_raw = int(f.read())
            cpu_temp = temp_raw / 1000.0
        print(f"CPU-Temperatur gelesen: {cpu_temp}°C")
    except Exception as e:
        print(f"Fehler bei CPU-Temperatur: {e}")

    try:
        load_avg = os.getloadavg()[0]
        print(f"Load Average (1min): {load_avg}")
    except Exception as e:
        print(f"Fehler bei Load Average: {e}")

    try:
        mem = psutil.virtual_memory()
        mem_usage = mem.percent
        print(f"RAM-Auslastung: {mem_usage}%")
    except Exception as e:
        print(f"Fehler bei RAM-Auslastung: {e}")

    try:
        cpu_usage = psutil.cpu_percent(interval=0.5)
        print(f"CPU-Auslastung: {cpu_usage}%")
    except Exception as e:
        print(f"Fehler bei CPU-Auslastung: {e}")

    return cpu_temp, load_avg, mem_usage, cpu_usage


@app.route('/', methods=['GET'])
def index():
    period = request.args.get('period', 'day')
    view = request.args.get('view', 'temperature')

    # 🔐 Default-Werte definieren, um Fehler zu vermeiden
    cpu_temp = None
    load_avg = None
    latest = {}

    try:
        df = load_data()
        latest = fetch_latest()
        cpu_temp, load_avg, mem_usage, cpu_usage = get_system_status()
        df_filtered = filter_data(df, period)

        if not df_filtered.empty:
            generate_plots(df_filtered, period)
        else:
            for path in [GRAPH_TEMP_PATH, GRAPH_HUM_PATH]:
                plt.figure()
                plt.text(0.5, 0.5, 'Keine Daten im gewählten Zeitraum', ha='center', va='center')
                plt.axis('off')
                plt.savefig(path)
                plt.close()
    except Exception as e:
        print("Fehler im Index-Handler:", e)

    return render_template(
        'index.html',
        period=period,
        view=view,
        time=time,
        latest=latest,
        cpu_temp=cpu_temp,
        load_avg=load_avg,
        mem_usage=mem_usage,
        cpu_usage=cpu_usage
    )



@app.route('/temperature')
def temperature():
    return send_from_directory('static', 'temperature_graph.png')

@app.route('/humidity')
def humidity():
    return send_from_directory('static', 'humidity_graph.png')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
