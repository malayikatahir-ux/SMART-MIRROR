"""
SMART MIRROR SYSTEM - Professional Edition
University Attendance and Information Display System
17-inch LCD | Voice Control | Fingerprint Authentication
"""

import sys, os, time, random, math, threading, json
from datetime import datetime, timedelta
from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *

# Hardware imports with fallback
try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except:
    GPIO_AVAILABLE = False

try:
    import speech_recognition as sr
    import pyttsx3
    VOICE_AVAILABLE = True
except:
    VOICE_AVAILABLE = False

# Configuration
SCREEN_WIDTH = 1366
SCREEN_HEIGHT = 768
PIR_PIN = 17
DATA_DIR = os.path.expanduser("~/SmartMirror")
PHOTO_DIR = os.path.join(DATA_DIR, "photos")
ATTENDANCE_FILE = os.path.join(DATA_DIR, "attendance.json")
USERS_FILE = os.path.join(DATA_DIR, "users.json")
ANNOUNCEMENTS_FILE = os.path.join(DATA_DIR, "announcements.json")

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(PHOTO_DIR, exist_ok=True)

# Color scheme
COLOR_BG = "#000000"
COLOR_PRIMARY = "#00D4FF"
COLOR_SECONDARY = "#9B30FF"
COLOR_ACCENT = "#FFD700"
COLOR_SUCCESS = "#00FF7F"
COLOR_ERROR = "#FF4444"
COLOR_TEXT = "#FFFFFF"
COLOR_TEXT_DIM = "#666666"

# Initialize GPIO
if GPIO_AVAILABLE:
    try:
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(PIR_PIN, GPIO.IN)
    except:
        GPIO_AVAILABLE = False

# Initialize data files
for filepath, default_data in [
    (USERS_FILE, {}),
    (ATTENDANCE_FILE, []),
    (ANNOUNCEMENTS_FILE, [
        {
            "id": 1,
            "title": "System Active",
            "text": "Smart Mirror system is now operational",
            "date": datetime.now().strftime("%Y-%m-%d"),
            "priority": "high"
        }
    ])
]:
    if not os.path.exists(filepath):
        with open(filepath, 'w') as f:
            json.dump(default_data, f, indent=2)

# Motivational quotes database
QUOTES_DATABASE = [
    ("Education is the most powerful weapon you can use to change the world", "Nelson Mandela"),
    ("The beautiful thing about learning is that no one can take it from you", "B.B. King"),
    ("Success is not final, failure is not fatal: it is the courage to continue that counts", "Winston Churchill"),
    ("Believe you can and you're halfway there", "Theodore Roosevelt"),
    ("The future belongs to those who believe in the beauty of their dreams", "Eleanor Roosevelt"),
    ("Innovation distinguishes between a leader and a follower", "Steve Jobs"),
    ("The only way to do great work is to love what you do", "Steve Jobs"),
    ("In the middle of every difficulty lies opportunity", "Albert Einstein"),
    ("Strive not to be a success, but rather to be of value", "Albert Einstein"),
    ("The mind is everything. What you think you become", "Buddha"),
]

# ==============================================================================
# VOICE ENGINE
# ==============================================================================

