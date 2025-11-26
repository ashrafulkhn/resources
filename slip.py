"""
SLIP/RS-485 master helper

This module implements:
- SLIP encode/decode (0xC0 frame delimiters, 0xDB escapes)
- CRC16 XModem computation (init 0x0000, poly 0x1021)
- Frame builder: Address + payload + CRC16, then SLIP-encoded
- Serial send/receive helpers using pyserial with RS485 support
- Simple CLI to send an application command and wait for a response

Frame structure (per manual):
  0xC0 [ADDRESS:1] [PAYLOAD:variable] [CRC16:2] 0xC0

Application layer (one unit) layout used here (helpers):
  [CMD_ID:2] [LENGTH:2 (header included)] [STATUS:1] [DATA:variable]

Notes:
- CRC16 is computed over ADDRESS and PAYLOAD bytes (before CRC bytes).
- Default UART settings: 115200, 8N1, timeout 1.1s
- Default timeout window: 1100 ms (1.1s)
"""
from __future__ import annotations

import argparse
import struct
import time
from typing import List, Tuple, Optional

try:
    import serial
    from serial.rs485 import RS485Settings
except Exception:
    serial = None  # type: ignore


SLIP_END = 0xC0
SLIP_ESC = 0xDB
SLIP_ESC_END = 0xDC
SLIP_ESC_ESC = 0xDD


def crc16_xmodem(data: bytes) -> int:
    """Compute CRC16 XModem of data. Init=0x0000 poly=0x1021."""
    crc = 0x0000
    for b in data:
        crc ^= (b << 8)
        for _ in range(8):
            if (crc & 0x8000) != 0:
                crc = ((crc << 1) & 0xFFFF) ^ 0x1021
            else:
                crc = (crc << 1) & 0xFFFF
    return crc & 0xFFFF


def slip_encode(payload: bytes) -> bytes:
    out = bytearray()
    out.append(SLIP_END)  # start (also used to flush receiver)
    for b in payload:
        if b == SLIP_END:
            out.append(SLIP_ESC)
            out.append(SLIP_ESC_END)
        elif b == SLIP_ESC:
            out.append(SLIP_ESC)
            out.append(SLIP_ESC_ESC)
        else:
            out.append(b)
    out.append(SLIP_END)
    return bytes(out)


def slip_decode(stream: bytes) -> List[bytes]:
    """Decode raw stream into list of SLIP frames (payloads without CRC).

    Returns list of raw frame bodies (bytes between SLIP_END markers, after unescaping).
    """
    frames: List[bytes] = []
    buf = bytearray()
    in_frame = False
    i = 0
    while i < len(stream):
        b = stream[i]
        i += 1
        if b == SLIP_END:
            if in_frame:
                # end of frame
                frames.append(bytes(buf))
                buf.clear()
                in_frame = False
            else:
                # start of frame (flush)
                in_frame = True
                buf.clear()
            continue

        if not in_frame:
            # ignore bytes outside frames
            continue

        if b == SLIP_ESC:
            if i >= len(stream):
                # incomplete escape at end
                break
            nxt = stream[i]
            i += 1
            if nxt == SLIP_ESC_END:
                buf.append(SLIP_END)
            elif nxt == SLIP_ESC_ESC:
                buf.append(SLIP_ESC)
            else:
                # unknown escape sequence; append both
                buf.append(nxt)
        else:
            buf.append(b)

    return frames


def build_app_layer(cmd_id: int, data: bytes = b"", status: int = 0) -> bytes:
    """Build one application layer unit.

    cmd_id: 16-bit command id
    length: 16-bit length including header (cmd_id + length + status + data)
    status: 1 byte
    """
    header_len = 2 + 2 + 1
    length = header_len + len(data)
    return struct.pack(
        ">H H B", cmd_id & 0xFFFF, length & 0xFFFF, status & 0xFF
    ) + data


def build_frame(address: int, app_layers: List[bytes]) -> bytes:
    """Build full frame: ADDRESS + concatenated app_layers + CRC16 (big-endian)."""
    addr = bytes([address & 0xFF])
    payload = b"".join(app_layers)
    block = addr + payload
    crc = crc16_xmodem(block)
    crc_bytes = struct.pack(
        ">H", crc
    )
    return block + crc_bytes


def verify_frame_and_strip_crc(frame: bytes) -> Tuple[bool, Optional[bytes]]:
    """Verify CRC of a full frame (ADDRESS+PAYLOAD+CRC) and return (ok, ADDRESS+PAYLOAD).

    Expects frame without SLIP delimiters.
    """
    if len(frame) < 3:
        return False, None
    body = frame[:-2]
    recv_crc = struct.unpack(
        ">H", frame[-2:]
    )[0]
    calc = crc16_xmodem(body)
    return (calc == recv_crc), body


