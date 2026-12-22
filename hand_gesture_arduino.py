import argparse
import sys
import time
from pathlib import Path

try:
    import cv2
    import mediapipe as mp
    import serial
    from mediapipe.tasks.python import BaseOptions, vision
    from serial.tools import list_ports
except ImportError as error:
    sys.exit(f"Missing module: {error}\nRun: python -m pip install -r requirements.txt")

# Hand detection model by Google MediaPipe (Apache License 2.0).
MODEL_PATH = Path(__file__).with_name("hand_landmarker.task")
WINDOW_NAME = "Hand Tracking"
BAUD_RATE = 9600

# The Uno resets when its port opens and misses anything sent before it is ready.
ARDUINO_STARTUP_SECONDS = 2

# USB vendor IDs: Arduino (2), CH340, FTDI, CP210x
ARDUINO_VENDOR_IDS = {0x2341, 0x2A03, 0x1A86, 0x0403, 0x10C4}

THUMB_TIP = 4
FINGER_TIPS = [8, 12, 16, 20]  # Index, middle, ring, pinky


class ArduinoLink:
    def __init__(self, port):
        self.connection = serial.Serial(port, BAUD_RATE, timeout=1, write_timeout=1)
        self.ready_at = time.monotonic() + ARDUINO_STARTUP_SECONDS

    def send(self, fingers):
        if time.monotonic() >= self.ready_at:
            self.connection.write(bytes(fingers))

    def close(self):
        self.connection.close()


def find_arduino_port():
    ports = [p.device for p in list_ports.comports() if p.vid in ARDUINO_VENDOR_IDS]
    if len(ports) > 1:
        print(f"Several possible Arduino ports: {', '.join(ports)}. Choose one with --port.")
        return None
    if not ports:
        print("No Arduino found. Check the USB cable, or set the port with --port.")
        return None
    return ports[0]


def connect_arduino(port):
    port = port or find_arduino_port()
    if port is None:
        return None
    try:
        link = ArduinoLink(port)
    except (serial.SerialException, ValueError) as error:
        print(f"Could not open {port}: {error}")
        print("Close the Arduino Serial Monitor and check the port name.")
        return None
    print(f"Arduino connected on {port}")
    return link


def open_camera(index):
    indexes = range(4) if index is None else [index]
    for i in indexes:
        camera = cv2.VideoCapture(i)
        if camera.isOpened() and camera.read()[0]:
            camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            print(f"Using camera {i}")
            return camera
        camera.release()
    return None


def create_landmarker():
    # Loaded as bytes because MediaPipe can fail on Windows paths with non-ASCII characters.
    options = vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_buffer=MODEL_PATH.read_bytes()),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
    )
    return vision.HandLandmarker.create_from_options(options)


def detect_fingers(landmarks):
    """Return [thumb, index, middle, ring, pinky], where 1 is up and 0 is down."""
    # In the mirrored image this suits the back of the left hand or the right palm.
    thumb = int(landmarks[THUMB_TIP].x < landmarks[THUMB_TIP - 1].x)
    fingers = [int(landmarks[tip].y < landmarks[tip - 2].y) for tip in FINGER_TIPS]
    return [thumb, *fingers]


def draw_hand(image, landmarks):
    height, width = image.shape[:2]
    points = [(int(p.x * width), int(p.y * height)) for p in landmarks]
    for connection in vision.HandLandmarksConnections.HAND_CONNECTIONS:
        cv2.line(image, points[connection.start], points[connection.end], (224, 224, 224), 2)
    for point in points:
        cv2.circle(image, point, 3, (0, 0, 255), -1)


def run(camera, landmarker, arduino):
    previous_fingers = None
    last_timestamp = -1

    while True:
        success, image = camera.read()
        if not success:
            print("The camera stopped sending images.")
            return

        image = cv2.flip(image, 1)
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        # MediaPipe rejects timestamps that do not increase.
        last_timestamp = max(last_timestamp + 1, time.monotonic_ns() // 1_000_000)
        result = landmarker.detect_for_video(
            mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), last_timestamp
        )

        if result.hand_landmarks:
            landmarks = result.hand_landmarks[0]
            fingers = detect_fingers(landmarks)
            draw_hand(image, landmarks)
            if fingers != previous_fingers:
                print(f"Fingers State: {fingers}")
                previous_fingers = fingers
            if arduino:
                try:
                    # Sent on every frame: the sketch turns the LEDs off after 1 s of silence.
                    arduino.send(fingers)
                except serial.SerialException as error:
                    print(f"Arduino disconnected: {error}")
                    print("Continuing without it. Reconnect it and restart the program.")
                    arduino = None

        cv2.imshow(WINDOW_NAME, image)
        if cv2.waitKey(1) & 0xFF == 27:
            return
        if cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) < 1:
            return


def parse_arguments():
    parser = argparse.ArgumentParser(description="Control five LEDs with your fingers.")
    parser.add_argument("--port", help="Arduino port, such as COM8 (default: detect)")
    parser.add_argument("--camera", type=int, help="camera number (default: first that works)")
    parser.add_argument("--no-arduino", action="store_true", help="run without an Arduino")
    return parser.parse_args()


def main():
    args = parse_arguments()

    if not MODEL_PATH.exists():
        sys.exit(f"Missing model file: {MODEL_PATH}\nDownload the complete repository again.")

    camera = open_camera(args.camera)
    if camera is None:
        sys.exit("No working camera found. Check that it is connected, allowed and not in use.")

    arduino = None if args.no_arduino else connect_arduino(args.port)
    if arduino is None:
        print("Running without an Arduino. Hand tracking still works.")

    print("Press Esc in the video window to stop.")
    try:
        with create_landmarker() as landmarker:
            run(camera, landmarker, arduino)
    except KeyboardInterrupt:
        pass
    finally:
        camera.release()
        cv2.destroyAllWindows()
        if arduino:
            arduino.close()


if __name__ == "__main__":
    main()
