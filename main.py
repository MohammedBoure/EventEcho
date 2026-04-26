import ctypes
import time
import pickle
import os
import sys
import keyboard 
from pynput import mouse

# Win32 API Settings
PUL = ctypes.POINTER(ctypes.c_ulong)

class KeyBdInput(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort), 
                ("wScan", ctypes.c_ushort), 
                ("dwFlags", ctypes.c_ulong), 
                ("time", ctypes.c_ulong), 
                ("dwExtraInfo", PUL)]

class MouseInput(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), 
                ("dy", ctypes.c_long), 
                ("mouseData", ctypes.c_ulong), 
                ("dwFlags", ctypes.c_ulong), 
                ("time", ctypes.c_ulong), 
                ("dwExtraInfo", PUL)]

class Input_I(ctypes.Union):
    _fields_ = [("ki", KeyBdInput), ("mi", MouseInput)]

class Input(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong), ("ii", Input_I)]

# Constants
INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
KEYEVENTF_SCANCODE = 0x0008
KEYEVENTF_KEYUP = 0x0002

# ==========================================
# Configuration Path
PRESET_RECORDING_PATH = r"C:\Users\AES\Desktop\record_event\game_rec_20251229_074456.pkl"
# ==========================================

def run_as_admin():
    """Ensure the script runs with administrative privileges for SendInput to work in games."""
    if not ctypes.windll.shell32.IsUserAnAdmin():
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
        sys.exit()

run_as_admin()

def press_key(scan_code):
    ii_ = Input_I()
    ii_.ki = KeyBdInput(0, scan_code, KEYEVENTF_SCANCODE, 0, ctypes.pointer(ctypes.c_ulong(0)))
    ctypes.windll.user32.SendInput(1, ctypes.pointer(Input(ctypes.c_ulong(INPUT_KEYBOARD), ii_)), ctypes.sizeof(Input))

def release_key(scan_code):
    ii_ = Input_I()
    ii_.ki = KeyBdInput(0, scan_code, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0, ctypes.pointer(ctypes.c_ulong(0)))
    ctypes.windll.user32.SendInput(1, ctypes.pointer(Input(ctypes.c_ulong(INPUT_KEYBOARD), ii_)), ctypes.sizeof(Input))

def mouse_event(flags, x=0, y=0):
    # Normalize coordinates to 65535 system for absolute movement
    nx = int(x * 65535 / ctypes.windll.user32.GetSystemMetrics(0))
    ny = int(y * 65535 / ctypes.windll.user32.GetSystemMetrics(1))
    
    ii_ = Input_I()
    ii_.mi = MouseInput(nx, ny, 0, flags, 0, ctypes.pointer(ctypes.c_ulong(0)))
    ctypes.windll.user32.SendInput(1, ctypes.pointer(Input(ctypes.c_ulong(INPUT_MOUSE), ii_)), ctypes.sizeof(Input))

# Recording Variables
actions = []
recording = False
playing = False
is_mouse_down = False
current_file = None

def on_key_event(event):
    if recording:
        actions.append(('k_down' if event.event_type == 'down' else 'k_up', event.scan_code, time.perf_counter()))

def on_click(x, y, button, pressed):
    global is_mouse_down
    if recording:
        is_mouse_down = pressed
        btn = 'left' if button == mouse.Button.left else 'right'
        event_type = f'{btn}_{"down" if pressed else "up"}'
        actions.append((event_type, (x, y), time.perf_counter()))

def on_move(x, y):
    # Only record movement while pressed to simulate "drag" or "selection"
    if recording and is_mouse_down:
        actions.append(('m_move', (x, y), time.perf_counter()))

def play_from_file(file_path):
    global playing
    if not os.path.exists(file_path) or playing: return
    
    playing = True
    print(f"▶️ Playing: {file_path}")
    with open(file_path, 'rb') as f:
        recorded_data = pickle.load(f)

    if recorded_data:
        start_time = recorded_data[0][2]
        for event_type, value, timestamp in recorded_data:
            time.sleep(max(0, timestamp - start_time))
            start_time = timestamp
            
            if event_type == 'k_down': press_key(value)
            elif event_type == 'k_up': release_key(value)
            elif event_type == 'left_down': 
                mouse_event(MOUSEEVENTF_LEFTDOWN | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_MOVE, value[0], value[1])
            elif event_type == 'left_up': 
                mouse_event(MOUSEEVENTF_LEFTUP | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_MOVE, value[0], value[1])
            elif event_type == 'right_down': 
                mouse_event(0x0008 | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_MOVE, value[0], value[1])
            elif event_type == 'right_up': 
                mouse_event(0x0010 | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_MOVE, value[0], value[1])
            elif event_type == 'm_move': 
                mouse_event(MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE, value[0], value[1])

    print("🏁 Done.")
    playing = False

def start_rec():
    global recording, actions
    actions = []
    recording = True
    print("🔴 Recording...")

def stop_rec():
    global recording, current_file
    if recording:
        recording = False
        current_file = f"rec_{time.strftime('%H%M%S')}.pkl"
        with open(current_file, 'wb') as f: 
            pickle.dump(actions, f)
        print(f"✅ Saved: {current_file}")

# Initialize Listeners
keyboard.hook(on_key_event)
mouse.Listener(on_click=on_click, on_move=on_move).start()

# Define Hotkeys
keyboard.add_hotkey('ctrl+alt+r', start_rec)
keyboard.add_hotkey('ctrl+alt+s', stop_rec)
keyboard.add_hotkey('ctrl+alt+p', lambda: play_from_file(current_file) if current_file else None)
keyboard.add_hotkey('ctrl+alt+i', lambda: play_from_file(PRESET_RECORDING_PATH))

print("🚀 Improved Recorder (Selection/Drag Fix) Active.")
print("Hotkeys: [R]ecord, [S]top, [P]lay Current, [I]mport Preset, [Q]uit")
keyboard.wait('ctrl+alt+q')