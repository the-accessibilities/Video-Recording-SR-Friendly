import os
import subprocess
import datetime
import keyboard
import pyttsx3
import time

# === CONFIG ===

VIDEO_SOURCE = "desktop"
SYSTEM_AUDIO = "Stereo Mix (Realtek(R) Audio)"
MIC_AUDIO = "Microphone (3- Captain 300)"
OUTPUT_DIR = "recordings"
FINAL_OUTPUT = os.path.join(OUTPUT_DIR, "final_recording.mp4")
MAX_SEGMENT_DURATION = 10 * 60  # 10 minutes in seconds

# === INIT ===

os.makedirs(OUTPUT_DIR, exist_ok=True)
engine = pyttsx3.init()
engine.setProperty("rate", 180)

recording = False
segments = []
current_process = None
segment_index = 0
segment_start_time = None

# === FUNCTIONS ===

def say(text):
    engine.say(text)
    engine.runAndWait()

def timestamp():
    return datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

def build_ffmpeg_cmd(filename):
    """Build the FFmpeg command for a new segment."""
    audio_inputs = []
    if SYSTEM_AUDIO:
        audio_inputs.append(f"audio={SYSTEM_AUDIO}")
    if MIC_AUDIO:
        audio_inputs.append(f"audio={MIC_AUDIO}")

    cmd = ["ffmpeg", "-y", "-f", "gdigrab", "-framerate", "30", "-i", VIDEO_SOURCE]

    if len(audio_inputs) == 2:
        cmd.extend(["-f", "dshow", "-i", audio_inputs[0]])
        cmd.extend(["-f", "dshow", "-i", audio_inputs[1]])
        cmd.extend([
            "-filter_complex", "[1:a][2:a]amerge=inputs=2[aout]",
            "-map", "0:v",
            "-map", "[aout]",
            "-ac", "2"
        ])
    elif len(audio_inputs) == 1:
        cmd.extend(["-f", "dshow", "-i", audio_inputs[0]])
        cmd.extend(["-map", "0:v", "-map", "1:a"])

    cmd.extend([
        "-pix_fmt", "yuv420p",
        "-vcodec", "libx264",
        "-preset", "ultrafast",
        "-acodec", "aac",
        filename
    ])
    return cmd

def start_segment(auto=False):
    global current_process, segment_index, segment_start_time
    segment_index += 1
    segment_start_time = time.time()
    filename = os.path.join(OUTPUT_DIR, f"segment_{segment_index}_{timestamp()}.mkv")
    segments.append(filename)
    cmd = build_ffmpeg_cmd(filename)
    current_process = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    if auto:
        say(f"New segment automatically started, segment {segment_index}")
    else:
        say(f"Recording started, segment {segment_index}")

def stop_segment():
    global current_process
    if current_process:
        try:
            current_process.communicate(input=b"q", timeout=5)
        except Exception:
            current_process.terminate()
        current_process = None
        say("Recording paused")

def toggle_recording():
    global recording
    if not recording:
        start_segment()
        recording = True
    else:
        stop_segment()
        recording = False

def finish_recording():
    if recording:
        stop_segment()

    if not segments:
        say("No recording to save.")
        return

    # Combine all segments
    list_file = os.path.join(OUTPUT_DIR, "segments.txt")
    with open(list_file, "w", encoding="utf-8") as f:
        for seg in segments:
            f.write(f"file '{os.path.abspath(seg)}'\n")

    cmd = [
        "ffmpeg",
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", list_file,
        "-c", "copy",
        FINAL_OUTPUT
    ]
    subprocess.run(cmd)
    say("Final video saved.")
    print(f"✅ Final recording saved as: {FINAL_OUTPUT}")

def check_segment_duration():
    """Automatically split segments if duration exceeds MAX_SEGMENT_DURATION."""
    global current_process, segment_start_time, recording
    if recording and current_process:
        elapsed = time.time() - segment_start_time
        if elapsed >= MAX_SEGMENT_DURATION:
            stop_segment()
            start_segment(auto=True)

# === HOTKEYS ===

keyboard.add_hotkey("ctrl+alt+r", toggle_recording)
keyboard.add_hotkey("ctrl+alt+q", finish_recording)

say("Ready to record. Press Control Alt R to start/pause. Control Alt Q to finish.")

# === MAIN LOOP ===

try:
    while True:
        time.sleep(1)
        check_segment_duration()
except KeyboardInterrupt:
    finish_recording()
