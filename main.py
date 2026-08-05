import sys
import os
import re   #  regex  
import pandas as pd # pandas 
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton, QFileDialog,
    QTableWidget, QTableWidgetItem, QLabel, QMessageBox
)
from PyQt5.QtGui import QColor


def extract_power_avg_dbm_from_log(log_path):
    with open(log_path, 'r') as f:
        content = f.read()

    sections = re.findall(r'(\d+\..*?)_{3,}(.*?)(?=\n\d+\.|\Z)', content, re.DOTALL)
    results = []
    target = 10
    g = "TX_POWER_DBM"
    for section_name, section in sections:
        
        
        
       
            
        
        match = re.search(r'TX_POWER_DBM\s*:\s*([\d\.\-]+)\s*dBm', section)

        if match:
            target = float(match.group(1))
            print(f"TX_POWER_DBM = {target} dBm")
        
        if 'POWER_AVG_DBM' in section  or 'POWER_DBM_RMS_AVG_S1' in section:
            matches = re.findall(r'POWER_AVG_DBM\s+:\s+([-+]?\d*\.?\d+)\s+([\w%]+)\s+\((.*?)\)', section)
            for value, unit, limits in matches:
                limits_split = [float(x.strip()) for x in limits.split(',') if x.strip()]
                low, high = (limits_split + [None, None])[:2]
                delta = float(value) - low if low is not None else 0
                results.append({
                    'step': section_name.strip(),
                    'target' :  target,
                    
                    'Tunisie Golden1': float(value),
                  
                   
                    'Tunisie Golden2': float(value),
                    'delta2': float(value) - high if high is not None else 0
                })
        
        # if  'POWER_DBM_RMS_AVG_S1' in section:
        #     matches = re.findall(r'POWER_DBM_RMS_AVG_S1\s+:\s+([-+]?\d*\.?\d+)\s+([\w%]+)\s+\((.*?)\)', section)
        #     for value, unit, limits in matches:
        #         limits_split = [float(x.strip()) for x in limits.split(',') if x.strip()]
        #         low, high = (limits_split + [None, None])[:2]
        #         delta = float(value) - low if low is not None else 0
        #         results.append({
        #             'step': section_name.strip(),
        #             'target' :  target,
                    
        #             'Tunisie Golden1': float(value),
                  
                   
        #             'Tunisie Golden2': float(value),
        #             'delta2': float(value) - high if high is not None else 0
        #         })
        
    return results


class LogAnalyzer(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Log POWER_AVG_DBM Extractor - Multi File")
        self.setGeometry(100, 100, 1000, 600)
        self.layout = QVBoxLayout()
        self.label = QLabel("Upload log files to extract POWER_AVG_DBM values")
        self.layout.addWidget(self.label)

        self.button = QPushButton("Load Log Files")
        self.button.clicked.connect(self.load_log_files)
        self.layout.addWidget(self.button)

        self.table = QTableWidget()
        self.layout.addWidget(self.table)

        self.save_button = QPushButton("Export to Excel")
        self.save_button.clicked.connect(self.save_to_excel)
        self.save_button.setEnabled(False)
        self.layout.addWidget(self.save_button)

        self.setLayout(self.layout)
        self.all_data = []

    def load_log_files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Select Log Files", "", "Log Files (*.log *.txt)")
        if paths:
            self.label.setText(f"{len(paths)} files loaded")
            self.all_data.clear()
            for path in paths:
                file_data = extract_power_avg_dbm_from_log(path)
                for entry in file_data:
                    entry['fichier 2'] = os.path.basename(path)
                    self.all_data.append(entry)
            if not self.all_data:
                QMessageBox.warning(self, "No Data", "No POWER_AVG_DBM values found in the selected files.")
            self.populate_table()

    def populate_table(self):
        headers = ['fichier 2','step', 'target', 'Tunisie Golden1'
                   , 'Tunisie Golden2', 'delta2']
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.setRowCount(len(self.all_data))

        for row, entry in enumerate(self.all_data):
            self.table.setItem(row, 0, QTableWidgetItem(entry['fichier 2']))
            self.table.setItem(row, 1, QTableWidgetItem(entry['step']))
            self.table.setItem(row, 2, QTableWidgetItem(str(entry['target'])))

            tg1 = QTableWidgetItem(str(entry['Tunisie Golden1']))
            tg1.setForeground(QColor('green'))
            self.table.setItem(row, 3, tg1)

            delta_item = QTableWidgetItem(str(entry['delta2']))
            delta_item.setForeground(QColor('green') if entry['delta2'] >= 0 else QColor('red'))
            self.table.setItem(row, 4, delta_item)

          

            tg2 = QTableWidgetItem(str(entry['Tunisie Golden2']))
            tg2.setForeground(QColor('green'))
            self.table.setItem(row, 6, tg2)

            delta2_item = QTableWidgetItem(str(entry['delta2']))
            delta2_item.setForeground(QColor('green') if entry['delta2'] >= 0 else QColor('red'))
            self.table.setItem(row, 7, delta2_item)

        self.save_button.setEnabled(True)

    def save_to_excel(self):
        save_path, _ = QFileDialog.getSaveFileName(self, "Save Excel File", "", "Excel Files (*.xlsx)")
        if save_path:
            df = pd.DataFrame(self.all_data)
            df = df[['fichier 2',  'step' , 'target', 'Tunisie Golden1',
                     'Tunisie Golden2', 'delta2']]
            df.rename(columns={'delta2': 'delta'}, inplace=True)
            df.to_excel(save_path, index=False)
            QMessageBox.information(self, "Saved", f"Excel file saved to:\n{save_path}")


if __name__ == "__main__":
    app = QApplication(sys.argv)

    # Load style.qss if available
    if os.path.exists("style.qss"):
        with open("style.qss", "r") as f:
            app.setStyleSheet(f.read())

    window = LogAnalyzer()
    window.show()
    sys.exit(app.exec_())
