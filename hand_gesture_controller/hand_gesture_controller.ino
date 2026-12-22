// Shows finger states from the Python program on five LEDs (Arduino Uno R3).
// Each frame is 5 raw bytes, 0 or 1: thumb, index, middle, ring, pinky.

const uint8_t LED_PINS[] = {2, 3, 4, 5, 6};
const uint8_t FINGER_COUNT = sizeof(LED_PINS);
const unsigned long BAUD_RATE = 9600;

// Frames have no start marker. Bytes in a frame are about 1 ms apart, so a
// longer pause means the next byte starts a new frame.
const unsigned long FRAME_GAP_US = 5000;

// Python is silent when it sees no hand or has closed.
const unsigned long SIGNAL_TIMEOUT_MS = 1000;

uint8_t frame[FINGER_COUNT];
uint8_t bytesReceived = 0;
bool discarding = false;
bool signalActive = false;
unsigned long lastByteUs = 0;
unsigned long lastFrameMs = 0;

void showFrame() {
  for (uint8_t i = 0; i < FINGER_COUNT; i++) {
    digitalWrite(LED_PINS[i], frame[i]);
  }
}

void turnOffLeds() {
  for (uint8_t i = 0; i < FINGER_COUNT; i++) {
    digitalWrite(LED_PINS[i], LOW);
  }
}

void handleByte(uint8_t value) {
  if (discarding) {
    return;
  }

  if (value > 1) {
    bytesReceived = 0;
    discarding = true;
    return;
  }

  frame[bytesReceived++] = value;

  if (bytesReceived == FINGER_COUNT) {
    showFrame();
    bytesReceived = 0;
    lastFrameMs = millis();
    signalActive = true;
  }
}

void readSerial() {
  if (Serial.available() > 0) {
    while (Serial.available() > 0) {
      handleByte(Serial.read());
    }
    lastByteUs = micros();
  } else if (micros() - lastByteUs >= FRAME_GAP_US) {
    bytesReceived = 0;
    discarding = false;
  }
}

void setup() {
  for (uint8_t i = 0; i < FINGER_COUNT; i++) {
    pinMode(LED_PINS[i], OUTPUT);
  }
  Serial.begin(BAUD_RATE);
}

void loop() {
  readSerial();

  if (signalActive && millis() - lastFrameMs >= SIGNAL_TIMEOUT_MS) {
    turnOffLeds();
    signalActive = false;
  }
}
