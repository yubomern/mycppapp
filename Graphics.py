import random
import string
import secrets
import os
import threading
import asyncio
import time
import sys
import subprocess
from tkinter import Tk, Label, Button, Entry, StringVar, messagebox,IntVar,Checkbutton
from tkinter import filedialog
from tkinter.ttk import  *


token = ""




class Generator :
    @staticmethod
    def generate_token(length=16):
        global token
        characters = string.ascii_letters + string.digits
        token = ''.join(secrets.choice(characters) for _ in range(length))
        result_label.setvar("result", token)
        with open("token.txt", "w") as f:
            f.write(token)  
            enttry.setvar("token", token)
        return token    
    



if __name__ == "__main__":
    curent_work = os.getcwd()
    root = Tk()
    root.title("Formation App")
    root.geometry("400x300")
    root.resizable(False, False)
    var =IntVar()
    var1 = IntVar()
    enttry = Entry(root, width=30)
    enttry.pack(pady=10)   
    enttry.setvar("token", token)
    enttry.focus()
    enttry.configure(font=("Arial", 12),state="disabled")


    genbtn = Button(root, text="Generate Token", command=lambda: messagebox.showinfo("Generated Token", Generator.generate_token(12)))
    genbtn.pack(pady=20)    
    chk = Checkbutton(root, text="Option 1", variable=var)
    chk.pack()
    chk1 = Checkbutton(root, text="Option 2", variable=var1)
    chk1.pack()
    result_label = Label(root, text=token)
    result_label.configure(font=("Arial", 12))
    result_label.setvar("result", token)
    
    result_label.pack(pady=10)  

    root.mainloop()
