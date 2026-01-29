import cv2
import mediapipe as mpi
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# 1. ตั้งค่าพื้นฐาน
model_path = 'gesture_recognizer.task' # ชื่อไฟล์โมเดลที่ดาวน์โหลดมา

base_options = python.BaseOptions(model_asset_path=model_path)
options = vision.GestureRecognizerOptions(base_options=base_options, num_hands=2)
recognizer = vision.GestureRecognizer.create_from_options(options)

cap = cv2.VideoCapture(0)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    # MediaPipe ใช้สี RGB แต่ OpenCV ใช้ BGR ต้องแปลงก่อน
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mpi.Image(image_format=mpi.ImageFormat.SRGB, data=rgb_frame)

    # 2. ประมวลผลท่าทาง
    recognition_result = recognizer.recognize(mp_image)

    # 3. แสดงผลลัพธ์บนหน้าจอ
    if recognition_result.gestures:
        # ดึงชื่อท่าทางที่มีความมั่นใจสูงสุด
        top_gesture = recognition_result.gestures[0][0].category_name
        confidence = recognition_result.gestures[0][0].score
        id = recognition_result.gestures[0][0]
        print(id)
        
        # text = f"{top_gesture} ({confidence:.2f})"
        # cv2.putText(frame, text, (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 
        #             1, (0, 255, 0), 2, cv2.LINE_AA)
        
    

    if recognition_result.gestures and recognition_result.handedness:
        # วนลูปตามจำนวนมือที่ตรวจพบ
        for i in range(len(recognition_result.gestures)):
            hand_side = recognition_result.handedness[i][0].category_name
        # ดูว่าทำท่าอะไร
            gesture_name = recognition_result.gestures[i][0].category_name

            # --- แยกการทำงานตามข้างของมือ ---
            if hand_side == "Left":
                # คำสั่งสำหรับมือซ้ายเท่านั้น
                if gesture_name == "Thumb_Up":
                    print("มือซ้าย: เร่งความเร็ว")
                elif gesture_name == "Closed_Fist":
                    print("มือซ้าย: หยุด")
                
                cv2.putText(frame, hand_side + gesture_name, (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 
                    1, (0, 255, 0), 2, cv2.LINE_AA)
        
            elif hand_side == "Right":
                # คำสั่งสำหรับมือขวาเท่านั้น
                if gesture_name == "Victory":
                    print("มือขวา: ยิงเลเซอร์!")
                elif gesture_name == "Pointing_Up":
                    print("มือขวา: ปล่อยระเบิด")
                cv2.putText(frame, hand_side + gesture_name, (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 
                    1, (0, 255, 0), 2, cv2.LINE_AA)
        

    cv2.imshow('MediaPipe Gesture Recognition', frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()