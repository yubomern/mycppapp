import threading
import  os 
import asyncio
import socket



class Server :


    def __init__(self):

        self.socket  = socket.socket(socket.AF_INET,socket.SOCK_STREAM )
        