class VoiceEngine(QObject):
    """Voice recognition and text-to-speech system"""
    
    command_detected = pyqtSignal(str)
    speaking_done = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.enabled = VOICE_AVAILABLE
        self.engine = None
        self.recognizer = None
        self.listening = False
        self.speaking = False
        
        if self.enabled:
            try:
                self.engine = pyttsx3.init()
                self.engine.setProperty('rate', 145)
                self.engine.setProperty('volume', 1.0)
                
                self.recognizer = sr.Recognizer()
                self.recognizer.energy_threshold = 300
                self.recognizer.dynamic_energy_threshold = True
            except Exception as e:
                print(f"Voice initialization error: {e}")
                self.enabled = False
    
    def speak(self, text):
        """Speak text using text-to-speech"""
        print(f"[SPEAK] {text}")
        
        if self.enabled and self.engine:
            def speak_thread():
                try:
                    self.speaking = True
                    self.engine.say(text)
                    self.engine.runAndWait()
                    self.speaking = False
                    self.speaking_done.emit()
                except Exception as e:
                    print(f"Speech error: {e}")
                    self.speaking = False
            
            threading.Thread(target=speak_thread, daemon=True).start()
        else:
            QTimer.singleShot(500, self.speaking_done.emit)
    
    def start_listening(self):
        """Start continuous voice recognition"""
        if not self.enabled:
            return
        
        self.listening = True
        threading.Thread(target=self._listen_loop, daemon=True).start()
    
    def stop_listening(self):
        """Stop voice recognition"""
        self.listening = False
    
    def _listen_loop(self):
        """Continuous listening loop"""
        while self.listening:
            if self.speaking:
                time.sleep(0.3)
                continue
            
            try:
                with sr.Microphone() as source:
                    self.recognizer.adjust_for_ambient_noise(source, duration=0.3)
                    audio = self.recognizer.listen(source, timeout=4, phrase_time_limit=6)
                    text = self.recognizer.recognize_google(audio).lower()
                    print(f"[HEARD] {text}")
                    self.command_detected.emit(text)
            except sr.WaitTimeoutError:
                pass
            except sr.UnknownValueError:
                pass
            except Exception as e:
                print(f"Listen error: {e}")
                time.sleep(1)

# ==============================================================================
# ANIMATED EYES WIDGET
# ==============================================================================

