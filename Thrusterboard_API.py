import serial.tools.list_ports
import serial
import time
import numpy as np
import argparse
from serial.tools.list_ports_common import ListPortInfo


class ThrusterBoard:
    def __init__(self, port, baudrate=115200) -> None:
        self.ser = serial.Serial(port, baudrate, timeout=1)
        self.data = ""
        # self.mapping = [-2,1,-6,5,3,-8,-4,7]
        self.mapping = [1, 2, 3, 4, 5, 6, 7, 8]
        """
        Thruster config
        upper layer -> [1,3
                        5,7]
        Lower layer -> [2,4
                        6,8]
        """
        self.ratio_preset = [
            0, 0,  # 1,2
            0, 0,  # 3,4
            0, 0,  # 5,6
            0, 0,  # 7,8
        ]
        self.depth: float | None = None
        self.depth_log = []
        print("ok")

    def read(self) -> bytes:
        """Read data from thruster board

        Returns:
            bytes: data received from thruster board
        """
        temp = self.ser.readline()
        self.data = temp
        try:
            self.ser.flushInput()
            self.ser.flushOutput()
            decodeMSG = self.data.decode('utf-8')
            # remove \r\n
            decodeMSG = decodeMSG.replace('\r\n', '')
            depth = float(decodeMSG.split("P:")[1])
            if 1300 > depth > 0:
                self.depth_log.append(depth)
                if len(self.depth_log) > 2:
                    self.depth = np.mean(self.depth_log)
                    # clear
                    self.depth_log = []
            print("depth : ", self.depth)
        except Exception as e:
            print(e)
        return self.data

    def write(self, data: bytes) -> None:
        """Write data to thruster board

        Args:
            data (bytes): data to be sent to thruster board
        """
        self.ser.write(data)

    def _send_channel_bytes(self, channel_bytes: np.ndarray) -> bytes:
        """Send an 8-channel packet using the board firmware framing."""
        if len(channel_bytes) != 8:
            raise ValueError("channel_bytes must contain exactly 8 values")

        data_send = b'\xFF'
        for value in channel_bytes:
            data_send += int(np.clip(value, 0, 255)).to_bytes(1, 'little')
        data_send += b'\xAA'
        self.write(data_send)
        return self.read()

    def set_Thruster(self, power_matrix: np.array) -> bytes:
        """Set thruster power

        Args:
            power_matrix (np.array): 8x1 matrix of thruster power
            e.g forward -> np.array([1.0, 1.0, 1.0, 1.0,-1.0, -1.0, -1.0, -1.0])
        Returns:
            bytes: data received from thruster board
        """
        abs_mapping = np.abs(self.mapping) - 1
        after_mapping = power_matrix[abs_mapping]
        power_matrix = np.clip(after_mapping, -1, 1)
        channel_bytes = np.zeros(8, dtype=np.uint8)
        for i in range(8):
            sign = -1 if self.mapping[i] < 0 else 1
            output_power = (127 * power_matrix[i] * sign) + 128
            channel_bytes[i] = int(np.clip(output_power, 0, 255))

        return self._send_channel_bytes(channel_bytes)

    def set_servo_pwm(self, pwm_array_us: np.ndarray, pwm_min: int = 500, pwm_max: int = 2500) -> bytes:
        """Set all 8 channels using PWM in microseconds.

        The same firmware packet format is used (FF + 8 bytes + AA).
        PWM values are linearly mapped from [pwm_min, pwm_max] -> [0, 255].
        """
        if len(pwm_array_us) != 8:
            raise ValueError("pwm_array_us must contain exactly 8 values")
        if pwm_max <= pwm_min:
            raise ValueError("pwm_max must be greater than pwm_min")

        clipped = np.clip(pwm_array_us, pwm_min, pwm_max)
        scaled = np.round((clipped - pwm_min) * 255.0 / (pwm_max - pwm_min)).astype(np.uint8)
        return self._send_channel_bytes(scaled)


