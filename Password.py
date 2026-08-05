import string, secrets, os
from tkinter import Tk, Label, Button, Entry, StringVar, IntVar, Checkbutton, messagebox, OptionMenu

class Generator:
    @staticmethod
    def generate_password(length=12, strength="medium"):
        if strength == "weak":
            characters = string.ascii_lowercase
        elif strength == "medium":
            characters = string.ascii_letters + string.digits
        else:  # strong
            characters = string.ascii_letters + string.digits + string.punctuation
        return ''.join(secrets.choice(characters) for _ in range(length))

if __name__ == "__main__":
    root = Tk()
    root.title("Password Generator")
    root.geometry("400x350")
    root.resizable(False, False)

    password_var = StringVar()
    entry = Entry(root, textvariable=password_var, width=30, font=("Arial", 12), state="readonly")
    entry.pack(pady=10)

    result_var = StringVar()
    result_label = Label(root, textvariable=result_var, font=("Arial", 12))
    result_label.pack(pady=10)

    # Strength choice
    strength_var = StringVar(value="medium")
    Label(root, text="Select Password Strength:").pack()
    strength_menu = OptionMenu(root, strength_var, "weak", "medium", "strong")
    strength_menu.pack(pady=5)

    def generate_and_show():
        password = Generator.generate_password(12, strength_var.get())
        password_var.set(password)
        result_var.set(password)
        with open("password.txt", "w") as f:
            f.write(password)
        messagebox.showinfo("Generated Password", password)

    genbtn = Button(root, text="Generate Password", command=generate_and_show)
    genbtn.pack(pady=20)

    root.mainloop()