class EyesWidget(QWidget):
    """Animated eyes that open/close on motion"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(500, 220)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        
        # Animation state
        self.eye_openness = 0.0  # 0 = closed, 1 = open
        self.pupil_x = 0.0
        self.pupil_y = 0.0
        self.state = "sleeping"
        self.talking = False
        self.glow_phase = 0
        
        # Animation timers
        self.blink_timer = QTimer()
        self.blink_timer.timeout.connect(self._trigger_blink)
        
        self.look_timer = QTimer()
        self.look_timer.timeout.connect(self._look_around)
        
        self.glow_timer = QTimer()
        self.glow_timer.timeout.connect(self._update_glow)
        self.glow_timer.start(50)
        
        self.target_px = 0.0
        self.target_py = 0.0
    
    def wake_up(self):
        """Open eyes animation"""
        self.state = "awake"
        self._animate_open()
        self.blink_timer.start(4000)
        self.look_timer.start(80)
    
    def sleep(self):
        """Close eyes animation"""
        self.state = "sleeping"
        self._animate_close()
        self.blink_timer.stop()
        self.look_timer.stop()
    
    def start_talking(self):
        """Indicate speaking state"""
        self.talking = True
    
    def stop_talking(self):
        """Stop speaking state"""
        self.talking = False
    
    def _animate_open(self, step=0):
        """Smooth eye opening animation"""
        if step <= 20:
            self.eye_openness = math.sin((step / 20) * math.pi / 2)
            self.update()
            QTimer.singleShot(25, lambda: self._animate_open(step + 1))
    
    def _animate_close(self, step=20):
        """Smooth eye closing animation"""
        if step >= 0:
            self.eye_openness = math.sin((step / 20) * math.pi / 2)
            self.update()
            QTimer.singleShot(25, lambda: self._animate_close(step - 1))
    
    def _trigger_blink(self):
        """Trigger natural blink"""
        if self.state == "awake":
            self._quick_blink()
        self.blink_timer.setInterval(random.randint(2500, 6000))
    
    def _quick_blink(self, step=0):
        """Quick blink animation"""
        total = 12
        if step < total:
            if step < total // 2:
                self.eye_openness = 1.0 - (step / (total // 2))
            else:
                self.eye_openness = (step - total // 2) / (total // 2)
            self.eye_openness = max(0, min(1, self.eye_openness))
            self.update()
            QTimer.singleShot(20, lambda: self._quick_blink(step + 1))
    
    def _look_around(self):
        """Smooth pupil movement"""
        # Smooth interpolation
        self.pupil_x += (self.target_px - self.pupil_x) * 0.1
        self.pupil_y += (self.target_py - self.pupil_y) * 0.1
        
        # Occasional random target
        if random.random() < 0.02:
            self.target_px = (random.random() - 0.5) * 0.5
            self.target_py = (random.random() - 0.5) * 0.4
        
        self.update()
    
    def _update_glow(self):
        """Update glow effect"""
        self.glow_phase = (self.glow_phase + 0.05) % (2 * math.pi)
        self.update()
    
    def paintEvent(self, event):
        """Draw animated eyes"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        w = self.width()
        h = self.height()
        
        # Draw both eyes
        self._draw_eye(painter, w * 0.3, h * 0.5)
        self._draw_eye(painter, w * 0.7, h * 0.5)
    
    def _draw_eye(self, painter, cx, cy):
        """Draw single eye"""
        if self.eye_openness <= 0.02:
            # Closed eye (line)
            glow_color = QColor(COLOR_PRIMARY)
            glow_color.setAlpha(150)
            
            for radius in [8, 5, 2]:
                pen = QPen(glow_color, radius)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                painter.setPen(pen)
                painter.drawLine(QPointF(cx - 45, cy), QPointF(cx + 45, cy))
                glow_color.setAlpha(glow_color.alpha() + 30)
            
            painter.setPen(QPen(QColor(COLOR_PRIMARY), 3))
            painter.drawLine(QPointF(cx - 45, cy), QPointF(cx + 45, cy))
            return
        
        eye_height = max(3, int(55 * self.eye_openness))
        
        # Outer glow
        glow_alpha = int(60 + 30 * math.sin(self.glow_phase))
        for i, r in enumerate([3, 2, 1]):
            alpha = glow_alpha - i * 15
            if alpha > 0:
                glow = QColor(COLOR_PRIMARY)
                glow.setAlpha(alpha)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(QPen(glow, r * 3))
                painter.drawEllipse(QPointF(cx, cy), 45 + r*3, eye_height + r*2)
        
        # White of eye
        painter.setBrush(QColor("#F0F8FF"))
        painter.setPen(QPen(QColor(COLOR_PRIMARY), 2))
        painter.drawEllipse(QPointF(cx, cy), 45, eye_height)
        
        # Iris and pupil
        if self.eye_openness > 0.15:
            iris_size = min(28, int(28 * self.eye_openness))
            px = cx + self.pupil_x * 15
            py = cy + self.pupil_y * 10
            
            # Iris gradient
            grad = QRadialGradient(QPointF(px, py), iris_size)
            grad.setColorAt(0, QColor("#0066CC"))
            grad.setColorAt(0.4, QColor("#003399"))
            grad.setColorAt(1, QColor("#000033"))
            painter.setBrush(QBrush(grad))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(px, py), iris_size, max(3, int(iris_size * self.eye_openness)))
            
            # Pupil
            if self.eye_openness > 0.3:
                pupil_size = min(14, int(14 * self.eye_openness))
                painter.setBrush(QColor("#000000"))
                painter.drawEllipse(QPointF(px, py), pupil_size, max(2, int(pupil_size * self.eye_openness)))
                
                # Highlight
                painter.setBrush(QColor("#FFFFFF"))
                painter.drawEllipse(
                    QPointF(px - pupil_size*0.4, py - pupil_size*0.4),
                    pupil_size*0.25,
                    pupil_size*0.25
                )

# ==============================================================================
# CIRCULAR MENU BUTTON
# ==============================================================================

