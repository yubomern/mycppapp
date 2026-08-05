
import random
import string
import secrets
import os
test = ["a", "b", "c"
        , "d", "e"
        , "f", "g"]

print(test)
print(len(test))
print(test[0])



class Singleton :


    def __new__(cls):
        if not hasattr(cls, 'instance'):
            cls.instance = super(Singleton, cls).__new__(cls)
        return cls.instance
    def __init__(self):
        self.value = random.randint(1, 100)
        print("Singleton init called, value =", self.value) 





ch = secrets.choice(string.ascii_letters + string.digits)
print("Random char : ", ch)

#ecxercice 

list1 =  ["vache", "souris", "levure", "bacterie"]
print(list1)
list_copy  = list1.copy()
print("Copy of list1 : ", list_copy)
print("Length of list1 : ", len(list1))
print(list1[0])

while len(list_copy) > 0 :
    elem = list_copy.pop(0)
    print("Element : ", elem)
    print("List now : ", list1)
print("End of List Chap")

print(list1)
print("Length of list1 : ", len(list1))

import matplotlib.pyplot as plt
import numpy as np
x = np.linspace(0, 10, 100)
y = np.sin(x)
plt.plot(x, y)
plt.title("Sine Wave")  

plt.xlabel("X-axis")
plt.ylabel("Y-axis")
plt.grid(True)
plt.show()
