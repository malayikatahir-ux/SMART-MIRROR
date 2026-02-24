# Smart Mirror System - Professional Setup Guide

## Overview
Professional Smart Mirror system for universities with attendance tracking, voice control, animated interface, and multi-user support.

## Features
- Animated eyes that open on motion detection
- Voice-controlled interface (any accent)
- Fingerprint-based attendance system
- Event photo gallery with HOD permission
- University announcements board
- Daily motivational quotes
- Educational mini games
- Real-time clock and date display

## Hardware Requirements

### Essential Components
- Raspberry Pi 4 (4GB+ recommended)
- 17-inch LCD display (1366x768 or higher)
- PIR Motion Sensor (HC-SR501)
- USB Microphone
- USB/Bluetooth Speakers
- Fingerprint Sensor (R307 USB or UART)
- Optional: Pi Camera Module v2

### GPIO Connections (BCM Numbering)
```
PIR Motion Sensor:
  VCC  → Pin 2  (5V)
  GND  → Pin 6  (Ground)
  OUT  → Pin 11 (GPIO 17)

Fingerprint Sensor (if UART):
  RED    → Pin 2  (5V)
  BLACK  → Pin 6  (GND)
  WHITE  → Pin 8  (GPIO 14, TX)
  GREEN  → Pin 10 (GPIO 15, RX)
  YELLOW → Not connected
  BLUE   → Not connected

Fingerprint Sensor (if USB):
  Plug directly into USB port
```

## Software Installation

### Step 1: System Update
```bash
sudo apt update
sudo apt upgrade -y
```

### Step 2: Install System Dependencies
```bash
sudo apt install -y \
    python3-pip \
    python3-pyqt6 \
    portaudio19-dev \
    espeak \
    python3-opencv \
    libatlas-base-dev
```

### Step 3: Install Python Libraries
```bash
pip3 install --break-system-packages \
    PyQt6 \
    SpeechRecognition \
    pyttsx3 \
    pyaudio \
    pyfingerprint \
    RPi.GPIO \
    adafruit-circuitpython-dht
```

### Step 4: Enable Hardware Interfaces
```bash
sudo raspi-config
```
Navigate to:
- Interface Options → Serial Port
  - Login shell: NO
  - Hardware enabled: YES
- Interface Options → Camera (if using Pi Camera)
  - Enable: YES

Reboot after changes:
```bash
sudo reboot
```

### Step 5: Download Smart Mirror Code
```bash
cd ~
mkdir SmartMirror
cd SmartMirror

# Copy the smart_mirror.py file here
# (Download from repository or copy from provided code)
```

## Initial Configuration

### Test Components

#### Test PIR Sensor
```bash
python3 << 'EOF'
import RPi.GPIO as GPIO
import time

GPIO.setmode(GPIO.BCM)
GPIO.setup(17, GPIO.IN)

print("Testing PIR Sensor - Wave your hand")
for i in range(30):
    if GPIO.input(17):
        print("Motion Detected!")
    time.sleep(1)
GPIO.cleanup()
EOF
```

#### Test Microphone
```bash
arecord -l  # List microphones
arecord -d 3 test.wav  # Record 3 seconds
aplay test.wav  # Play back
```

#### Test Fingerprint Sensor
```bash
ls /dev/ttyUSB*  # Check if detected
# Should show: /dev/ttyUSB0
```

## Running the Smart Mirror

### Basic Run
```bash
cd ~/SmartMirror
python3 smart_mirror.py
```

### Auto-Start on Boot
Create systemd service:
```bash
sudo nano /etc/systemd/system/smartmirror.service
```

Paste this content:
```ini
[Unit]
Description=Smart Mirror System
After=graphical.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/SmartMirror
Environment="DISPLAY=:0"
Environment="XAUTHORITY=/home/pi/.Xauthority"
ExecStart=/usr/bin/python3 /home/pi/SmartMirror/smart_mirror.py
Restart=on-failure
RestartSec=10

[Install]
WantedBy=graphical.target
```