class CircularMenuButton(QWidget):
    """Circular button for main menu"""
    
    clicked = pyqtSignal(str)
    
    def __init__(self, icon, label, command, color=None, parent=None):
        super().__init__(parent)
        self.command = command
        self.label_text = label
        self.color = color or COLOR_PRIMARY
        self.active = False
        self.hover = False
        self.pulse_phase = 0
        
        self.setFixedSize(130, 130)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(4)
        
        # Icon label
        self.icon_label = QLabel(icon)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setStyleSheet(f"background:transparent; font-size:38px; color:{COLOR_TEXT};")
        
        # Text label
        self.text_label = QLabel(label)
        self.text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.text_label.setWordWrap(True)
        self.text_label.setStyleSheet(
            f"background:transparent; color:{COLOR_TEXT}; "
            f"font-size:11px; font-weight:bold;"
        )
        
        layout.addWidget(self.icon_label)
        layout.addWidget(self.text_label)
        
        self.pulse_timer = QTimer()
        self.pulse_timer.timeout.connect(self._pulse)
    
    def _pulse(self):
        """Pulse animation"""
        self.pulse_phase = (self.pulse_phase + 0.15) % (2 * math.pi)
        self.update()
    
    def set_active(self, active):
        """Set active state"""
        self.active = active
        if active:
            self.pulse_timer.start(40)
        else:
            self.pulse_timer.stop()
        self.update()
    
    def enterEvent(self, event):
        """Mouse enter"""
        self.hover = True
        self.update()
    
    def leaveEvent(self, event):
        """Mouse leave"""
        self.hover = False
        self.update()
    
    def mousePressEvent(self, event):
        """Mouse press"""
        self.clicked.emit(self.command)
    
    def paintEvent(self, event):
        """Draw circular button"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        w = self.width()
        h = self.height()
        cx = w // 2
        cy = h // 2
        r = min(w, h) // 2 - 5
        
        # Glow effect
        if self.active or self.hover:
            glow_r = r + (8 if self.active else 4)
            glow_alpha = int(80 + 40 * math.sin(self.pulse_phase)) if self.active else 60
            glow = QColor(self.color)
            glow.setAlpha(glow_alpha)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(glow, 6))
            painter.drawEllipse(QPoint(cx, cy), glow_r, glow_r)
        
        # Background gradient
        grad = QRadialGradient(QPointF(cx, cy), r)
        if self.active:
            grad.setColorAt(0, QColor("#3D0055"))
            grad.setColorAt(1, QColor("#1A0028"))
        else:
            grad.setColorAt(0, QColor("#1A0030"))
            grad.setColorAt(1, QColor("#08001A"))
        
        painter.setBrush(QBrush(grad))
        
        border_color = QColor(self.color) if (self.active or self.hover) else QColor(COLOR_SECONDARY)
        border_width = 3 if (self.active or self.hover) else 2
        painter.setPen(QPen(border_color, border_width))
        
        painter.drawEllipse(QPoint(cx, cy), r, r)

# ==============================================================================
# BASE OVERLAY PANEL
# ==============================================================================

class BasePanel(QFrame):
    """Base class for overlay panels"""
    
    close_requested = pyqtSignal()
    
    def __init__(self, title, parent=None):
        super().__init__(parent)
        
        self.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
                    stop:0 #0D0020, stop:1 #050010);
                border: 2px solid {COLOR_SECONDARY};
                border-radius: 20px;
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 20, 25, 20)
        layout.setSpacing(15)
        
        # Header
        header = QHBoxLayout()
        
        title_label = QLabel(title)
        title_label.setStyleSheet(
            f"color:{COLOR_ACCENT}; font-size:22px; "
            f"font-weight:bold; border:none; background:transparent;"
        )
        
        close_btn = QPushButton("X")
        close_btn.setFixedSize(40, 40)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background: {COLOR_ERROR}33;
                color: {COLOR_ERROR};
                border: 2px solid {COLOR_ERROR};
                border-radius: 20px;
                font-size: 16px;
                font-weight: bold;
            }}
            QPushButton:hover {{ background: {COLOR_ERROR}66; }}
        """)
        close_btn.clicked.connect(self.close_requested.emit)
        
        header.addWidget(title_label)
        header.addStretch()
        header.addWidget(close_btn)
        
        layout.addLayout(header)
        
        # Divider
        divider = QFrame()
        divider.setFixedHeight(2)
        divider.setStyleSheet(
            f"background: qlineargradient(x1:0,y1:0,x2:1,y2:0, "
            f"stop:0 transparent, stop:0.5 {COLOR_SECONDARY}, stop:1 transparent); "
            f"border:none;"
        )
        layout.addWidget(divider)
        
        self.content_layout = layout
    
    def add_label(self, text, color=None, size=14, bold=False):
        """Add styled label"""
        label = QLabel(text)
        label.setWordWrap(True)
        label.setStyleSheet(
            f"color:{color or COLOR_TEXT}; font-size:{size}px; "
            f"{'font-weight:bold;' if bold else ''} "
            f"background:transparent; border:none;"
        )
        return label
    
    def add_button(self, text, color=None, callback=None):
        """Add styled button"""
        button = QPushButton(text)
        button.setFixedHeight(48)
        button.setStyleSheet(f"""
            QPushButton {{
                background: {color or COLOR_PRIMARY}22;
                border: 2px solid {color or COLOR_PRIMARY};
                border-radius: 12px;
                color: {color or COLOR_PRIMARY};
                font-size: 15px;
                font-weight: bold;
            }}
            QPushButton:hover {{ background: {color or COLOR_PRIMARY}44; }}
            QPushButton:pressed {{ background: {color or COLOR_PRIMARY}66; }}
        """)
        
        if callback:
            button.clicked.connect(callback)
        
        return button

