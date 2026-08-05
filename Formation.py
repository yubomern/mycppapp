import os 
import threading
import asyncio
import time
import sys 
import random
import subprocess
import string 
import secrets
import shutil





class Generator :
    @staticmethod
    def generate_token(length=16):
        characters = string.ascii_letters + string.digits
        token = ''.join(secrets.choice(characters) for _ in range(length))
        return token    



current_time  = time.time()
print("Current Time : ", current_time)


def task (a,b) :
    print("Task started with args : ", a, b)
    time.sleep(2)
    print("Task ended with args : ", a, b)  




class Command :
    def __init__(self, command):
        self.command = command

    def execute(self,data=None):
        process = subprocess.Popen(self.command, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        stdout, stderr = process.communicate()
        if process.returncode == 0:
            print(f"Command '{self.command}' executed successfully.")
            print("Output:")

            print("Data passed to command:", data)
            if(not self.command.endswith("exe") and os.path.isfile(self.command)):
                print(stdout.decode())
                if data is not None:
                    data.append(self.command)
            #data.append(stdout.decode())
        else:
            print(f"Command '{self.command}' failed with return code {process.returncode}.")
            print("Error:", stderr.decode())


class Formation:
    _instance = None
    def __new__ (cls, *args, **kwargs):
        if not hasattr(cls, 'instance'):
            cls.instance = super(Formation, cls).__new__(cls)
        return cls.instance
    
    @staticmethod
    def getInstance():
        if Formation._instance is None:
            Formation._instance = Formation()
        return Formation._instance
    
    @classmethod
    def getInstance1(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    def __eq__(self, other):
        return self.a == other.a
    def __ne__(self, other):
        return self.a != other.a
    
    def __init__(self,a = 0):
        self.a = a
        print("Formation init called")
    
    def display(self):
        print("Formation display called")
        print(self.a)


class Lancer :
    def __init__(self):
        pass
    @staticmethod
    def lancer(cmd):
        print("Lancer called")
        cmd = Command(cmd)
        
        data = ["app.exe","reader.exe"]

        cmd.execute(data)
        print("Data after command execution:", data)
    
class LancerMultiCmd :
    def __init__(self, commands):
        self.commands = commands
    @staticmethod
    def lancer(self):
        threads = []
        data = []
        for cmd in self.commands:
            command = Command(cmd)
            thread = threading.Thread(target=command.execute, args=(data,))
            threads.append(thread)
            thread.start()

        for thread in threads:
            thread.join()
        
        print("Data after all command executions:", data)   

if  __name__ == "__main__":


    curent_work = os.getcwd()
    print("Current working directory : ", curent_work)
    print("List of files : ", os.listdir(curent_work))
    print(os.path.isdir("app.exe") )
    print(os.path.isfile("app.exe") )
    print(os.path.isdir("reader.exe") )
    print("reader.exe".endswith("exe"))

    lst_dires  = [d for d in os.listdir(curent_work) if   d.endswith("exe")]
    print("List of directories : ", lst_dires)
    if len(lst_dires) == 0 :
        print("No directories found")
        sys.exit(0)
    
    LancerMultiCmd.lancer(LancerMultiCmd(lst_dires))
    time.sleep(2)
    print("After lancer multi cmd")
    password = Generator.generate_token(12)
    print("Generated token : ", password)
    f1 = Formation(10)
    f1.display()
    f2 = Formation(20)
    f2.display()
    f1.display()
    print(f1 is f2)

    thread1 = threading.Thread(target=task, args=(1,2))
    thread2 = threading.Thread(target=task, args=(3,4))
    thread3 = threading.Thread(target=Lancer.lancer, args=("app.exe",))
    thread3.start()
    thread1.start()
    thread2.start()

    thread1.join()
    thread2.join()
    thread3.join()


    time_complte  = time.time()
    print("Time taken : ", time_complte - current_time)



    print("All tasks completed")