import cv2
import mediapipe as mp
import threading
import time

# Initialization
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

hand_model = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    model_complexity=0,  
    min_detection_confidence=0.5, 
    min_tracking_confidence=0.5
)

# Using DSHOW backend for Windows stability
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

cap.set(cv2.CAP_PROP_FPS, 30)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

if not cap.isOpened():
    print("Error: Could not open webcam.")
    exit()

# Run a single frame pre-check test to see if frames are actually arriving
success_test, frame_test = cap.read()
if not success_test:
    print("WARNING: LED is on, but OpenCV received an empty frame! Try changing the camera index to 1 or 2.")
else:
    print(f"Hardware Check Passed! Initial frame resolution received: {frame_test.shape[1]}x{frame_test.shape[0]}")

# Global Variables
height, width = 0, 0
_running = True

# Helper to generate the default dictionary structure for a single hand
def _create_hand_dict():
    return {
        "fingers_position": {
            "Palm": (0, 0),
            "Thumb": (0, 0),
            "Index": (0, 0),
            "Middle": (0, 0),
            "Ring": (0, 0),
            "Pinky": (0, 0)
        },
        "fingers": {
            "Thumb": "DOWN",
            "Index": "DOWN",
            "Middle": "DOWN",
            "Ring": "DOWN",
            "Pinky": "DOWN"
        }
    }

# Global 'hands' structure requested
hands = {
    "Right": _create_hand_dict(),
    "Left": _create_hand_dict()
}

# Helpers
def _vision_thread():
    global height, width, hands, _running
    
    consecutive_failures = 0
    
    while _running:
        start_time = time.time()
        
        success, image = cap.read()
        if not success:
            consecutive_failures += 1
            if consecutive_failures % 30 == 0:
                print("[Debug Warning]: Dropping camera frames continuously...")
            time.sleep(0.03)  # Prevent CPU spinning at 100% when frames are dropping
            continue
        
        consecutive_failures = 0

        # Update global width/height from the actual incoming camera frame
        if width == 0 or height == 0:
            height, width, _ = image.shape

        # Process image
        image = cv2.flip(image, 1)
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        image_rgb.flags.writeable = False
        
        try:
            results_hands = hand_model.process(image_rgb)
        except Exception as e:
            print(f"[MediaPipe Error]: Model processing failed: {e}")
            time.sleep(1)
            continue

        # Update coordinates and finger states
        if results_hands.multi_hand_landmarks:
            # zip pairs each detected hand with its Left/Right classification
            for hand_landmarks, handedness in zip(results_hands.multi_hand_landmarks, results_hands.multi_handedness):
                hand_label = handedness.classification[0].label # Will be "Left" or "Right"
                
                # 1. Update X and Y for Palm Center
                palm = hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_MCP]
                hands[hand_label]["fingers_position"]["Palm"] = (int(palm.x * width), int((1 - palm.y) * height))

                # 2. Update X and Y for all Fingertips
                tip_landmarks = {
                    "Thumb": mp_hands.HandLandmark.THUMB_TIP,         # 4
                    "Index": mp_hands.HandLandmark.INDEX_FINGER_TIP,  # 8
                    "Middle": mp_hands.HandLandmark.MIDDLE_FINGER_TIP,# 12
                    "Ring": mp_hands.HandLandmark.RING_FINGER_TIP,    # 16
                    "Pinky": mp_hands.HandLandmark.PINKY_TIP          # 20
                }
                
                for finger_name, lm_idx in tip_landmarks.items():
                    lm = hand_landmarks.landmark[lm_idx]
                    hands[hand_label]["fingers_position"][finger_name] = (int(lm.x * width), int((1 - lm.y) * height))

                # 3. Update the UP/DOWN states for the 4 Main Fingers
                hands[hand_label]["fingers"]["Index"] = "UP" if hand_landmarks.landmark[8].y < hand_landmarks.landmark[6].y else "DOWN"
                hands[hand_label]["fingers"]["Middle"] = "UP" if hand_landmarks.landmark[12].y < hand_landmarks.landmark[10].y else "DOWN"
                hands[hand_label]["fingers"]["Ring"] = "UP" if hand_landmarks.landmark[16].y < hand_landmarks.landmark[14].y else "DOWN"
                hands[hand_label]["fingers"]["Pinky"] = "UP" if hand_landmarks.landmark[20].y < hand_landmarks.landmark[18].y else "DOWN"

                # 4. Update the UP/DOWN state for the Thumb
                if hand_label == "Left":
                    hands[hand_label]["fingers"]["Thumb"] = "UP" if hand_landmarks.landmark[4].x < hand_landmarks.landmark[3].x else "DOWN"
                else:
                    hands[hand_label]["fingers"]["Thumb"] = "UP" if hand_landmarks.landmark[4].x > hand_landmarks.landmark[3].x else "DOWN"

        # Thread throttle: Enforce a ~30Hz processing target to avoid CPU starvation
        elapsed = time.time() - start_time
        sleep_needed = (1.0 / 30.0) - elapsed
        if sleep_needed > 0:
            time.sleep(sleep_needed)

thread = threading.Thread(target=_vision_thread, daemon=True)
thread.start()

def CleanGesture():
    global _running
    _running = False
    thread.join()
    cap.release()