#CECS 327
#December 5, 2026
#Assignment 8 - Client Sever Program
#Client file
import socket
# includes socket(), .bind(), .accept(), .connect()
from query import Query1, Query2, Query3, check, sndMessage, receive

# prompt the user to input things from the server
#  the ip address, port number, and a message to send, display error message if wrong

def main():
    #make the sockets
    socketClient = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    socketClient.settimeout(60) #so i dont wait a long time

    # checking if the IP address is valid
    valid = True
    while True:
        ip = input("Enter the IP address: ")
        valid = True

        #checking if the IP address is valid
        parts = ip.split(".") # because ip's are written like 127.0.0.0
        if len(parts) != 4: # not valid!
            #print("Error! Please enter a valid IP address")
            valid = False
        else:
            for x in parts:
                if not x.isdigit() or int(x) > 255:
                    #print("Error! Please enter a valid IP address")
                    valid = False

        if not valid:
            print("Error! Please enter a valid IP address")
            continue

        break # is valid so break from the loop

        #now check if port is valid
    while True:
        portNumber = input("Enter the port number: ")

        if not portNumber.isdigit():
            print("Error! Please enter a valid port number")
        elif int(portNumber) < 1 or int(portNumber) > 65535:
            print("Error! Please enter a valid port number")
        else:  # port number is valid!
            portNumber = int(portNumber) #convert to an int
            break

  # NOW we try to connect
    try:
        socketClient.connect((ip, portNumber))
    except OSError as e:
        print("Error! Connection failed:", e)
        return

   #be able to send multiple messages to the server.

    print("Successfully connected to the server. Enter 'exit' to exit")
    #for the 3 questions
    print ("The 3 valid queries:")
    print (Query1)
    print (Query2)
    print (Query3)

    while True:
        message = input("Enter the message: ")

        if message.lower() == "exit":
            break # user wants to exit

        if check(message) is None:
            print("Sorry, this query cannot be processed. Please try one of the supported queries.")
            continue

        sndMessage(socketClient, message)  # A8: was socketClient.send()
        res = receive(socketClient)  # A8: was socketClient.recv(1024)

        if res is None:  # if its empty then there is no connection
            print("There is no connection")
            break

        print("The server response: ", res)  # A8: receive() already decodes it
    socketClient.close()  # close ittt

main()