def parse_pwm_array(raw: str) -> np.ndarray:
    parts = [p.strip() for p in raw.split(',') if p.strip()]
    if len(parts) != 8:
        raise ValueError("--array must contain exactly 8 comma-separated PWM values")
    return np.array([float(p) for p in parts], dtype=float)


def find_board_port(preferred_port: str | None, board_hw_id: str) -> str | None:
    if preferred_port:
        return preferred_port

    ports: list[ListPortInfo] = serial.tools.list_ports.comports()
    for port, desc, hw_id in sorted(ports):
        print(f"{port}: {desc} [{hw_id}]")
        if board_hw_id in hw_id:
            return port
    return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Servo tester using existing ThrusterBoard firmware packet format')
    parser.add_argument('--port', type=str, default="COM4",
                        help='Serial port (example: COM4). If not set, auto-detect by HW ID.')
    parser.add_argument('--baudrate', type=int, default=115200,
                        help='Serial baud rate. Default 115200')
    parser.add_argument('--hwid', type=str, default='1A86:7523',
                        help='Hardware ID fragment used for auto-detect. Default 1A86:7523')
    parser.add_argument('--pwm-min', type=int, default=500,
                        help='Minimum PWM (microseconds) mapped to byte 0. Default 500')
    parser.add_argument('--pwm-max', type=int, default=2500,
                        help='Maximum PWM (microseconds) mapped to byte 255. Default 2500')

    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument('--array', type=str,
                            help='8 comma-separated PWM values in microseconds (example: 1500,1500,1500,1500,1500,1500,1500,1500)')
    mode_group.add_argument('--channel', type=int, choices=range(1, 9),
                            help='Single channel index (1-8) to set')
    mode_group.add_argument('--all-pwm', type=float,
                            help='Set all 8 channels to this PWM value in microseconds')

    parser.add_argument('--pwm', type=float,
                        help='PWM value (microseconds) used with --channel')
    parser.add_argument('--repeat', action='store_true',
                        help='Repeatedly send the same PWM command')
    parser.add_argument('--repeat-interval', type=float, default=0.1,
                        help='Delay between repeated sends in seconds. Default 0.1')
    parser.add_argument('--repeat-count', type=int, default=0,
                        help='Number of sends when --repeat is used. 0 means infinite until Ctrl+C')

    args = parser.parse_args()

    if args.channel is not None and args.pwm is None:
        parser.error('--pwm is required when using --channel')
    if args.repeat_interval <= 0:
        parser.error('--repeat-interval must be greater than 0')
    if args.repeat_count < 0:
        parser.error('--repeat-count must be >= 0')

    port = find_board_port(args.port, args.hwid)
    if port is None:
        print("Device not found")
        exit(1)

    board = ThrusterBoard(port, args.baudrate)

    if args.array:
        pwm_values = parse_pwm_array(args.array)
    elif args.all_pwm is not None:
        pwm_values = np.full(8, args.all_pwm, dtype=float)
    else:
        # Neutral array with one requested channel overridden.
        pwm_values = np.full(8, 1500.0, dtype=float)
        pwm_values[args.channel - 1] = args.pwm

    print(f"Sending PWM array (us): {pwm_values.tolist()}")
    if not args.repeat:
        data = board.set_servo_pwm(pwm_values, pwm_min=args.pwm_min, pwm_max=args.pwm_max)
        print(data)
        time.sleep(1)
    else:
        print(
            "Repeat mode enabled: "
            f"interval={args.repeat_interval}s, "
            f"count={'infinite' if args.repeat_count == 0 else args.repeat_count}"
        )
        sent = 0
        try:
            while args.repeat_count == 0 or sent < args.repeat_count:
                data = board.set_servo_pwm(pwm_values, pwm_min=args.pwm_min, pwm_max=args.pwm_max)
                sent += 1
                print(f"send #{sent}: {data}")
                time.sleep(args.repeat_interval)
        except KeyboardInterrupt:
            print(f"Stopped by user after {sent} sends")
        