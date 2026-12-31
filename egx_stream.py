import websocket
import json
import getpass

WS_URL = "wss://stream.egxapi.com/v2"

API_KEY = getpass.getpass("Enter EGXAPI key: ")

def on_open(ws):
    print("Connected to EGXAPI")

    auth_message = {
        "action": "auth",
        "key": API_KEY,
        "env": "paper"
    }

    ws.send(json.dumps(auth_message))
    print("Authentication request sent")


def on_message(ws, message):
    print("SERVER RESPONSE:")
    print(message)


def on_error(ws, error):
    print("ERROR:", error)


def on_close(ws, code, message):
    print("Connection closed:", code, message)


ws = websocket.WebSocketApp(
    WS_URL,
    on_open=on_open,
    on_message=on_message,
    on_error=on_error,
    on_close=on_close
)

ws.run_forever()