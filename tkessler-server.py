"""TCP server for the Assignment 8 smart-house queries."""

# Load networking, database, and time tools.
import getpass
import os
import socket
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

# Read the database URLs without displaying them.
DATABASES = {
    "local": os.getenv("LOCAL_DATABASE_URL") or getpass.getpass("Your database URL (the second URL): "),
    "peer": os.getenv("PEER_DATABASE_URL") or getpass.getpass("Teammate's database URL (the first URL): "),
}

# Set the table names, column names, sharing time, and house labels.
TABLES = {
    "local": "IoT Data_virtual_virtual",
    "peer": "Data_virtual_virtual",
}
COLUMNS = {
    "timestamp": None,
    "device_id": None,
    "value": None,
    "unit": None,
}
SHARING_STARTED_AT = None  # Example: "2026-11-20T15:30:00-08:00"
LOCAL_HOUSE = "House A"
PEER_HOUSE = "House B"

# Map each DataNiz device ID to its house, device type, and measurement unit.
DEVICE_METADATA = {}

# Confirm electricity rows are interval energy in kWh, not watts or cumulative readings.
ELECTRICITY_ROWS_ARE_INTERVAL_KWH = False
PACIFIC = ZoneInfo("America/Los_Angeles")

# Match client requests to the query handlers below.
SUPPORTED_QUERIES = {
    "what is the average moisture inside our kitchen fridges in the past hours, week and month?": "moisture",
    "what is the average water consumption per cycle across our smart dishwashers in the past hour, week and month?": "water",
    "which house consumed more electricity in the past 24 hours, and by how much?": "electricity",
}


# Convert the configured sharing start time to UTC.
def parse_sharing_time():
    if not SHARING_STARTED_AT:
        return None
    sharing_time = datetime.fromisoformat(SHARING_STARTED_AT)
    if sharing_time.tzinfo is None:
        raise ValueError("SHARING_STARTED_AT must include a timezone offset.")
    return sharing_time.astimezone(timezone.utc)


# List settings that still need values before queries can run.
def setup_problems():
    problems = []
    missing_columns = [name for name, column in COLUMNS.items() if not column]
    if missing_columns:
        problems.append("set column names for " + ", ".join(missing_columns))
    if not DEVICE_METADATA:
        problems.append("add DataNiz device IDs, house names, types, and units to DEVICE_METADATA")
    if not SHARING_STARTED_AT:
        problems.append("set SHARING_STARTED_AT with its timezone")
    if not ELECTRICITY_ROWS_ARE_INTERVAL_KWH:
        problems.append("confirm electricity readings are interval kWh and set ELECTRICITY_ROWS_ARE_INTERVAL_KWH = True")
    return problems


# Fetch matching records from one PostgreSQL database.
def fetch_records(database, start, end, kinds, house=None):
    devices = [
        device_id
        for device_id, info in DEVICE_METADATA.items()
        if info["kind"] in kinds and (house is None or info["house"] == house)
    ]
    if not devices:
        return []

    try:
        from psycopg import connect, sql
    except ImportError as error:
        raise RuntimeError('Install the PostgreSQL driver with: pip install "psycopg[binary]"') from error

    table_parts = TABLES[database].split(".")
    table_identifier = sql.Identifier(*table_parts)
    query = sql.SQL(
        "SELECT {device}, {timestamp}, {value}, {unit} "
        "FROM {table} WHERE {timestamp} >= %s AND {timestamp} < %s "
        "AND {device} = ANY(%s)"
    ).format(
        device=sql.Identifier(COLUMNS["device_id"]),
        timestamp=sql.Identifier(COLUMNS["timestamp"]),
        value=sql.Identifier(COLUMNS["value"]),
        unit=sql.Identifier(COLUMNS["unit"]),
        table=table_identifier,
    )

    with connect(DATABASES[database]) as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (start, end, devices))
            rows = cursor.fetchall()

    results = []
    for device_id, timestamp, value, unit in rows:
        info = DEVICE_METADATA[device_id]
        results.append({
            "device_id": device_id,
            "timestamp": timestamp,
            "value": float(value),
            "unit": unit or info["unit"],
            "house": info["house"],
            "kind": info["kind"],
            "stored_in": database,
        })
    return results


