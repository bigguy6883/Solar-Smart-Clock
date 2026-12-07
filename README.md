# Solar Smart Clock

A Raspberry Pi-powered smart clock displaying real-time solar data, weather, moon phases, and time on a Waveshare 3.5" TFT LCD touchscreen.

![Platform](https://img.shields.io/badge/platform-Raspberry%20Pi-red)
![Python](https://img.shields.io/badge/python-3.10+-blue)
![License](https://img.shields.io/badge/license-MIT-green)
[![Tests](https://github.com/bigguy6883/Solar-Smart-Clock/actions/workflows/test.yml/badge.svg)](https://github.com/bigguy6883/Solar-Smart-Clock/actions/workflows/test.yml)
[![codecov](https://codecov.io/gh/bigguy6883/Solar-Smart-Clock/branch/main/graph/badge.svg)](https://codecov.io/gh/bigguy6883/Solar-Smart-Clock)

## Screenshots

| Clock | Weather | Air Quality |
|:---:|:---:|:---:|
| ![Clock](screenshots/1_clock.png) | ![Weather](screenshots/2_weather.png) | ![Air Quality](screenshots/3_airquality.png) |

| Sun Path | Day Length | Solar Details |
|:---:|:---:|:---:|
| ![Sun Path](screenshots/4_sunpath.png) | ![Day Length](screenshots/5_daylength.png) | ![Solar](screenshots/6_solar.png) |

| Moon Phase | Analemma | Analog Clock |
|:---:|:---:|:---:|
| ![Moon](screenshots/7_moon.png) | ![Analemma](screenshots/8_analemma.png) | ![Analog Clock](screenshots/9_analogclock.png) |

## Features

### Multi-View Interface
Navigate between nine views using touchscreen swipes or the < > buttons:

1. **Clock** - Digital time with weather summary and sun times
2. **Weather** - Current conditions and 3-day forecast
3. **Air Quality** - US EPA AQI with pollutant breakdown
4. **Sun Path** - Sun trajectory chart with next event countdown
5. **Day Length** - Yearly day length curve with solstice/equinox markers
6. **Solar Details** - Comprehensive sun times and golden hour
7. **Moon Phase** - Lunar cycle visualization
8. **Analemma** - Figure-8 sun position diagram
9. **Analog Clock** - Traditional clock face with dynamic theme

### Additional Features
- Touch navigation (swipe left/right, tap buttons)
- HTTP API for remote screenshots and navigation
- Web page with the same views for phones and laptops on your home network
- Auto-start via systemd service
- Configurable location, timezone, and settings

## Quick Start

### 1. Clone Repository
```bash
cd ~
git clone https://github.com/bigguy6883/Solar-Smart-Clock.git
cd Solar-Smart-Clock
```

### 2. Install Dependencies
`evdev` is only needed for the touchscreen; leave it off on a machine without one.
```bash
sudo apt-get update
sudo apt-get install -y python3-venv
python3 -m venv venv
./venv/bin/pip install -r requirements.txt evdev
```

### 3. Configure
```bash
# Copy example config
cp config.example.json config.json

# Edit with your location
nano config.json
```

Set your location in `config.json`:
```json
{
  "location": {
    "name": "Your City",
    "region": "State, Country",
    "timezone": "America/New_York",
    "latitude": 40.7128,
    "longitude": -74.0060
  }
}
```

### 4. Set Up API Key
Get a free API key from [OpenWeatherMap](https://openweathermap.org/api), then:
```bash
sudo mkdir -p /etc/solar-clock
sudo nano /etc/solar-clock/secrets
```

Add your API key:
```
OPENWEATHER_API_KEY=your_api_key_here
```

Secure the file:
```bash
sudo chmod 600 /etc/solar-clock/secrets
```

### 5. Run
```bash
./venv/bin/python -m solar_clock
```

### 6. Install as Service (Optional)
The unit file expects the clone at `/home/pi/Solar-Smart-Clock` and runs as user `pi`; edit `User`, `WorkingDirectory` and `ExecStart` if yours differ.
```bash
sudo cp solar-clock.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable solar-clock
sudo systemctl start solar-clock
```

## Configuration Reference

### config.json

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `location.name` | string | "Unknown" | City name displayed on views |
| `location.region` | string | "Unknown" | Region shown with the city name |
| `location.timezone` | string | "UTC" | Timezone for calculations |
| `location.latitude` | float | 0.0 | Latitude (-90 to 90) |
| `location.longitude` | float | 0.0 | Longitude (-180 to 180) |
| `display.width` | int | 480 | Display width in pixels |
| `display.height` | int | 320 | Display height in pixels |
| `display.framebuffer` | string | "/dev/fb1" | Framebuffer device |
| `display.nav_bar_height` | int | 40 | Height of the < > button bar at the bottom, for tap detection |
| `http_server.enabled` | bool | true | Enable HTTP API |
| `http_server.port` | int | 8080 | HTTP server port |
| `http_server.bind_address` | string | "127.0.0.1" | Bind address (localhost only by default) |
| `http_server.rate_limit_per_second` | int | 10 | Requests allowed per second (all clients combined) |
| `weather.update_interval_seconds` | int | 900 | Weather refresh interval |
| `weather.units` | string | "imperial" | Temperature units (imperial/metric) |
| `air_quality.update_interval_seconds` | int | 1800 | Air quality refresh interval |
| `touch.enabled` | bool | true | Enable touchscreen input |
| `touch.device` | string | "/dev/input/event0" | Touchscreen input device |
| `touch.swipe_threshold` | int | 80 | Pixels of travel that count as a swipe |
| `touch.tap_timeout` | float | 0.4 | Longest press (seconds) that counts as a tap |
| `appearance.default_view` | int | 0 | View shown at startup (0 = Clock … 8 = Analog Clock) |
| `appearance.theme_mode` | string | "auto" | `auto` (day/night by sun), `day`, or `night` |

### Environment Variables

| Variable | Description |
|----------|-------------|
| `OPENWEATHER_API_KEY` | OpenWeatherMap API key (required for weather) |
| `HTTP_AUTH_USER` | HTTP Basic Auth username (optional) |
| `HTTP_AUTH_PASS` | HTTP Basic Auth password (optional) |

## HTTP API

The clock runs an HTTP server for remote control and screenshots.

| Endpoint | Description |
|----------|-------------|
| `GET /screenshot` | Capture current display as PNG |
| `GET /next` | Navigate to next view |
| `GET /prev` | Navigate to previous view |
| `GET /view` | Get current view name and index |
| `GET /theme` | Current theme mode and whether it is day or night |
| `GET /theme/<mode>` | Set theme mode: `auto`, `day`, or `night` |
| `GET /health` | Health check (returns "OK") |
| `GET /` | The web page |
| `GET /api/now` | JSON behind the web page (read-only) |
| `GET /api/charts` | Chart curves behind the web page (read-only) |

**Note**: By default, the HTTP server only accepts connections from localhost. Use `--bind-all` flag or set `http_server.bind_address` to `"0.0.0.0"` for network access.

### Examples
```bash
# Screenshot (from same machine)
curl -o screen.png http://localhost:8080/screenshot

# Screenshot (from network, if enabled)
curl -o screen.png http://clock.local:8080/screenshot

# Navigate
curl http://localhost:8080/next
curl http://localhost:8080/view
```

## Web Page

The clock serves a phone-friendly page with its views at `http://clock.local:8080/`
(home network only; the HTTP server must bind to `0.0.0.0`). Swipe, tap the arrows
or use the arrow keys to change views. This never changes what the clock's own
screen shows. Colours follow the clock's day/night theme. Use your browser's
"Add to Home Screen" (phone) or "Create shortcut" (desktop) for an app icon.

It has all nine views: Clock, Weather, Air Quality, Sun Path, Day Length, Solar
Details, Moon Phase, Analemma and Analog Clock.

## Hardware Requirements

| Component | Details |
|-----------|---------|
| Raspberry Pi | Pi Zero W, Pi 3, Pi 4, or Pi 5 |
| Display | Waveshare 3.5" RPi LCD (A) / Spotpear 3.5" LCD |
| Display Controller | ILI9486 (SPI) |
| Touch Controller | ADS7846 (SPI) |
| Network | WiFi (for weather/AQI data) |

## Display Setup

### 1. Install Overlay
```bash
git clone https://github.com/waveshare/LCD-show.git ~/LCD-show
sudo cp ~/LCD-show/waveshare35a-overlay.dtb /boot/firmware/overlays/waveshare35a.dtbo
```

### 2. Configure Boot
Edit `/boot/firmware/config.txt`:
```
#dtoverlay=vc4-kms-v3d
dtparam=spi=on
dtoverlay=waveshare35a:rotate=90
hdmi_force_hotplug=1
hdmi_cvt=480 320 60 6 0 0 0
hdmi_group=2
hdmi_mode=87
```

### 3. Reboot
```bash
sudo reboot
```

## Project Structure

```
Solar-Smart-Clock/
├── solar_clock/
│   ├── __init__.py
│   ├── main.py              # Entry point
│   ├── config.py            # Configuration loading
│   ├── display.py           # Framebuffer handling
│   ├── http_server.py       # HTTP API server
│   ├── touch_handler.py     # Touch input
│   ├── web_api.py           # /api/now and /api/charts data for the web page
│   ├── web_static.py        # Serves the web page's files
│   ├── web/                 # The web page (HTML, CSS, JavaScript modules, icons)
│   ├── data/
│   │   ├── weather.py       # OpenWeatherMap provider
│   │   ├── solar.py         # Sun calculations (astral)
│   │   └── lunar.py         # Moon calculations (ephem)
│   └── views/
│       ├── base.py          # Base view class
│       ├── clock.py         # Clock view
│       ├── weather.py       # Weather view
│       └── ...              # Other views
├── tests/                   # Unit tests (tests/web/ holds the JavaScript tests)
├── tools/                   # Screenshot, web preview, icon and touch-test helpers
├── docs/                    # Design specs and implementation plans
├── solar-clock.service      # systemd unit
├── config.example.json      # Configuration template
├── requirements.txt         # Dependencies
└── README.md
```

## Service Management

```bash
# Check status
sudo systemctl status solar-clock

# View logs
journalctl -u solar-clock -f

# Restart after code changes
sudo systemctl restart solar-clock

# Stop
sudo systemctl stop solar-clock
```

## Development

### Install Dev Dependencies
```bash
pip3 install -r requirements-dev.txt
```

### Install Git Hooks
After cloning, install the pre-commit and pre-push hooks so lint and tests
run locally before code reaches CI:
```bash
pre-commit install --hook-type pre-commit --hook-type pre-push
```
- `pre-commit` runs black, flake8, mypy, and hygiene checks on staged files at every commit.
- `pre-push` re-runs all hooks across the whole repo and then the full pytest suite, blocking the push if anything fails.

### Run Tests
```bash
pytest
pytest --cov=solar_clock  # With coverage
```

### Web Page
The page lives in `solar_clock/web/`: plain JavaScript modules, no build step.
```bash
# Serve it without a display (port 8091); --sample-weather fills the weather views
./venv/bin/python -m tools.web_preview --config config.example.json --sample-weather
# JavaScript tests (Node 18+)
node --test tests/web/*.test.mjs
# Redraw the app icon
./venv/bin/python tools/make_icons.py
```

### Code Style
```bash
black solar_clock tests
flake8 solar_clock tests
mypy solar_clock
```

## Troubleshooting

### Display not working
- Check `/dev/fb1` exists: `ls -la /dev/fb*`
- Verify overlay in boot config
- Check SPI enabled: `ls /dev/spi*`

### Touch not responding
- Check `/dev/input/event0` exists
- Verify touch overlay loaded: `dmesg | grep touch`
- Run as root or add user to `input` group

### Weather not updating
- Verify the API key is in `/etc/solar-clock/secrets` (the service reads it from there, so it won't show in your shell). The log says `OPENWEATHER_API_KEY not set` when it is missing
- Check network connectivity
- View logs: `journalctl -u solar-clock | grep -i weather`

### HTTP server not accessible
- Default binds to localhost only
- Use `--bind-all` for network access
- Check firewall settings

## Security Considerations

- **API Key**: Stored in `/etc/solar-clock/secrets` with restricted permissions
- **HTTP Server**: Binds to localhost by default; enable network access explicitly
- **Service**: Runs as user `pi` with `NoNewPrivileges` and a read-only home (`ProtectHome=read-only`); `ProtectSystem` is off so it can reach the framebuffer

## License

MIT License - Feel free to modify and distribute.

## Credits

- Solar calculations: [Astral](https://github.com/sffjunkie/astral)
- Lunar calculations: [PyEphem](https://rhodesmill.org/pyephem/)
- Weather data: [OpenWeatherMap](https://openweathermap.org/)
- Display drivers: [Waveshare LCD-show](https://github.com/waveshare/LCD-show)
- Code improvements: [Claude Code](https://claude.ai/code)
