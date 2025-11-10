import pyautogui
import time
import datetime
import subprocess
import os
import json
import ctypes
import sys

# ===============================
# CONFIGURATION
# ===============================
PCMARK_EXE = r"C:\Program Files (x86)\Steam\steamapps\common\PCMark 10\bin\x64\PCMark10.exe"

RUN_BUTTON_POS = (1639, 1086)  # <-- replace with your coordinates
BENCHMARK_DURATION = 1800  # 30 minutes
PAUSE_BETWEEN_RUNS = 120   # 2 minutes
NUM_RUNS = 10

LOG_FILE = "pcmark10_automation_log.txt"
STATE_FILE = "pcmark10_state.json"

# ===============================
# UTILITIES
# ===============================
def is_admin():
    """Return True if script is running as admin."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False


def elevate():
    """Restart script as admin if not elevated."""
    if not is_admin():
        print("\n⚠️  This script must be run as Administrator.")
        print("Attempting to relaunch with elevated privileges...\n")
        # Relaunch as admin
        params = " ".join([f'"{arg}"' for arg in sys.argv])
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)
        sys.exit()


def log(msg):
    """Write timestamped messages to log file."""
    timestamp = datetime.datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")
    entry = f"{timestamp} {msg}"
    print(entry)
    with open(LOG_FILE, "a") as f:
        f.write(entry + "\n")


def save_state(state):
    """Save current test state to JSON (for crash detection)."""
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)


def load_state():
    """Load previous test state (if any)."""
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return None


def mark_reboot_if_needed():
    """Detect if previous run ended unexpectedly (i.e., system crashed)."""
    state = load_state()
    if state and not state.get("completed", True):
        log("⚠️ Detected that the previous test run did NOT complete — likely a system crash or power loss.")
        log(f"   Last recorded start time: {state.get('start_time')}")
    else:
        log("No incomplete runs detected.")
    # Reset state for current session
    save_state({"completed": True})


def start_pcmark():
    """Launch PCMark 10 GUI."""
    log("Launching PCMark 10...")
    subprocess.Popen([PCMARK_EXE])
    time.sleep(20)  # Wait for GUI to load


def start_benchmark():
    """Click the 'Run' button."""
    log("Starting benchmark via GUI automation...")
    pyautogui.moveTo(RUN_BUTTON_POS)
    pyautogui.click()
    log("Clicked 'Run' button.")


# ===============================
# MAIN SCRIPT
# ===============================
def main():
    elevate()  # <-- ensures admin rights before continuing

    log("=== PCMark 10 Stability Test Script Started ===")
    mark_reboot_if_needed()

    run = 0
    while NUM_RUNS is None or run < NUM_RUNS:
        run += 1
        log(f"Starting run #{run}")

        save_state({
            "completed": False,
            "run_number": run,
            "start_time": datetime.datetime.now().isoformat()
        })

        try:
            start_pcmark()
            time.sleep(5)
            start_benchmark()

            log(f"Waiting {BENCHMARK_DURATION/60:.1f} minutes for benchmark to complete...")
            time.sleep(BENCHMARK_DURATION)

        finally:
            os.system("taskkill /f /im PCMark10.exe")
            log("Closed PCMark 10.")

            save_state({"completed": True})
            log(f"Run #{run} completed successfully.")

        log(f"Waiting {PAUSE_BETWEEN_RUNS/60:.1f} minutes before next run...")
        time.sleep(PAUSE_BETWEEN_RUNS)

    log("=== All runs complete ===")


if __name__ == "__main__":
    main()
