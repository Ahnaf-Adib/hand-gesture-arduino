# Hand Gesture LED Controller

Control five LEDs with your fingers. A webcam tracks your hand, and an Arduino lights one LED for each raised finger.

## Requirements:

- Python 3.10 - 3.14 (64-bit)
- Webcam
- Arduino Uno and USB cable
- 5 LEDs (2 green, 1 yellow, 2 red)
- 5 x 220 Ω resistors
- Breadboard and jumper wires

## Arduino:

<img src="circuit.png" alt="Arduino" width="400">

1. Build the circuit shown above.

2. Connect the Arduino to your computer with the USB cable.

3. Open `hand_gesture_controller/hand_gesture_controller.ino`, then upload it to your Arduino.

## Python Instructions:

1. Click **Code > Download ZIP** at the top of this page, then unzip it.

2. Open a terminal in the project folder.

3. Install the required dependencies:

    ```bash
    pip install -r requirements.txt
    ```

4. Run the program:

    ```bash
    python hand_gesture_arduino.py
    ```

The Arduino is found automatically. To choose the port yourself, add it to the command, for example `python hand_gesture_arduino.py --port COM8`.

## Usage:

Show the back of your left hand or the palm of your right hand to the camera. Each raised finger lights its LED, from the thumb (left) to the pinky (right).

To exit the program, press Esc in the video window.
