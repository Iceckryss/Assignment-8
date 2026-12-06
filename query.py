#CECS 327
#Assignment 8
# this is where i will have the 3 questions that is in the assignment since
# both the client and server use it

# the three queries || gobal variables
Query1 = "What is the average moisture inside our kitchen fridges in the past hours, week and month?"
Query2 = "What is the average water consumption per cycle across our smart dishwashers in the past hour, week and month?"
Query3 = "Which house consumed more electricity in the past 24 hours, and by how much?"

End_line = "<END>"

def easyText (text): # this function will clean up the text
    text =  text.lower().strip()
    text = text.replace(" ","")
    if text.endswith("?"):
        text = text[:-1]
    return text # we are done cleaning up

# this function will match the text the user typed to one of the three questions
def check(text):
    userInput = easyText(text)
    if userInput == easyText(Query1):
        return "fridge_moisture"
    elif userInput == easyText(Query2):
        return "dishwasher_water"
    elif userInput == easyText(Query3):
        return "electricity_compare"
    else:
        return None # it is none of the three questions

def sndMessage (sock, text):
    msg = text + End_line
    sock.sendall(msg.encode("utf-8")) # send everthin

def receive(sock):
   # msg = sock.recv(1024).decode("utf-8")
    data = ""
    while not data.endswith(End_line):
        piece = sock.recv(1024)
        if piece == b"":  # if empty then no connection
            return None
        data = data + piece.decode("utf-8")
    return data[:-len(End_line)]  # take the end marker off