# ==============================================================================
# ATTENDANCE PANEL
# ==============================================================================

class AttendancePanel(BasePanel):
    """Attendance management panel"""
    
    def __init__(self, voice, parent=None):
        super().__init__("Attendance System", parent)
        self.voice = voice
        self._build_menu()
    
    def _build_menu(self):
        """Build main menu"""
        self.content_layout.addWidget(
            self.add_label("Select an option:", COLOR_PRIMARY, 16, True)
        )
        
        options = [
            ("Register New Student", "register"),
            ("Mark Attendance", "mark"),
            ("View Records", "view")
        ]
        
        for label, command in options:
            btn = self.add_button(label, COLOR_PRIMARY)
            btn.clicked.connect(lambda c=command: self._handle_action(c))
            self.content_layout.addWidget(btn)
        
        self.content_layout.addStretch()
        self.voice.speak("Attendance system ready")
    
    def _handle_action(self, action):
        """Handle button action"""
        if action == "register":
            self.voice.speak("Registration feature coming soon")
        elif action == "mark":
            self.voice.speak("Mark attendance feature coming soon")
        elif action == "view":
            self.voice.speak("View records feature coming soon")

# ==============================================================================
# QUOTES PANEL
# ==============================================================================

class QuotesPanel(BasePanel):
    """Motivational quotes panel"""
    
    def __init__(self, voice, parent=None):
        super().__init__("Motivational Quotes", parent)
        self.voice = voice
        self._build_ui()
    
    def _build_ui(self):
        """Build quotes interface"""
        # Quote display
        self.quote_frame = QFrame()
        self.quote_frame.setStyleSheet(f"""
            QFrame {{
                background: qradialgradient(cx:0.5,cy:0.5,radius:0.7,
                    stop:0 #1A0035, stop:1 #050010);
                border: 2px solid {COLOR_SECONDARY};
                border-radius: 15px;
            }}
        """)
        
        frame_layout = QVBoxLayout(self.quote_frame)
        frame_layout.setContentsMargins(20, 20, 20, 20)
        
        self.quote_text = QLabel("")
        self.quote_text.setWordWrap(True)
        self.quote_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.quote_text.setStyleSheet(
            f"color:{COLOR_TEXT}; font-size:17px; font-style:italic; "
            f"background:transparent; border:none;"
        )
        
        self.author_text = QLabel("")
        self.author_text.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.author_text.setStyleSheet(
            f"color:{COLOR_ACCENT}; font-size:14px; font-weight:bold; "
            f"background:transparent; border:none;"
        )
        
        frame_layout.addWidget(self.quote_text)
        frame_layout.addWidget(self.author_text)
        
        self.content_layout.addWidget(self.quote_frame)
        
        # Buttons
        btn_row = QHBoxLayout()
        btn_row.addWidget(self.add_button("New Quote", COLOR_PRIMARY, self._load_quote))
        btn_row.addWidget(self.add_button("Read Aloud", COLOR_SUCCESS, self._read_aloud))
        self.content_layout.addLayout(btn_row)
        
        self.content_layout.addStretch()
        
        self.current_quote = None
        self._load_quote()
    
    def _load_quote(self):
        """Load random quote"""
        quote_text, author = random.choice(QUOTES_DATABASE)
        self.current_quote = (quote_text, author)
        self.quote_text.setText(f'"{quote_text}"')
        self.author_text.setText(f"- {author}")
    
    def _read_aloud(self):
        """Read current quote"""
        if self.current_quote:
            self.voice.speak(self.current_quote[0])

