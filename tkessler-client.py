"""TCP client for the Assignment 8 smart-house queries."""

# Load the TCP networking tools.
import socket

# List the three queries the client accepts.
QUERIES = (
    "What is the average moisture inside our kitchen fridges in the past hours, week and month?",
    "What is the average water consumption per cycle across our smart dishwashers in the past hour, week and month?",
    "Which house consumed more electricity in the past 24 hours, and by how much?",
)


# Connect to the server, validate requests, and display its answers.
def main():
    address = input("Server IP address: ")
    port = int(input("Server port: "))

    try:
        with socket.create_connection((address, port)) as connection:
            reader = connection.makefile("r", encoding="utf-8")
            writer = connection.makefile("w", encoding="utf-8")
            while True:
                query = input("Enter a supported query, or type quit to exit: ")
                if query.strip().casefold() == "quit":
                    break
                normalized = " ".join(query.split()).casefold()
                if normalized not in {item.casefold() for item in QUERIES}:
                    print("Sorry, this query cannot be processed. Please try one of the supported queries.")
                    continue
                writer.write(query + "\n")
                writer.flush()
                print("Server result:")
                print(reader.readline().rstrip())
    except OSError as error:
        print(f"Could not connect to the server: {error}")


# Run the client when this file is started directly.
if __name__ == "__main__":
    main()
