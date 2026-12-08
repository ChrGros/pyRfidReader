from machine import Pin
from utime import sleep
import rc522
import network
import socket
import json

pLed = Pin("LED", Pin.OUT)
rc522.selfTest()

SSID = "Obi-Wlan-Kenobi"
PASSWORD = "86095215657995072027"
led = Pin("LED", Pin.OUT)

wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORD)
while not wlan.isconnected():
    sleep(0.5)
print("IP:", wlan.ifconfig()[0])

MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json",
    ".png": "image/png",
    ".ico": "image/x-icon"
}

def send_file(conn, filepath):
    try:
        ext = "." + filepath.split(".")[-1]
        content_type = MIME_TYPES.get(ext, "application/octet-stream")
        
        with open(filepath, "rb") as f:
            conn.send(f"HTTP/1.1 200 OK\r\nContent-Type: {content_type}\r\nConnection: close\r\n\r\n".encode())
            # Dateien stückweise senden, um RAM zu sparen
            while True:
                chunk = f.read(1024)
                if not chunk:
                    break
                conn.sendall(chunk)
    except OSError:
        conn.send(b"HTTP/1.1 404 Not Found\r\nConnection: close\r\n\r\nDatei nicht gefunden")

addr = socket.getaddrinfo("0.0.0.0", 80)[0][-1]
s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(addr)
s.listen(1)

print("Init ready...")

while True:
    conn, _ = s.accept()
    req = conn.recv(1024).decode("utf-8", "ignore")
    
    # Erste Zeile der HTTP-Anfrage auslesen (z. B. "GET /style.css HTTP/1.1")
    first_line = req.split("\r\n")[0]
    parts = first_line.split(" ")
    path = parts[1] if len(parts) > 1 else "/"

    # 1. API-Endpunkte für Aktionen/Daten
    if path == "/api/led/on":
        pLed.value(1)
        payload = json.dumps({"led": "AN"})
        conn.send(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nConnection: close\r\n\r\n" + payload.encode())
    elif path == "/api/led/off":
        pLed.value(0)
        payload = json.dumps({"led": "AUS"})
        conn.send(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nConnection: close\r\n\r\n" + payload.encode())
    
    # 2. Statische Dateien aus dem Ordner /www ausliefern
    else:
        if path == "/":
            path = "/index.html"
        # Einfacher Schutz gegen Verzeichniswechsel (..)
        if ".." not in path:
            send_file(conn, "/www" + path)

    conn.close()

#    try:
#        sleep(1) # sleep 1sec
#        print("VersionReg: 0x%02X" % rc522.read_reg(0x37))
#    except KeyboardInterrupt:
#        break

    print("Finished.")
