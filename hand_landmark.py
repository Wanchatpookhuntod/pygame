import mediapipe as mp
import cv2

class Vertor:  # ใช้เก็บค่าของ class DetectHand เพื่อความสะดวก
    right = None
    left = None

class DetectHands:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        # Add specific parameters to avoid initialization issues
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )

    def detect_hands(self, img_rgb):  # detect handlandmark
        hand_results = self.hands.process(img_rgb)
        return hand_results

    def split_hands_world(self, hand_results):  # << world landmark แยก vector ออกเป็นมือซ้ายขวา
        vertor = Vertor()  # ใช้ตัวแปรใน class Vector คือ left, right
        vertor.right = None  # ใช้ตัวแปรใน class Vector
        vertor.left = None  # ใช้ตัวแปรใน class Vector

        if hand_results.multi_hand_world_landmarks:
            handedness = hand_results.multi_handedness  # handedness (ุมือซ้าย-ขวา)
            lms = hand_results.multi_hand_world_landmarks  # hand landmark (ตำแหน่ง vector landkmark)

            for handed, lm in zip(handedness, lms):  # แยก vector ของมือซ้าย (left) ขวา (right)
                lbs = handed.classification[0]  # ใช้ label ใช้ handedness  ที่ได้ช่วยแยก

                if lbs.label == "Right":  # ถ้า vertor ที่เข้ามาพร้อมกับ label Right
                    vertor.right = lm.landmark  # เก็บไว้ที่ Vector.right

                if lbs.label == "Left":  # ถ้า vertor ที่เข้ามาพร้อมกับ label Left
                    vertor.left = lm.landmark

            return vertor

    def split_hands_normal(self, hand_results):  # << landmark normal แยก vector ออกเป็นมือซ้ายขวา
        vertor = Vertor()  # ใช้ตัวแปรใน class Vector คือ left, right
        vertor.right = None  # ใช้ตัวแปรใน class Vector
        vertor.left = None  # ใช้ตัวแปรใน class Vector

        if hand_results.multi_handedness:
            handedness = hand_results.multi_handedness  # handedness (ุมือซ้าย-ขวา)
            lms = hand_results.multi_hand_landmarks  # hand landmark (ตำแหน่ง vector landkmark)

            for handed, lm in zip(handedness, lms):  # แยก vector ของมือซ้าย (left) ขวา (right)
                lbs = handed.classification[0]  # ใช้ label ใช้ handedness  ที่ได้ช่วยแยก

                if lbs.label == "Right":  # ถ้า vertor ที่เข้ามาพร้อมกับ label Right
                    vertor.right = lm.landmark  # เก็บไว้ที่ Vector.right

                if lbs.label == "Left":  # ถ้า vertor ที่เข้ามาพร้อมกับ label Left
                    vertor.left = lm.landmark

            return vertor
        
    
    def drawing(self, img, coords, COLORPOINT, COLORLINE): # drawing hand landmark
        h, w = img.shape[:2]
        center = lambda vec: (int(vec.x * w), int(vec.y * h))
        vers = [center(coord) for coord in coords]

        LINE_WIDTH = 2

        for ver in zip([0,1,2,3], [1,2,3,4]):
            cv2.line(img, vers[ver[0]], vers[ver[1]],COLORLINE, LINE_WIDTH)

        for ver in zip([0,5,6,7], [5,6,7,8]):
            cv2.line(img, vers[ver[0]], vers[ver[1]],COLORLINE, LINE_WIDTH)

        for ver in zip([0,9,10,11], [9,10,11,12]):
            cv2.line(img, vers[ver[0]], vers[ver[1]],COLORLINE, LINE_WIDTH)

        for ver in zip([0,13,14,15], [13,14,15,16]):
            cv2.line(img, vers[ver[0]], vers[ver[1]],COLORLINE, LINE_WIDTH)

        for ver in zip([0,17,18,19], [17,18,19,20]):
            cv2.line(img, vers[ver[0]], vers[ver[1]],COLORLINE, LINE_WIDTH)
            
        for ver in zip([5,9,13], [9,13,17]):
            cv2.line(img, vers[ver[0]], vers[ver[1]],COLORLINE, LINE_WIDTH)

        for num, ver in enumerate(vers):
            cv2.circle(img, (ver[0], ver[1]), 4, COLORLINE, 2)
            cv2.circle(img, (ver[0], ver[1]), 4, COLORPOINT, -1)
            cv2.putText(img, f"{num}", (ver[0]+2, ver[1]+2), cv2.QT_FONT_NORMAL, .6, (255,255,255), 6)
            cv2.putText(img, f"{num}", (ver[0]+2, ver[1]+2), cv2.QT_FONT_NORMAL, .6, (0,0,0), 2)



if __name__ == "__main__":

    cap = cv2.VideoCapture(0)
    detector = DetectHands()

    # Request a smaller camera frame size (may depend on camera/driver support)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        # Ensure exact size for downstream processing/display
        frame = cv2.resize(frame, (320, 240), interpolation=cv2.INTER_AREA)
        results = detector.detect_hands(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

        if results.multi_hand_landmarks:
            for lms in results.multi_hand_landmarks:
                detector.drawing(frame, lms.landmark, (0,255,0), (255,0,0))


        cv2.imshow('MediaPipe Gesture Recognition', frame)

        if cv2.waitKey(1) == 27:
            break

    cap.release()
    cv2.destroyAllWindows()