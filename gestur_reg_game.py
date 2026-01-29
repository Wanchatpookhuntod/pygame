import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import cv2
import pygame
import numpy as np

class Gesture:
    def __init__(self, model_path='/Users/wanchatpookhuntod/Godot_Project/godot-basiic-000/addons/mediapipe/python/assets/gesture_recognizer.task'):
        self.model_path = model_path
        self.base_options = python.BaseOptions(model_asset_path=self.model_path)
        self.options = vision.GestureRecognizerOptions(base_options=self.base_options, num_hands=2)
        self.recognizer = vision.GestureRecognizer.create_from_options(self.options)
        self.ept = 0
        self.gesture_class = ["Unknown",
                              "Closed_Fist",
                              "Open_Palm",
                              "Pointing_Up",
                              "Thumb_Down",
                              "Thumb_Up",
                              "Victory",
                              "ILoveYou"]

    def recognite(self, frame):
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
                    
                if hand_side == "Right":
                    gesture_hand["Right"] = gesture_name

        return gesture_hand
    
    def fix_gesture(self, gesture, dt, time_detect = 0.3):
        # ตรวจสอบว่า gesture ที่ได้อยู่ใน class ที่รู้จักหรือไม่
        if gesture in self.gesture_class:
            self.ept += dt
        else:
            self.ept = 0
        if self.ept > time_detect:
            return gesture
        return None

    
    def gesture_to_pred(self,gesture_value):
        if gesture_value is None:
            return False

        if isinstance(gesture_value, str):
            name = gesture_value.strip()
            if name == self.gesture_class[5]:
                return True
            if name ==  self.gesture_class[4]:
                return False
            return False

class video_capture:
    def __init__(self):
        self.cap = cv2.VideoCapture(0)
        self.width = 320
        self.height = 240
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)

    def read(self):
        ret, frame = self.cap.read()
        if not ret:
            return None
        frame = cv2.resize(frame, (self.width, self.height), interpolation=cv2.INTER_AREA)
        return frame

    def release(self):
        self.cap.release()

    def frame_to_pygame_surface(self, frame_bgr):
        # แปลงภาพจาก OpenCV (BGR) -> pygame Surface
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        rgb = np.rot90(rgb)  # ให้แกนตรงกับ pygame.surfarray
        return pygame.surfarray.make_surface(rgb)
        # แสดงภาพกล้องมุมซ้ายบน
        # cam_surface = frame_to_pygame_surface(frame)
        # screen.blit(cam_surface, (20, 20))

    




if __name__ == "__main__":
    gesture = Gesture()
    video = video_capture()


    pygame.init()
    screen = pygame.display.set_mode((320, 240))
    pygame.display.set_caption('MediaPipe Gesture Recognition')
    clock = pygame.time.Clock()

    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        frame = video.read()
        if frame is None:
            break
      
        # Ensure exact size for downstream processing/display
        gest = gesture.recognite(frame)

        if "Left" in gest:
            print(f'Left: {gest["Left"]}')
        elif "Right" in gest:
            print(f'Right: {gest["Right"]}')

        # BGR -> RGB, then make a pygame Surface
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame_rgb = np.rot90(frame_rgb)  # (H,W,C) -> rotate for pygame's (W,H)
        surface = pygame.surfarray.make_surface(frame_rgb)
        screen.blit(surface, (0, 0))
        pygame.display.flip()
        clock.tick(30)

    video.release()
    pygame.quit()