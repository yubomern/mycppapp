import sys
import math
import csv
import serial
from datetime import datetime, timedelta
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QTextEdit, QLabel
from PyQt5.QtCore import QTimer

# --- Haversine distance ---
def haversine(lat1, lon1, lat2, lon2):
    R = 6371000  # meters
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    c = 2*math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R*c

# --- Parse NMEA latitude/longitude ---
def parse_nmea_latlon(lat_str, lat_dir, lon_str, lon_dir):
    lat = float(lat_str[:2]) + float(lat_str[2:])/60.0
    if lat_dir == 'S': lat = -lat
    lon = float(lon_str[:3]) + float(lon_str[3:])/60.0
    if lon_dir == 'W': lon = -lon
    return lat, lon

# --- GPS Device class ---
class GPSDevice:
    def __init__(self, gps_id):
        self.gps_id = gps_id
        self.last_lat = None
        self.last_lon = None
        self.total_distance = 0.0
        self.increments_2min = 0
        self.last_increment_time = datetime.now()
        self.records = []

    def update_position(self, lat, lon):
        now = datetime.now()
        d = 0.0
        if self.last_lat is not None:
            d = haversine(self.last_lat, self.last_lon, lat, lon)
            self.total_distance += d

        # 2-minute increment
        if now - self.last_increment_time >= timedelta(minutes=2):
            self.increments_2min += 1
            self.last_increment_time = now

        self.last_lat = lat
        self.last_lon = lon
        self.records.append({
            'time': now.isoformat(),
            'lat': lat,
            'lon': lon,
            'distance': self.total_distance,
            '2min_increment': self.increments_2min
        })
        return d

# --- PyQt5 App ---
class TrackerApp(QWidget):
    def __init__(self, serial_port="/dev/ttyUSB0", baudrate=9600):
        super().__init__()
        self.setWindowTitle("Scooter GPS Tracker")
        self.resize(500,400)
        self.layout = QVBoxLayout()
        self.setLayout(self.layout)

        self.label = QLabel("Log:")
        self.layout.addWidget(self.label)

        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.layout.addWidget(self.log)

        self.start_btn = QPushButton("Start Tracking")
        self.start_btn.clicked.connect(self.start_tracking)
        self.layout.addWidget(self.start_btn)

        self.export_btn = QPushButton("Export CSV")
        self.export_btn.clicked.connect(self.export_csv)
        self.layout.addWidget(self.export_btn)

        # Example: single scooter
        self.device = GPSDevice(1)

        self.timer = QTimer()
        self.timer.timeout.connect(self.read_gps)

        # Serial port setup
        try:
            self.ser = serial.Serial(serial_port, baudrate, timeout=1)
            self.log_msg(f"Serial port {serial_port} opened")
        except Exception as e:
            self.log_msg(f"Serial error: {e}")
            self.ser = None

    def log_msg(self, msg):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log.append(f"[{ts}] {msg}")

    def start_tracking(self):
        if self.ser is None:
            self.log_msg("No serial port available")
            return
        self.timer.start(1000)  # read GPS every 1 second
        self.log_msg("Started tracking")

    def read_gps(self):
        if self.ser.in_waiting == 0:
            return
        line = self.ser.readline().decode(errors='ignore').strip()
        if line.startswith('$GPRMC'):
            parts = line.split(',')
            if parts[2] == 'A':  # valid fix
                lat, lon = parse_nmea_latlon(parts[3], parts[4], parts[5], parts[6])
                d = self.device.update_position(lat, lon)
                self.log_msg(f"Moved {d:.2f} m, total {self.device.total_distance:.2f} m, 2-min increments: {self.device.increments_2min}")

    def export_csv(self):
        filename = f"gps_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        with open(filename, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['gps_id','time','lat','lon','distance','2min_increment'])
            writer.writeheader()
            for rec in self.device.records:
                writer.writerow({'gps_id':self.device.gps_id, **rec})
        self.log_msg(f"CSV exported to {filename}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    # change serial_port to your GPS USB/COM port
    tracker = TrackerApp(serial_port="COM3", baudrate=9600)
    tracker.show()
    sys.exit(app.exec_())
