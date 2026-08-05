import sys
import math
import csv
from datetime import datetime, timedelta
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QPushButton, QTextEdit, QLabel
from PyQt5.QtCore import QTimer

# Haversine distance in meters
def haversine(lat1, lon1, lat2, lon2):
    R = 6371000  # meters
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    c = 2*math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R*c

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
        if self.last_lat is not None:
            d = haversine(self.last_lat, self.last_lon, lat, lon)
            self.total_distance += d
        else:
            d = 0.0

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

class TrackerApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Scooter GPS Tracker")
        self.resize(500, 400)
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

        # Example: 2 scooters
        self.devices = [GPSDevice(1), GPSDevice(2)]
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_positions)

    def log_msg(self, msg):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log.append(f"[{ts}] {msg}")

    def start_tracking(self):
        self.log_msg("Tracking started")
        self.timer.start(5000)  # update every 5 seconds (simulate GPS update)

    def update_positions(self):
        # Simulate GPS data (replace with real GPS read)
        import random
        for dev in self.devices:
            lat = 37.7749 + random.uniform(-0.0005,0.0005)  # simulate small movement
            lon = -122.4194 + random.uniform(-0.0005,0.0005)
            d = dev.update_position(lat, lon)
            self.log_msg(f"GPS {dev.gps_id}: moved {d:.2f} m, total {dev.total_distance:.2f} m, 2-min increments: {dev.increments_2min}")

    def export_csv(self):
        filename = f"gps_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        with open(filename, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['gps_id','time','lat','lon','distance','2min_increment'])
            writer.writeheader()
            for dev in self.devices:
                for rec in dev.records:
                    row = {'gps_id': dev.gps_id, **rec}
                    writer.writerow(row)
        self.log_msg(f"CSV exported to {filename}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    tracker = TrackerApp()
    tracker.show()
    sys.exit(app.exec_())
