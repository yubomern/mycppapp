import threading

import threading

def even():#creating second function
    for i in range(0,20,2):
        print(i)
def odd():
    for i in range(1,20,2):
        print(i)



def calc(p):
    return 1 + 4 * p 
if __name__ =='__main__' :
    t1 = threading.Thread(target=calc,args=[1])
    # creating a thread for each function
    trd1 = threading.Thread(target=even)
    trd2 = threading.Thread(target=odd)

    trd1.start() # starting the thread 1 

    trd2.start() # starting the thread 2

    print('End')
  

    t1.start()


    t1.join()