Enable and start service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable smartmirror.service
sudo systemctl start smartmirror.service
```

Check status:
```bash
sudo systemctl status smartmirror.service
```

## Using the System

### Activation
The mirror has two modes:

**Sleep Mode** (Default)
- Screen is black with subtle hint text
- Waiting for activation

**Wake Up Methods**
1. Wave hand in front of PIR sensor
2. Say "Wake Up" (voice command)
3. Press 'W' key (development only)

### Voice Commands

#### Global Commands
- "Wake Up" - Activate mirror
- "Sleep" or "Goodbye" - Deactivate
- "Back" or "Menu" - Return to main menu
- "Close" - Close current panel

#### Feature Commands
- "Attendance" - Open attendance system
- "Quotes" - Show motivational quotes
- "Photos" or "Camera" - Event photo gallery
- "Announce" - View announcements
- "Games" - Play mini games

#### Within Attendance Module
- "Register" - Register new student
- "Mark Attendance" - Mark attendance via fingerprint
- "View Records" - Show attendance history

#### Within Quotes Module
- "New Quote" or "Next" - Get new quote
- "Read Aloud" - Speak current quote
- "Exam" / "Project" / "Graduation" - Category-specific quotes

#### Within Photos Module
- "Capture" or "Photo" - Take photo (after HOD verification)

#### Within Games Module
- Answer math questions verbally
- Spell words for word puzzle

### Navigation

**Main Menu** (Circular Buttons)
- Click any circular icon to open that module
- Voice command works simultaneously

**Inside Panels**
- Use close button (X) to exit
- Say "Back" or "Close"
- Press ESC key (development)

## Data Files

All data is stored in `~/SmartMirror/` directory:

- `users.json` - Student database
- `attendance.json` - Attendance records
- `announcements.json` - University announcements
- `photos/` - Event photos directory

### Student Registration
Students must register before marking attendance:
1. Open Attendance panel
2. Click "Register New Student"
3. Enter: Name, Department, Roll Number
4. Scan fingerprint twice for enrollment

### Marking Attendance
1. Open Attendance panel
2. Click "Mark Attendance"
3. Place finger on sensor
4. System confirms attendance

### HOD Photo Access
Camera access requires HOD verification:
1. Open Photos panel
2. Select session duration (5/10/15/30 minutes)
3. HOD scans fingerprint
4. Camera activates for selected duration
5. Click "Capture Photo" or say "Capture"

## Troubleshooting

### PIR Sensor Not Working
```bash
# Check wiring
# Run test script from configuration section
# Ensure GPIO 17 is correctly connected
```

### Microphone Not Detected
```bash
# List audio devices
arecord -l

# Adjust volume
alsamixer

# Test recording
arecord -d 3 test.wav
```

### Fingerprint Sensor Connection Failed
```bash
# Check USB connection
lsusb

# For UART, check serial port
ls -l /dev/serial*

# Verify UART enabled in raspi-config
```

### Voice Recognition Errors
- Ensure stable internet connection (uses Google Speech API)
- Speak clearly and avoid background noise
- Check microphone sensitivity in `alsamixer`

### Screen Does Not Wake on Motion
- Verify PIR sensor connection
- Check GPIO 17 wiring
- Allow 30-second warm-up period after boot

### Camera Not Working
```bash
# Enable camera interface
sudo raspi-config
# Interface Options → Camera → Enable

# Test camera
libcamera-still -o test.jpg
```

## Performance Optimization

### Reduce CPU Usage
Edit smart_mirror.py and adjust timer intervals:
- Particle system: Disable or reduce frequency
- Eye animations: Reduce sample rate
- Voice recognition: Increase timeout

### Improve Boot Time
```bash
# Disable unnecessary services
sudo systemctl disable bluetooth
sudo systemctl disable cups
```

### Memory Management
Close unused applications before running mirror:
```bash
# Check memory usage
free -h