# ==============================================================================
# MAIN SMART MIRROR
# ==============================================================================

class SmartMirror(QMainWindow):
    """Main smart mirror application"""
    
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("Smart Mirror System")
        self.resize(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.setStyleSheet(f"background: {COLOR_BG};")
        
        self.awake = False
        self.current_panel = None
        self.last_motion = 0
        
        # Initialize voice engine
        self.voice = VoiceEngine()
        self.voice.command_detected.connect(self._handle_voice)
        self.voice.speaking_done.connect(self._on_speak_done)
        
        # Build UI
        self._build_ui()
        self._start_clock()
        self._start_motion_detection()
        
        # Start wake listener
        QTimer.singleShot(1000, self._start_wake_listener)
    
    def _build_ui(self):
        """Build user interface"""
        self.central = QWidget()
        self.setCentralWidget(self.central)
        
        self.stack = QStackedLayout(self.central)
        
        # Sleep screen
        self.sleep_screen = QWidget()
        self.sleep_screen.setStyleSheet(f"background:{COLOR_BG};")
        sleep_layout = QVBoxLayout(self.sleep_screen)
        sleep_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        hint = QLabel("Say 'Wake Up' or move to activate")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet(
            f"color:{COLOR_TEXT_DIM}; font-size:18px; font-style:italic;"
        )
        sleep_layout.addWidget(hint)
        
        # Main screen
        self.main_screen = QWidget()
        self._build_main_screen()
        
        self.stack.addWidget(self.sleep_screen)
        self.stack.addWidget(self.main_screen)
        self.stack.setCurrentWidget(self.sleep_screen)
    
    def _build_main_screen(self):
        """Build main interface"""
        layout = QVBoxLayout(self.main_screen)
        layout.setContentsMargins(30, 15, 30, 15)
        
        # Top bar
        top_bar = QHBoxLayout()
        
        self.time_label = QLabel("00:00")
        self.time_label.setStyleSheet(
            f"color:{COLOR_PRIMARY}; font-size:36px; font-weight:bold;"
        )
        
        self.date_label = QLabel("Loading...")
        self.date_label.setStyleSheet(
            f"color:{COLOR_SECONDARY}; font-size:14px;"
        )
        
        self.greeting_label = QLabel("")
        self.greeting_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.greeting_label.setStyleSheet(
            f"color:{COLOR_ACCENT}; font-size:26px; font-weight:bold;"
        )
        
        top_left = QVBoxLayout()
        top_left.addWidget(self.time_label)
        top_left.addWidget(self.date_label)
        
        top_bar.addLayout(top_left)
        top_bar.addStretch()
        top_bar.addWidget(self.greeting_label)
        
        layout.addLayout(top_bar)
        
        # Eyes center
        eyes_container = QHBoxLayout()
        self.eyes = EyesWidget()
        eyes_container.addStretch()
        eyes_container.addWidget(self.eyes)
        eyes_container.addStretch()
        layout.addLayout(eyes_container)
        
        # Status label
        self.status_label = QLabel("Listening for commands...")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet(
            f"color:{COLOR_PRIMARY}; font-size:14px;"
        )
        layout.addWidget(self.status_label)
        
        # Menu
        self.menu_widget = QWidget()
        self.menu_widget.setFixedHeight(170)
        menu_layout = QHBoxLayout(self.menu_widget)
        menu_layout.setSpacing(25)
        
        menu_items = [
            ("USER", "Attendance", "attendance", COLOR_PRIMARY),
            ("LIGHT", "Quotes", "quotes", COLOR_ACCENT),
            ("CAMERA", "Photos", "photos", "#FF69B4"),
            ("BELL", "Announce", "announce", COLOR_SUCCESS),
            ("GAME", "Games", "games", COLOR_SECONDARY),
        ]
        
        self.menu_buttons = []
        for icon, label, cmd, color in menu_items:
            btn = CircularMenuButton(icon, label, cmd, color)
            btn.clicked.connect(self._handle_menu)
            menu_layout.addWidget(btn)
            self.menu_buttons.append(btn)
        
        self.menu_widget.hide()
        layout.addWidget(self.menu_widget)
        
        # Overlay container
        self.overlay_container = QWidget(self.main_screen)
        self.overlay_container.setGeometry(40, 40, SCREEN_WIDTH-80, SCREEN_HEIGHT-80)
        self.overlay_container.hide()
    
    def _start_clock(self):
        """Start clock timer"""
        timer = QTimer(self)
        timer.timeout.connect(self._update_clock)
        timer.start(1000)
        self._update_clock()
    
    def _update_clock(self):
        """Update time and date"""
        now = datetime.now()
        self.time_label.setText(now.strftime("%H:%M"))
        self.date_label.setText(now.strftime("%A, %d %B %Y"))
    
    def _wake_up(self):
        """Wake up mirror"""
        if self.awake:
            return
        
        self.awake = True
        self.stack.setCurrentWidget(self.main_screen)
        
        # Set greeting
        hour = datetime.now().hour
        if hour < 12:
            greeting = "Good Morning"
        elif hour < 17:
            greeting = "Good Afternoon"
        else:
            greeting = "Good Evening"
        
        self.greeting_label.setText(greeting)
        
        # Animate eyes
        self.eyes.wake_up()
        self.eyes.start_talking()
        
        # Speak greeting
        self.voice.speak(f"{greeting}. Welcome to Smart Mirror. How can I help you?")
        
        QTimer.singleShot(2500, self._show_menu)
        self.voice.start_listening()
    
    def _show_menu(self):
        """Show main menu"""
        self.menu_widget.show()
        self.status_label.setText("Say: attendance, quotes, photos, announce, or games")
    
    def _go_to_sleep(self):
        """Go to sleep mode"""
        if not self.awake:
            return
        
        self.awake = False
        self.eyes.sleep()
        self.eyes.stop_talking()
        self.menu_widget.hide()
        self._close_panel()
        self.voice.stop_listening()
        self.voice.speak("Goodbye. See you soon.")
        
        QTimer.singleShot(1500, lambda: self.stack.setCurrentWidget(self.sleep_screen))
    
    def _handle_menu(self, command):
        """Handle menu button click"""
        for btn in self.menu_buttons:
            btn.set_active(btn.command == command)
        
        self.status_label.setText(f"Loading {command}...")
        self.voice.speak(command)
        
        QTimer.singleShot(300, lambda: self._open_panel(command))
    
    def _open_panel(self, module):
        """Open feature panel"""
        self._close_panel()
        self.overlay_container.show()
        
        if module == "attendance":
            panel = AttendancePanel(self.voice, self.overlay_container)
        elif module == "quotes":
            panel = QuotesPanel(self.voice, self.overlay_container)
        else:
            self.voice.speak(f"{module} feature coming soon")
            self.overlay_container.hide()
            return
        
        panel.close_requested.connect(self._close_panel)
        panel.setGeometry(0, 0, SCREEN_WIDTH-80, SCREEN_HEIGHT-80)
        panel.show()
        
        self.current_panel = panel
    
    def _close_panel(self):
        """Close current panel"""
        if self.current_panel:
            self.current_panel.hide()
            self.current_panel.deleteLater()
            self.current_panel = None
        
        self.overlay_container.hide()
        
        for btn in self.menu_buttons:
            btn.set_active(False)
        
        self.status_label.setText("Say a command or click an option")
    
    def _handle_voice(self, text):
        """Handle voice command"""
        print(f"[COMMAND] {text}")
        
        # Wake/sleep commands
        if "wake" in text or "wakeup" in text:
            if not self.awake:
                self._wake_up()
            return
        
        if "sleep" in text or "goodbye" in text or "bye" in text:
            if self.awake:
                self._go_to_sleep()
            return
        
        if "close" in text or "back" in text or "menu" in text:
            self._close_panel()
            return
        
        if not self.awake:
            return
        
        # Feature navigation
        if "attendance" in text:
            self._handle_menu("attendance")
        elif "quote" in text:
            self._handle_menu("quotes")
        elif "photo" in text or "camera" in text:
            self._handle_menu("photos")
        elif "announce" in text:
            self._handle_menu("announce")
        elif "game" in text or "play" in text:
            self._handle_menu("games")
    
    def _on_speak_done(self):
        """Speech finished callback"""
        self.eyes.stop_talking()
    
    def _start_wake_listener(self):
        """Start background wake word listener"""
        if not VOICE_AVAILABLE:
            return
        
        def always_listen():
            recognizer = sr.Recognizer()
            recognizer.energy_threshold = 300
            
            while True:
                if self.awake:
                    time.sleep(1)
                    continue
                
                try:
                    with sr.Microphone() as source:
                        recognizer.adjust_for_ambient_noise(source, duration=0.3)
                        audio = recognizer.listen(source, timeout=5, phrase_time_limit=4)
                        text = recognizer.recognize_google(audio).lower()
                        
                        if "wake" in text:
                            QTimer.singleShot(0, self._wake_up)
                except:
                    pass
        
        threading.Thread(target=always_listen, daemon=True).start()
    
    def _start_motion_detection(self):
        """Start PIR motion detection"""
        if not GPIO_AVAILABLE:
            return
        
        def motion_loop():
            time.sleep(30)  # Initial warm-up
            
            while True:
                try:
                    if GPIO.input(PIR_PIN) == GPIO.HIGH:
                        now = time.time()
                        if not self.awake and (now - self.last_motion) > 10:
                            self.last_motion = now
                            QTimer.singleShot(0, self._wake_up)
                    time.sleep(0.3)
                except:
                    time.sleep(1)
        
        threading.Thread(target=motion_loop, daemon=True).start()
    
    def keyPressEvent(self, event):
        """Handle keyboard shortcuts"""
        if event.key() == Qt.Key.Key_W:
            self._wake_up()
        elif event.key() == Qt.Key.Key_S:
            self._go_to_sleep()
        elif event.key() == Qt.Key.Key_Escape:
            self._close_panel()
    
    def resizeEvent(self, event):
        """Handle window resize"""
        super().resizeEvent(event)
        if hasattr(self, 'overlay_container'):
            self.overlay_container.setGeometry(
                40, 40,
                self.width()-80,
                self.height()-80
            )
    
    def closeEvent(self, event):
        """Handle window close"""
        if GPIO_AVAILABLE:
            try:
                GPIO.cleanup()
            except:
                pass
        event.accept()

# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    # Dark palette
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(COLOR_BG))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(COLOR_TEXT))
    palette.setColor(QPalette.ColorRole.Base, QColor("#0A0010"))
    palette.setColor(QPalette.ColorRole.Text, QColor(COLOR_TEXT))
    app.setPalette(palette)
    
    # Create and show window
    window = SmartMirror()
    window.showFullScreen()
    
    print("\nSmart Mirror System Active")
    print("Press W - Wake Up")
    print("Press S - Sleep")
    print("Press ESC - Close Panel")
    print("Say 'Wake Up' - Voice Activate\n")
    
    sys.exit(app.exec())
