from datetime import datetime ,timezone
import requests
import os
import random
import time

INGEST_URL = os.getenv("INGEST_URL", "http://localhost:8000")

rooms_text = os.getenv("ROOMS", "EC105,EC101,EC002")
ROOMS = []
for room in rooms_text.split(","):
    room = room.strip()
    if room:
        ROOMS.append(room)


INTERVAL_SECONDS = float(os.getenv("INTERVAL_SECONDS", "5"))

ROOM_CAPACITY = int(os.getenv("ROOM_CAPACITY", "60"))

occupancy = {room: 0 for room in ROOMS}
session = requests.Session()


def next_values(room):
    change = random.randint(-5,5)

    occupancy[room] = max (0, min(ROOM_CAPACITY, occupancy[room] + change))

    people = occupancy[room]
    temperature = round(20 + people * 0.05 + random.uniform(-0.3,0.3), 1)
    co2 = round(420 + people * 20 + random.uniform(-30, 30), 1)

    return {"temperature": temperature, "co2" : co2, "occupancy": float(people)}

def send(room, reading_type, value):

    reading = {
        "room" : room,
        "type" : reading_type,
        "value" : value,
        "ts" : datetime.now(timezone.utc).isoformat(),
    }

    try:
        response = session.post(f"{INGEST_URL}/readings", json=reading, timeout=2)
        print(f"{room} {reading_type}={value} -> {response.status_code}")
    except requests.RequestException as error:
        print(f"{room} {reading_type}: ingest-api unreachable ({error.__class__.__name__})")

def main():
    print(f"Simulating {len(ROOMS)} rooms -> {INGEST_URL} every {INTERVAL_SECONDS}s")
    while True:
        for room in ROOMS:
            for reading_type, value in next_values(room).items():
                # .items() (key, value): ("temperature", 21.3), ("co2", 650.0), ...
                send(room, reading_type, value)
        time.sleep(INTERVAL_SECONDS)

if __name__ == "__main__":
    main()