# CECS 327 – Assignment 8: Distributed IoT System
 
Each teammate represents a separate house. Our system supports the three queries the assignment asks for. Each one of us has three virtual devices that send sensor readings once per minute. 
These readings go to dataNiz and into our own Neon database. 

## Files
| File | What it does |
|---|---|
| `client.py` | TCP client (from Assignment 5). Shows the 3 supported questions, rejects anything else, sends valid ones to the server and prints the answer. |
| `server.py` | TCP server (from Assignment 5). Receives a question, checks it, gets the answer from `database.py`, and sends it back. |
| `query.py` | Shared by client and server: the 3 questions, `check()` to match what was typed, and `sndMessage()` / `receive()`, which add and wait for an `<END>` marker so long answers arrive whole. |
| `config.json` | Settings: database connection strings, table names, both emails, and when sharing started. |

