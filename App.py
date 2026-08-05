import string, secrets, os
from tkinter import Tk, Label, Button, Entry, StringVar, IntVar, Checkbutton, messagebox

class Generator:
    @staticmethod
    def generate_token(length=16):
        characters = string.ascii_letters + string.digits
        return ''.join(secrets.choice(characters) for _ in range(length))

if __name__ == "__main__":
    root = Tk()
    root.title("Formation App")
    root.geometry("400x300")
    root.resizable(False, False)

    token_var = StringVar()
    entry = Entry(root, textvariable=token_var, width=30, font=("Arial", 12), state="readonly")
    entry.pack(pady=10)

    result_var = StringVar()
    result_label = Label(root, textvariable=result_var, font=("Arial", 12))
    result_label.pack(pady=10)

    def generate_and_show():
        token = Generator.generate_token(12)
        token_var.set(token)
        result_var.set(token)
        with open("token.txt", "w") as f:
            f.write(token)
        messagebox.showinfo("Generated Token", token)

    genbtn = Button(root, text="Generate Token", command=generate_and_show)
    genbtn.pack(pady=20)

    var = IntVar()
    var1 = IntVar()
    chk = Checkbutton(root, text="Option 1", variable=var)
    chk.pack()
    chk1 = Checkbutton(root, text="Option 2", variable=var1)
    chk1.pack()

    root.mainloop()
