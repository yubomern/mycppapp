import string  , os  , secrets, random
import math 
from tkinter import  * 
from tkinter.ttk import  *
import threading
import time
import uuid
class Generator:
    defualt_length = 12 
    @staticmethod
    def generate_token(length=16,strength="medium"):

        if strength == "weak":
            characters = string.ascii_lowercase
        elif strength == "medium":
            characters = string.ascii_letters + string.digits
        else:  # strong
            characters = string.ascii_letters + string.digits + string.punctuation
        token = ''.join(secrets.choice(characters) for _ in range(length))
        return token
    @staticmethod
    def generate_uuid():
        return str(uuid.uuid4())
    @staticmethod
    def save_to_file(data, filename="password.txt"):
        with open(filename, "w") as f:
            f.write(data)   
    

class App :
    def __init__(self, master):
        self.master = master
        master.title("Token Generator")
        master.geometry("400x300")
        master.resizable(False, False)


        self.token_var = StringVar()
        self.entry = Entry(master, textvariable=self.token_var, width=30, font=("Arial", 12), state="readonly")
        self.entry.pack(pady=10)

        self.result_var = StringVar()
        self.result_label = Label(master, textvariable=self.result_var, font=("Arial", 12))
        self.result_label.pack(pady=10)

        self.strength_var = StringVar(value="medium")
        Label(master, text="Select Token Strength:").pack()
        self.strength_menu = OptionMenu(master, self.strength_var, "weak", "medium", "strong")
        self.strength_menu.pack(pady=5)

        self.genbtn = Button(master, text="Generate Token", command=self.generate_and_show)
        self.genbtn.pack(pady=20)

    def generate_and_show(self):
        token = Generator.generate_token(12, self.strength_var.get())
        self.token_var.set(token)
        self.result_var.set(token)
        Generator.save_to_file(token, "token.txt")
        messagebox.showinfo("Generated Token", token)


if __name__ == "__main__":
    root = Tk()
    app = App(root)
    root.mainloop() 


