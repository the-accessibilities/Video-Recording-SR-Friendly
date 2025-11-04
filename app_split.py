import os
import subprocess
import sys
import shutil

def check_ffmpeg():
    """Check if FFmpeg is installed and accessible."""
    if shutil.which("ffmpeg") is None:
        print("Error: FFmpeg is not installed or not in your PATH.")
        print("Please install FFmpeg before running this script.")
        print("Download from: https://ffmpeg.org/download.html")
        sys.exit(1)

def find_video_file():
    """Find the only video file in the current directory."""
    video_extensions = (".mp4", ".mov", ".avi", ".mkv", ".flv", ".wmv", ".m4v")
    files = [f for f in os.listdir('.') if f.lower().endswith(video_extensions)]
    if len(files) == 0:
        print("No video files found in this folder.")
        sys.exit(1)
    elif len(files) > 1:
        print("Multiple video files found. Please leave only one video file in the folder.")
        sys.exit(1)
    return files[0]

def timestamp_to_seconds(timestamp):
    """Convert hour:minute:second:millisecond to float seconds."""
    try:
        h, m, s, ms = map(int, timestamp.split(":"))
        return h * 3600 + m * 60 + s + (ms / 1000)
    except ValueError:
        print("Invalid timestamp format. Use hour:minute:second:millisecond (e.g., 0:1:36:0).")
        sys.exit(1)

def get_video_duration(file_path):
    """Get video duration in seconds using ffprobe."""
    cmd = [
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", file_path
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        return float(result.stdout.strip())
    except ValueError:
        print("Could not read video duration.")
        sys.exit(1)

def trim_video(input_file, timestamp, direction):
    """Trim video using FFmpeg (lossless, no re-encoding)."""
    base, ext = os.path.splitext(input_file)
    output_file = f"{base}-trimmed{ext}"

    if os.path.exists(output_file):
        overwrite = input(f'"{output_file}" already exists. Overwrite? (y/n): ').strip().lower()
        if overwrite != 'y':
            print("Operation cancelled.")
            sys.exit(0)
        os.remove(output_file)

    duration = get_video_duration(input_file)

    if direction == 1:
        # Trim everything BEFORE the timestamp — keep from timestamp to end
        start = timestamp
        cmd = [
            "ffmpeg", "-y", "-ss", str(start), "-i", input_file,
            "-c", "copy", output_file
        ]
    elif direction == 2:
        # Trim everything AFTER the timestamp — keep from start to timestamp
        end = timestamp
        if end > duration:
            print("Timestamp is longer than the video duration.")
            sys.exit(1)
        cmd = [
            "ffmpeg", "-y", "-i", input_file,
            "-t", str(end), "-c", "copy", output_file
        ]
    else:
        print("Invalid selection. Enter 1 for before or 2 for after.")
        sys.exit(1)

    print("Trimming in progress...")
    subprocess.run(cmd, check=True)
    print(f"Trim complete. Saved as: {output_file}")

def main():
    print("=== Video Trimmer ===")
    check_ffmpeg()
    video_file = find_video_file()
    print(f"Found video file: {video_file}\n")

    try:
        direction = int(input("Do you want to trim BEFORE or AFTER the timestamp? (1 = before, 2 = after): "))
    except ValueError:
        print("Invalid input. Enter 1 or 2.")
        sys.exit(1)

    timestamp_input = input("Enter timestamp (hour:minute:second:millisecond): ").strip()
    timestamp_seconds = timestamp_to_seconds(timestamp_input)

    trim_video(video_file, timestamp_seconds, direction)

if __name__ == "__main__":
    main()