def parse_app_layers(payload: bytes) -> List[dict]:
    """Parse concatenated app layers from payload (excluding address)."""
    i = 0
    layers = []
    while i + 5 <= len(payload):
        cmd_id, length = struct.unpack(
            ">H H", payload[i : i + 4]
        )
        status = payload[i + 4]
        data_len = length - 5
        data = payload[i + 5 : i + 5 + data_len]
        layers.append({"cmd_id": cmd_id, "length": length, "status": status, "data": data})
        i += 5 + data_len
    return layers


class SlipSerial:
    def __init__(self, port: str, baudrate: int = 115200, timeout: float = 1.1, rs485: bool = True):
        if serial is None:
            raise RuntimeError("pyserial is required (pip install pyserial)")
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.rs485 = rs485
        self._s = serial.Serial(port=self.port, baudrate=self.baudrate, timeout=self.timeout)
        # try to enable RS485 driver control if available
        try:
            if hasattr(serial, "rs485") and rs485:
                # RTS used for TX enable on many adapters
                self._s.rs485_mode = RS485Settings()
        except Exception:
            # fall back silently; some platforms/adapters don't support rs485_mode
            pass

    def close(self):
        try:
            self._s.close()
        except Exception:
            pass

    def send_request(self, address: int, app_layers: List[bytes]):
        frame = build_frame(address, app_layers)
        slip = slip_encode(frame)
        # write raw slip bytes
        self._s.write(slip)
        self._s.flush()

    def receive_response(self, overall_timeout: float = 1.1) -> Optional[Tuple[int, bytes, List[dict]]]:
        """Read bytes until a complete SLIP frame is received or timeout.

        Returns tuple (address, payload_without_crc, parsed_app_layers) or None on timeout.
        """
        deadline = time.time() + overall_timeout
        buf = bytearray()
        while time.time() < deadline:
            chunk = self._s.read(1)
            if not chunk:
                continue
            buf.extend(chunk)
            # quick decode: try to extract frames
            frames = slip_decode(bytes(buf))
            if frames:
                # take the last complete frame
                raw = frames[-1]
                ok, body = verify_frame_and_strip_crc(raw)
                if not ok or body is None:
                    return None
                address = body[0]
                payload = body[1:]
                layers = parse_app_layers(payload)
                return address, payload, layers

        return None


def _hex_bytes(s: str) -> bytes:
    s = s.strip()
    if not s:
        return b""
    # support space separated hex or plain ascii
    if all(c in "0123456789abcdefABCDEF " for c in s):
        parts = s.split()
        if len(parts) == 1 and len(parts[0]) % 2 == 0:
            try:
                return bytes.fromhex(parts[0])
            except Exception:
                pass
        try:
            return bytes([int(p, 16) for p in parts])
        except Exception:
            pass
    # fallback to utf-8
    return s.encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description="Send SLIP/RS485 request to a slave and wait for response")
    parser.add_argument("--port", required=True, help="Serial port (e.g., COM3 or /dev/ttyUSB0)")
    parser.add_argument("--address", required=True, help="Slave address (hex or decimal)")
    parser.add_argument("--cmd", required=True, help="Command ID (hex, e.g., 0x4212)")
    parser.add_argument("--data", default="", help="Payload data (hex bytes or string)")
    parser.add_argument("--timeout", type=float, default=1.1, help="Overall response timeout in seconds (default 1.1)")
    args = parser.parse_args()

    port = args.port
    addr = int(args.address, 0)
    cmd = int(args.cmd, 0)
    data = _hex_bytes(args.data)

    app_layer = build_app_layer(cmd, data)

    s = SlipSerial(port, baudrate=115200, timeout=0.1, rs485=True)
    try:
        print(f"Sending cmd=0x{cmd:04X} to address=0x{addr:02X} on {port}")
        s.send_request(addr, [app_layer])
        resp = s.receive_response(overall_timeout=args.timeout)
        if resp is None:
            print("No response (timeout)")
            return
        r_addr, payload, layers = resp
        print(f"Received from address=0x{r_addr:02X}")
        for L in layers:
            print(f"  cmd=0x{L['cmd_id']:04X} status=0x{L['status']:02X} len={L['length']} data={L['data'].hex()}")
    finally:
        s.close()


if __name__ == "__main__":
    main()
