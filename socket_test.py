import socket
from pathlib import Path

from PIL import Image

HOST = "127.0.0.1"
PORT = 55355

PROJECT_DIR = Path(__file__).parent

SCREENSHOT_PATH = PROJECT_DIR / "artifacts" / "latest_observation.png"


def send_message(connection, message):
    """
    Send a length-prefixed message to BizHawk.
    """

    payload = message.encode("utf-8")

    header = f"{len(payload)} ".encode("ascii")

    connection.sendall(header + payload)


def receive_exact(connection, size):
    """
    Receive exactly the requested number of bytes.
    """

    chunks = []
    remaining = size

    while remaining > 0:

        chunk = connection.recv(remaining)

        if not chunk:
            raise ConnectionError("BizHawk closed the connection.")

        chunks.append(chunk)
        remaining -= len(chunk)

    return b"".join(chunks)


def receive_message(connection):
    """
    Read a length-prefixed message from BizHawk.
    """

    header = bytearray()

    while True:

        byte = connection.recv(1)

        if not byte:
            raise ConnectionError("Connection closed while reading header.")

        if byte == b" ":
            break

        if not byte.isdigit():
            raise ValueError("Invalid message header.")

        header.extend(byte)

        if len(header) > 10:
            raise ValueError("Message header is too long.")

    message_length = int(header)

    payload = receive_exact(connection, message_length)

    return payload.decode("utf-8")


def main():

    SCREENSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)

    print("Connecting to BizHawk...")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        # Allow the port to be reused after restarting the program
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        # Bind the server to the local address and port
        server.bind((HOST, PORT))

        # Start listening for incoming connections
        server.listen(1)

        print(f"Listening on {HOST}:{PORT}")
        print("Waiting for BizHawk...")
        # Wait until BizHawk connects
        connection, address = server.accept()

        with connection:
            connection.settimeout(10)
            print(f"BizHawk connected from: {address}")

            input("Load socket_bridge.lua in BizHawk, " "then press Enter...")

            # Test communication
            send_message(connection, "PING")

            response = receive_message(connection)

            print("Ping response:", response)

            # Execute one action
            send_message(connection, "STEP|1|4|Right,B")

            response = receive_message(connection)

            print("Step response:", response)

            parts = response.split("|", maxsplit=3)

            if len(parts) != 4 or parts[0] != "OK":
                raise RuntimeError(f"Unexpected response: {response}")

            sequence = int(parts[1])
            frame = int(parts[2])
            screenshot_path = Path(parts[3])

            print("Sequence:", sequence)
            print("Emulator frame:", frame)
            print("Screenshot:", screenshot_path)

            if not screenshot_path.exists():
                raise FileNotFoundError(screenshot_path)

            with Image.open(screenshot_path) as image:
                image.verify()

            with Image.open(screenshot_path) as image:
                print("Image dimensions:", image.size)

            # Stop the bridge
            send_message(connection, "QUIT")

            print("Shutdown response:", receive_message(connection))


if __name__ == "__main__":
    main()
