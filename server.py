#CECS 327
#Server file

import socket
from query import check, sndMessage, receive
import sys
import json

#ask port for listening
def main():
    # create a TCP network socket and save it in myTCP var
    myTCPSocket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # lecture notes
    # lets the port be used again=
    myTCPSocket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    while True:
        port = input("Please enter the port number of the server: ")

        # check if its a digit or not
        if not port.isdigit():
            print("Error! Please enter a valid port number")
        # if port == "": #not a valid number
        else:
            portNumCheck = int(port)
            if portNumCheck < 1 or portNumCheck > 65535:  # if number is out of range
                print("Error! Please enter a valid port number")
            else:  # port number is valid!
                break

    myTCPSocket.bind(('', portNumCheck)) #bind the socket
    myTCPSocket.listen(5)
    print ("Listening on the port ", portNumCheck)

    #3. the server should be able to handle multiple messages from the client
    #using the same socket // using an infinite loop
    while True:
        newSocket, addr = myTCPSocket.accept()

        while True: # the mesaages that are incoming
            message = receive(newSocket)
            if message is None: #then there is no connection
                break
            #print("Message received from client: ", message) # display the message
            #data = newSocket.recv(1024)

            queryCheck = check(message)
            if queryCheck == None:
                newMessage = "Error!"
            else:
                newMessage = "Query asked: " + queryCheck
            print("The message was received from the client: ", message)
            sndMessage(newSocket, newMessage)


        newSocket.close() # disconnecting the connection because we are done


main ()