# Kill unnecessary processes if needed
```

## Development Mode

### Keyboard Shortcuts (for testing)
- `W` - Wake up mirror
- `S` - Go to sleep
- `ESC` - Close current panel

### Simulation Mode
If hardware components are missing, the system operates in simulation mode:
- PIR: Always awake
- Fingerprint: Auto-verifies after 3 seconds
- Camera: Shows placeholder images

### Debug Output
System prints debug information to terminal:
- Voice commands heard
- Panel transitions
- Hardware sensor states

## Customization

### Change Colors
Edit color constants at top of smart_mirror.py:
```python
PINK = "#FF69B4"
PURPLE = "#9B30FF"
CYAN = "#00D4FF"
GREEN = "#00FF7F"
GOLD = "#FFD700"
```

### Modify Voice Speed
```python
self.engine.setProperty('rate', 145)  # Words per minute (100-200)
```

### Adjust Timeout Settings
```python
PIR_TIMEOUT = 30  # Seconds before sleep
CAMERA_SESSION = 10  # Minutes for photo session
GAME_DURATION = 5  # Minutes for game session
```

### Add Custom Quotes
Edit QUOTES list in smart_mirror.py:
```python
QUOTES = [
    ("Your quote here", "Author Name"),
    # Add more...
]
```

## Security Considerations

### Fingerprint Data
- Fingerprints stored as encrypted templates
- Original images never saved
- Templates cannot reconstruct fingerprint

### HOD Verification
- Camera access restricted to HOD only
- Session-based access with automatic timeout
- All photo captures logged with timestamp

### Data Privacy
- All data stored locally on device
- No cloud sync or external transmission
- Physical access to Pi required for data retrieval

## Maintenance

### Regular Tasks
- Clean PIR sensor lens weekly
- Backup data files monthly
- Update system quarterly
- Check disk space regularly

### Backup Data
```bash
cd ~/SmartMirror
tar -czf backup_$(date +%Y%m%d).tar.gz *.json photos/
```

### Restore Data
```bash
cd ~/SmartMirror
tar -xzf backup_YYYYMMDD.tar.gz
```

### System Logs
```bash
# View smart mirror logs
journalctl -u smartmirror.service -f

# Check last 100 lines
journalctl -u smartmirror.service -n 100
```

## Updates

### Update Smart Mirror Code
```bash
cd ~/SmartMirror
# Replace smart_mirror.py with new version
# Restart service
sudo systemctl restart smartmirror.service
```

### Update System
```bash
sudo apt update
sudo apt upgrade
pip3 install --upgrade --break-system-packages PyQt6 SpeechRecognition pyttsx3
```

## Support

### Common Issues Resolution

**Issue: Voice not working**
- Check internet connection
- Verify microphone in `arecord -l`
- Test with `arecord -d 3 test.wav`

**Issue: Fingerprint fails**
- Clean sensor surface
- Press finger firmly
- Ensure finger is dry
- Re-register if problem persists

**Issue: System freezes**
- Check CPU temperature: `vcgencmd measure_temp`
- Add cooling if over 70°C
- Reduce animation complexity

**Issue: Database corruption**
- Stop service: `sudo systemctl stop smartmirror`
- Delete corrupted JSON file
- Restart: File will be recreated with defaults

## Credits

**System Design**: Professional University Smart Mirror
**Target**: Educational institutions
**Platform**: Raspberry Pi 4 + PyQt6
**License**: Educational Use

---

## Quick Reference Card

### File Locations
- Code: `~/SmartMirror/smart_mirror.py`
- Data: `~/SmartMirror/*.json`
- Photos: `~/SmartMirror/photos/`
- Service: `/etc/systemd/system/smartmirror.service`

### Quick Commands
```bash
# Start manually
python3 ~/SmartMirror/smart_mirror.py

# Start service
sudo systemctl start smartmirror.service

# Stop service
sudo systemctl stop smartmirror.service

# View logs
journalctl -u smartmirror.service -f

# Backup data
cd ~/SmartMirror && tar -czf backup.tar.gz *.json photos/
```

### Emergency Recovery
```bash
# Reset all data
cd ~/SmartMirror
rm -f users.json attendance.json
# Restart system - files recreate with defaults
```

---

End of Documentation
