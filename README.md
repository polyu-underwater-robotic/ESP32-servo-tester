# ROV Servo Tester

This tester uses the same board firmware packet format:

- Start byte: `0xFF`
- 8 channel bytes: `0..255`
- End byte: `0xAA`

Servo PWM values are provided in microseconds and mapped linearly to bytes using:

- `pwm-min` -> `0`
- `pwm-max` -> `255`

Defaults are `pwm-min=500` and `pwm-max=2500`.

Firmware note: `Thrusterboard.ino` maps the incoming channel byte range `0..255` to servo pulses `500..2500` microseconds.

## Usage

Set all 8 channels with a PWM array:

```bash
uv run Thrusterboard_API.py --array 1500,1500,1500,1500,1500,1500,1500,1500
```

Set one channel and keep others neutral (`1500`):

```bash
uv run Thrusterboard_API.py --channel 3 --pwm 1700
```

Set all channels to one PWM value:

```bash
uv run Thrusterboard_API.py --all-pwm 1600
```

Repeat sending at 10 Hz until stopped:

```bash
uv run Thrusterboard_API.py --all-pwm 1500 --repeat --repeat-interval 0.1
```

Repeat sending a fixed number of times:

```bash
uv run Thrusterboard_API.py --channel 2 --pwm 1650 --repeat --repeat-interval 0.05 --repeat-count 100
```

Use a specific COM port:

```bash
uv run Thrusterboard_API.py --port COM4 --channel 1 --pwm 1300
```

Adjust PWM mapping range:

```bash
uv run Thrusterboard_API.py --channel 5 --pwm 2000 --pwm-min 1000 --pwm-max 2000
```
