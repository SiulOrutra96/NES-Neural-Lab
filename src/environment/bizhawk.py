import socket
import subprocess
import time

from pathlib import Path

from PIL import Image


class BizHawkEnvironment:

    def __init__(self, host="127.0.0.1", port=55355, timeout=10, launch_bizhawk=True):
        self.host = host
        self.port = port
        self.timeout = timeout

        self.server = None
        self.connection = None

        self.sequence = 0
        self.bizhawk_process = None

        self.screenshot_path = Path(
            r"E:\Siul\Documentos\Experimentos\NES-Neural-Lab\artifacts\latest_observation.png"
        )

        self.bizhawk_exe = Path(r"E:\Siul\Juegos\Emulators\BizHawk\EmuHawk.exe")
        self.rom_path = Path(r"E:\Siul\Juegos\NES\Super Mario Bros-(1985).nes")
        self.lua_script = Path(
            r"E:\Siul\Documentos\Experimentos\NES-Neural-Lab\emulator\socket_bridge.lua"
        )

        self._connect(launch_bizhawk)

    def _launch_bizhawk(self):
        """Launch BizHawk with TCP socket support."""

        if not self.bizhawk_exe.exists():
            raise FileNotFoundError(f"BizHawk not found: {self.bizhawk_exe}")

        if not self.lua_script.exists():
            raise FileNotFoundError(f"Lua bridge not found: {self.lua_script}")

        command = [
            str(self.bizhawk_exe),
            str(self.rom_path),
            f"--socket_ip={self.host}",
            f"--socket_port={self.port}",
            f"--lua={self.lua_script}",
        ]

        print("Launching BizHawk...")

        self.bizhawk_process = subprocess.Popen(
            command, cwd=str(self.bizhawk_exe.parent)
        )

    def _connect(self, launch_bizhawk=True):
        """Create the TCP server and wait for BizHawk."""

        self.screenshot_path.parent.mkdir(parents=True, exist_ok=True)

        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        self.server.bind((self.host, self.port))
        self.server.listen(1)

        print(f"Listening on {self.host}:{self.port}")
        print("Waiting for BizHawk...")

        if launch_bizhawk:
            self._launch_bizhawk()

        # Wait until BizHawk connects.
        self.connection, address = self.server.accept()

        self.connection.settimeout(self.timeout)

        print(f"BizHawk connected from: {address}")

        try:
            if launch_bizhawk:
                input("Strat the game, " "then press Enter...")
            else:
                input("Load socket_bridge.lua in BizHawk, " "then press Enter...")

            # Verify that the Lua bridge is responding.
            self._send_message("PING")

            response = self._receive_message()

            if response != "PONG":
                raise ConnectionError(f"Unexpected response: {response}")

            print("BizHawk bridge is ready!")

        except Exception:
            self._close_sockets()
            raise

    def _send_message(self, message):
        """Send a length-prefixed message."""

        payload = message.encode("utf-8")
        header = f"{len(payload)} ".encode("ascii")

        self.connection.sendall(header + payload)

    def _receive_exact(self, size):
        """Receive exactly the requested number of bytes."""

        chunks = []
        remaining = size

        while remaining > 0:
            chunk = self.connection.recv(remaining)

            if not chunk:
                raise ConnectionError("BizHawk closed the connection.")

            chunks.append(chunk)
            remaining -= len(chunk)

        return b"".join(chunks)

    def _receive_message(self):
        """Receive a length-prefixed message."""

        header = bytearray()

        while True:
            byte = self.connection.recv(1)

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

        payload = self._receive_exact(message_length)

        return payload.decode("utf-8")

    def step(self, buttons=None, frames=4):
        """Execute an action and return the resulting observation."""

        if self.connection is None:
            raise RuntimeError("Environment is not connected.")

        if not isinstance(frames, int) or not 1 <= frames <= 600:
            raise ValueError("Frames must be an integer between 1 and 600.")

        buttons = buttons or []

        if not all(
            isinstance(button, str) and button and "," not in button
            for button in buttons
        ):
            raise ValueError("Invalid button list.")

        self.sequence += 1

        buttons_string = ",".join(buttons) if buttons else "-"

        command = f"STEP|{self.sequence}|{frames}|{buttons_string}"

        self._send_message(command)

        response = self._receive_message()

        parts = response.split("|", maxsplit=3)

        if len(parts) != 4 or parts[0] != "OK":
            raise RuntimeError(f"Unexpected response from BizHawk: {response}")

        sequence = int(parts[1])
        frame = int(parts[2])
        screenshot_path = Path(parts[3])

        if sequence != self.sequence:
            raise RuntimeError(
                f"Sequence mismatch: expected {self.sequence}, " f"received {sequence}."
            )

        if not screenshot_path.exists():
            raise FileNotFoundError(screenshot_path)

        with Image.open(screenshot_path) as image:
            image.verify()

        with Image.open(screenshot_path) as image:
            observation = image.copy()

        info = {
            "sequence": sequence,
            "frame": frame,
            "screenshot_path": screenshot_path,
        }

        return observation, info

    def _close_sockets(self):
        """Close the connection and server sockets."""

        if self.connection is not None:
            self.connection.close()
            self.connection = None

        if self.server is not None:
            self.server.close()
            self.server = None

    def close(self):
        """Stop the Lua bridge and close the TCP server."""

        if self.connection is None:
            self._close_sockets()
            return

        try:
            self._send_message("QUIT")

            response = self._receive_message()

            print("Shutdown response:", response)

        finally:
            self._close_sockets()

        print("BizHawk connection closed.")
