

class _Calc :
    def __init__  (self, a  = 0, b = 0):
        self.a = a 
        self.b = b
    
    def add (self):
        return self.a + self.b
    def sub (self):
        return self.a - self.b          
    def mul (self):
        return self.a * self.b  
    def div (self):     
        if self.b != 0 :
            return self.a / self.b  
        else:
            return None
    def display (self):
        print("a = ", self.a)
        print("b = ", self.b)
        print("a + b = ", self.add())
        print("a - b = ", self.sub())
        print("a * b = ", self.mul())
        print("a / b = ", self.div())
    def divv(self) :
        if self.b != 0 :
            return self.a // self.b  
        else:
            return None
    def mod (self):
        if self.b != 0 :
            return self.a % self.b  
        else:
            return None
    def power (self):
        return self.a ** self.b 

if __name__ == "__main__":
    c = _Calc(10,3)
    c.display()
    print("a // b = ", c.divv())
    print("a % b = ", c.mod())
    print("a ** b = ", c.power())
    print("End of Calc")
    print("----- Formation Test -----")
    print(5 //2)
    print(5/2)
    print(5 % 2)
    print(5 ** 2)
    print(2 ** 5)