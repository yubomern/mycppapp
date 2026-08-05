import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
 
class Buzzer:
    def __init__(self, file, dir_doc):
        self.dir_doc = dir_doc
        self.file = file
        self.mesure = {"filename": [], "valuer": [], "unit": [], "time_test_second": [], "valuer_mV": []}
   
    def extract(self):
        for file_ in os.listdir(self.dir_doc):
            with open(f"{self.dir_doc}/{file_}", "r") as f:
                data = f.readline()
                while data:
                    if "valeur" in data:
                        parts = data.split(" ")
                        value_unit = parts[1].split(":")[1].strip()
                        value, unit = value_unit[:-2], value_unit[-2:]
 
                        value_dB = float(value)
                        # db = 20 log (v1/v2)
                        # log (v) = db /20  => v =   10 ** db/20
                        value_mV = 10 ** (value_dB / 20)  
                       
 
                        self.mesure["filename"].append(file_)
                        self.mesure["valuer"].append(value_dB)
                        self.mesure["unit"].append(unit)
                        self.mesure["valuer_mV"].append(value_mV)  
                    elif "Temps Test Buzzer" in data:
                        time_test = data.split(":")[1].strip()
                        self.mesure["time_test_second"].append(float(time_test[:-1]))
                    data = f.readline()
        return self.mesure
   
    def savetext(self):
        with open(self.file, "a+") as f:
            for k, v in self.mesure.items():
                mesures = ",".join(map(str, v))
                f.write(f"{k}: {mesures}\n")
   
    def save_to_excel(self, excel_file):
        df = pd.DataFrame(self.mesure)
        df.to_excel(excel_file, index=False)
   
    def plot_data(self):
        fig, ax1 = plt.subplots(figsize=(8, 5))
 
        # Plot dB values
        ax1.set_xlabel("Test Time (s)")
        ax1.set_ylabel("Value (dB)", color="tab:blue")
        ax1.bar(self.mesure["time_test_second"], self.mesure["valuer"], color="tab:blue", alpha=0.6, label="dB")
        ax1.tick_params(axis="y", labelcolor="tab:blue")
 
        # Create second y-axis for mV values
        ax2 = ax1.twinx()
        ax2.set_ylabel("Value (mV)", color="tab:red")
        ax2.plot(self.mesure["time_test_second"], self.mesure["valuer_mV"], color="tab:red", marker="o", linestyle="dashed", label="mV")
        ax2.tick_params(axis="y", labelcolor="tab:red")
 
        plt.title("Buzzer Test Results")
        fig.legend(loc="upper left", bbox_to_anchor=(0.15, 0.85))
        plt.grid()
        plt.show()
 
if __name__ == '__main__':
    curr = os.getcwd()
    curr_log = f"{curr}/logBuzzer"
    buz = Buzzer("log_file.txt", curr_log)
    buz.extract()
    buz.savetext()
    buz.save_to_excel("buzzer_results.xlsx")
    buz.plot_data()
 