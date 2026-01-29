import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import cv2

class Gesture:
    def __init__(self):
        self.model_path = 'gesture_recognizer.task'
        self.base_options = python.BaseOptions(model_asset_path=self.model_path)
        self.options = vision.GestureRecognizerOptions(base_options=self.base_options, num_hands=2)
        self.recognizer = vision.GestureRecognizer.create_from_options(self.options)

    def recognition(self, frame):
        self.rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        self.mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=self.rgb_frame)

        self.recognition_result = self.recognizer.recognize(self.mp_image)

        gesture_hand = {}
        if self.recognition_result.gestures and self.recognition_result.handedness:
        # วนลูปตามจำนวนมือที่ตรวจพบ
            for i in range(len(self.recognition_result.gestures)):
                hand_side = self.recognition_result.handedness[i][0].category_name
            # ดูว่าทำท่าอะไร
                gesture_name = self.recognition_result.gestures[i][0].category_name

                # --- แยกการทำงานตามข้างของมือ ---

                hand_side = "Left" if hand_side == "Right" else "Right"

                if hand_side == "Left":
                    gesture_hand["Left"] = gesture_name
                    
                elif hand_side == "Right":
                    gesture_hand["Right"] = gesture_name

        return gesture_hand

if __name__ == "__main__":
    gesture = Gesture()


    cap = cv2.VideoCapture(0)

    # Request a smaller camera frame size (may depend on camera/driver support)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        # Ensure exact size for downstream processing/display
        frame = cv2.resize(frame, (320, 240), interpolation=cv2.INTER_AREA)
        gest = gesture.recognition(frame)

        if "Left" in gest:
            print(f'Left: {gest["Left"]}')
        elif "Right" in gest:
            print(f'Right: {gest["Right"]}')


        cv2.imshow('MediaPipe Gesture Recognition', frame)

        if cv2.waitKey(1) == 27:
            break

    cap.release()
    cv2.destroyAllWindows()