# Combine local records with the peer's missing pre-sharing records.
def records_for_window(start, end, kinds):
    """Use local data, then fetch the peer's missing pre-sharing history."""
    sharing_time = parse_sharing_time()
    rows = fetch_records("local", start, end, kinds)
    if start < sharing_time:
        historical_end = min(end, sharing_time)
        rows.extend(fetch_records("peer", start, historical_end, kinds, PEER_HOUSE))
    return rows


# Calculate the arithmetic mean of a list of readings.
def average(values):
    return sum(values) / len(values) if values else None


# Convert supported water units to US gallons.
def water_in_gallons(value, unit):
    unit = unit.strip().casefold()
    if unit in {"gal", "gallon", "gallons"}:
        return value
    if unit in {"l", "liter", "liters", "litre", "litres"}:
        return value * 0.264172
    raise ValueError(f"Unsupported water unit: {unit}")


# Calculate moisture or per-cycle water averages for each time window.
def period_averages(kind, periods, now):
    output = []
    for label, start in periods:
        rows = records_for_window(start, now, {kind})
        if kind == "dishwasher_water_per_cycle":
            values = [water_in_gallons(row["value"], row["unit"]) for row in rows]
            unit = "gallons per cycle"
        else:
            values = [row["value"] for row in rows]
            unit = "% relative humidity"
        result = average(values)
        output.append(f"{label}: {result:.2f} {unit}" if result is not None else f"{label}: no data")
    return "\n".join(output)


# Compare the two houses' energy totals over the past 24 hours.
def electricity_result(now):
    rows = records_for_window(now - timedelta(hours=24), now, {"electricity"})
    totals = {LOCAL_HOUSE: 0.0, PEER_HOUSE: 0.0}
    for row in rows:
        unit = row["unit"].strip().casefold()
        if unit in {"kwh", "kilowatt-hour", "kilowatt-hours"}:
            amount = row["value"]
        elif unit in {"wh", "watt-hour", "watt-hours"}:
            amount = row["value"] / 1000
        else:
            raise ValueError(f"Electricity unit {row['unit']} is not an energy unit; convert readings to interval kWh first.")
        totals[row["house"]] += amount

    local, peer = totals[LOCAL_HOUSE], totals[PEER_HOUSE]
    if local == peer:
        return f"Both houses used {local:.2f} kWh in the past 24 hours."
    higher, lower = (LOCAL_HOUSE, PEER_HOUSE) if local > peer else (PEER_HOUSE, LOCAL_HOUSE)
    return f"{higher} used more: {totals[higher]:.2f} kWh, which is {abs(local - peer):.2f} kWh more than {lower}."


# Validate a query, run its calculation, and format the result.
def process_query(query):
    query_type = SUPPORTED_QUERIES.get(" ".join(query.split()).casefold())
    if query_type is None:
        return "Sorry, this query cannot be processed. Please try one of the supported queries."

    problems = setup_problems()
    if problems:
        return "Server setup is incomplete:\n- " + "\n- ".join(problems)

    now = datetime.now(timezone.utc)
    if query_type == "moisture":
        kind = "fridge_moisture"
    elif query_type == "water":
        kind = "dishwasher_water_per_cycle"
    else:
        result = electricity_result(now)
        return result + "\nAs of " + now.astimezone(PACIFIC).strftime("%Y-%m-%d %I:%M %p %Z")

    periods = [
        ("Past hour", now - timedelta(hours=1)),
        ("Past week", now - timedelta(days=7)),
        ("Past month", now - timedelta(days=30)),
    ]
    return period_averages(kind, periods, now) + "\nAs of " + now.astimezone(PACIFIC).strftime("%Y-%m-%d %I:%M %p %Z")


# Read and answer multiple query lines from one client.
def serve_client(connection):
    reader = connection.makefile("r", encoding="utf-8")
    writer = connection.makefile("w", encoding="utf-8")
    for query in reader:
        try:
            response = process_query(query.strip())
        except Exception as error:
            response = f"Could not process query: {error}"
        writer.write(response + "\n")
        writer.flush()


# Listen for client connections and pass them to the query handler.
def main():
    port = int(input("Port to listen on: "))
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("", port))
        server.listen()
        print(f"Server listening on port {port}")
        while True:
            connection, address = server.accept()
            print(f"Client connected: {address}")
            with connection:
                serve_client(connection)


# Run the server when this file is started directly.
if __name__ == "__main__":
    main()
