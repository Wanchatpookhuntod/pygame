import math
import cv2
import numpy as np
import mediapipe as mp


class Calculate:

    thumb = [4, 0, 1, 2, 3]
    index = [8, 0, 5, 6, 7]
    middle = [12, 0, 9, 10, 11]
    ring = [16 ,0,  13, 14, 15]
    pinky = [20, 0, 17, 18, 19]

    def angle_2D(self, a, b, c):
        # Calculate lengths of sides using Euclidean distance formula
        AB = math.sqrt((b[0] - a[0]) ** 2 + (b[2] - a[2]) ** 2)
        BC = math.sqrt((c[0] - b[0]) ** 2 + (c[2] - b[2]) ** 2)
        CA = math.sqrt((a[0] - c[0]) ** 2 + (a[2] - c[2]) ** 2)

        # Apply cosine rule to find angle B
        cos_B = (AB ** 2 + BC ** 2 - CA ** 2) / (2 * AB * BC)
        angle_B_degrees = math.degrees(math.acos(cos_B))
        return angle_B_degrees

    def angle_3D(self, a, b, c):
        # Calculate vectors AB and BC
        AB = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        BC = (c[0] - b[0], c[1] - b[1], c[2] - b[2])

        # Calculate the dot product of vectors AB and BC
        dot_product = AB[0] * BC[0] + AB[1] * BC[1] + AB[2] * BC[2]

        # Calculate the magnitudes of vectors AB and BC
        magnitude_AB = math.sqrt(AB[0] ** 2 + AB[1] ** 2 + AB[2] ** 2)
        magnitude_BC = math.sqrt(BC[0] ** 2 + BC[1] ** 2 + BC[2] ** 2)

        # Apply the cosine rule to find angle B
        cos_B = dot_product / (magnitude_AB * magnitude_BC)
        angle_B_degrees = math.degrees(math.acos(cos_B))
        return angle_B_degrees


    def angle(self, a, b, c): # calculat angle finger
        # Calculate vectors AB and BC
        AB = (b.x - a.x, b.y - a.y, b.z - a.z)
        BC = (c.x - b.x, c.y - b.y, c.z - b.z)

        # Calculate the dot product of vectors AB and BC
        dot_product = AB[0] * BC[0] + AB[1] * BC[1] + AB[2] * BC[2]

        # Calculate the magnitudes of vectors AB and BC
        magnitude_AB = math.sqrt(AB[0] ** 2 + AB[1] ** 2 + AB[2] ** 2)
        magnitude_BC = math.sqrt(BC[0] ** 2 + BC[1] ** 2 + BC[2] ** 2)

        # Apply the cosine rule to find angle B
        cos_B = dot_product / (magnitude_AB * magnitude_BC)
        angle_B_degrees = math.degrees(math.acos(cos_B))
        return angle_B_degrees

    def angle_vector(self, coord, idx): # return angle finge, input vector, list idx finger
        angle = []
        for i in range(len(idx)): # 5
            id_0 = idx[i - len(idx)] # 5 - 5 = 0
            id_1 = idx[(i + 1) - len(idx)] # 6 - 5 = 1
            id_2 = idx[(i + 2) - len(idx)] # 7 - 5 = 2
            angle.append(self.angle(coord[id_0], coord[id_1], coord[id_2])) #
        return angle

    def angle_finger(self, coord, idx, vector="2d"): # return angle finge, input vector, list idx finger
        if vector == "2d":
            angle = []
            for i in range(len(idx)):
                id_0 = idx[i - len(idx)]
                id_1 = idx[(i + 1) - len(idx)]
                id_2 = idx[(i + 2) - len(idx)]
                angle.append(angle_2D(coord[id_0], coord[id_1], coord[id_2]))
            return angle

        elif vector == "3d":
            angle = []
            for i in range(len(idx)):
                id_0 = idx[i - len(idx)]
                id_1 = idx[(i + 1) - len(idx)]
                id_2 = idx[(i + 2) - len(idx)]
                angle.append(angle_3D(coord[id_0], coord[id_1], coord[id_2]))
            return angle

    def figers_different(self, angle_figer): # return ค่ามุมแตกต่างทุกข้อต่อของนิ้วผ่านค่า มุมของนิ้ว
        diff = [angle - np.mean(angle_figer) for angle in angle_figer]
        return diff

    def idx_different(self, angle_figer, idx): # return ค่ามุมแตกต่างของข้อต่อที่กำหนด ผ่านค่าของนิ้ว
        dif_angle = []
        diff = angle_figer[idx] - np.mean(angle_figer)
        return diff

    def diff_angle(self, coord, idx=4): # return ค่ามุมแตกต่างของข้อต่อที่กำหนด ผ่านค่า vector
        dif_angle = []
        for id_f in [self.thumb, self.index, self.middle, self.ring, self.pinky]:
            angle = self.angle_vector(coord, id_f)
            diff = self.idx_different(angle, idx)
            dif_angle.append(diff)
        return dif_angle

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



    

    def calculate_all_finger_joints(self, coord):
        """
        คำนวณมุมข้อต่อทั้งหมดของทุกนิ้ว (3 มุมต่อหนึ่งนิ้ว) 
        และส่งคืนเป็น dictionary ที่ระบุชื่อนิ้วและลิสต์ของมุม
        """
        finger_map = {
            "thumb": [0, 1, 2, 3, 4],
            "index": [0, 5, 6, 7, 8],
            "middle": [0, 9, 10, 11, 12],
            "ring": [0, 13, 14, 15, 16],
            "pinky": [0, 17, 18, 19, 20]
        }
        
        all_angles = {}
        for finger_name, indices in finger_map.items():
            angles = []
            for i in range(len(indices) - 2):
                p1 = coord[indices[i]]
                p2 = coord[indices[i+1]]
                p3 = coord[indices[i+2]]
                angles.append(self.angle(p1, p2, p3))
            all_angles[finger_name] = angles
        return all_angles

    def calculate_all_combinations_angles(self, coord):
        """
        คำนวณ "ทุกมุมที่เป็นไปได้" จากจุด 5 จุดของแต่ละนิ้ว
        โดยไม่สนลำดับของข้อต่อ (ใช้การจัดหมู่ Combination)
        ใน 1 นิ้วที่มี 5 จุด จะมีมุมที่เกิดขึ้นได้ทั้งหมด 30 มุม
        """
        finger_map = {
            "thumb": [0, 1, 2, 3, 4],
            "index": [0, 5, 6, 7, 8],
            "middle": [0, 9, 10, 11, 12],
            "ring": [0, 13, 14, 15, 16],
            "pinky": [0, 17, 18, 19, 20]
        }
        
        all_combinations = {}
        for finger_name, indices in finger_map.items():
            angles = []
            for i in range(len(indices)):
                for j in range(len(indices)):
                    for k in range(j + 1, len(indices)):
                        if i == j or i == k:
                            continue
                        p_vertex = coord[indices[i]]
                        p1 = coord[indices[j]]
                        p2 = coord[indices[k]]
                        angle_val = self.angle(p1, p_vertex, p2)
                        angles.append({
                            "vertex": indices[i],
                            "points": (indices[j], indices[k]),
                            "angle": angle_val
                        })
            all_combinations[finger_name] = angles
        return all_combinations

    def generate_test_landmarks(self):
        """สร้างข้อมูล Landmark จำลอง 21 จุด"""
        class Landmark:
            def __init__(self, x, y, z):
                self.x = x; self.y = y; self.z = z
        landmarks = []
        for i in range(21):
            landmarks.append(Landmark(0.5 + (i%5)*0.1, 0.5 + (i//5)*0.1, (i%3)*0.05))
        return landmarks

    def run_test_suite(self):
        """ฟังก์ชันรันการทดสอบระบบคำนวณมุมทั้งหมด"""
        print("--- เริ่มต้นการทดสอบระบบคำนวณมุม ---")
        test_data = self.generate_test_landmarks()
        joints = self.calculate_all_finger_joints(test_data)
        for finger, angles in joints.items():
            print(f"   - {finger:7}: {[f'{a:.2f}' for a in angles]}")
        combos = self.calculate_all_combinations_angles(test_data)
        for finger, angles_list in combos.items():
            print(f"   - {finger:7}: พบทั้งหมด {len(angles_list)} มุม")
        print("--- สิ้นสุดการทดสอบ ---")

def angle_2D(a, b, c):
    # Calculate lengths of sides using Euclidean distance formula
    AB = math.sqrt((b[0] - a[0])**2 + (b[2] - a[2])**2)
    BC = math.sqrt((c[0] - b[0])**2 + (c[2] - b[2])**2)
    CA = math.sqrt((a[0] - c[0])**2 + (a[2] - c[2])**2)

    # Apply cosine rule to find angle B
    cos_B = (AB**2 + BC**2 - CA**2) / (2 * AB * BC)
    angle_B_degrees = math.degrees(math.acos(cos_B))
    return angle_B_degrees

def angle_3D(a, b, c):
    # Calculate vectors AB and BC
    AB = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    BC = (c[0] - b[0], c[1] - b[1], c[2] - b[2])

    # Calculate the dot product of vectors AB and BC
    dot_product = AB[0] * BC[0] + AB[1] * BC[1] + AB[2] * BC[2]

    # Calculate the magnitudes of vectors AB and BC
    magnitude_AB = math.sqrt(AB[0] ** 2 + AB[1] ** 2 + AB[2] ** 2)
    magnitude_BC = math.sqrt(BC[0] ** 2 + BC[1] ** 2 + BC[2] ** 2)

    # Apply the cosine rule to find angle B
    cos_B = dot_product / (magnitude_AB * magnitude_BC)
    angle_B_degrees = math.degrees(math.acos(cos_B))
    return angle_B_degrees


def cale_angle(coord, idx, vector="2d"):
    id0, id1, id2, id3, id4 = idx

    if vector == "2d":
        angle_0 = angle_2D(coord[id0], coord[id1], coord[id2])
        angle_1 = angle_2D(coord[id1], coord[id2], coord[id3])
        angle_2 = angle_2D(coord[id2], coord[id3], coord[id4])
        angle_3 = angle_2D(coord[id3], coord[id4], coord[id0])
        angle_4 = angle_2D(coord[id4], coord[id0], coord[id1])
        return  angle_0, angle_1, angle_2, angle_3, angle_4

    elif vector == "3d":
        angle_0 = angle_3D(coord[id0], coord[id1], coord[id2])
        angle_1 = angle_3D(coord[id1], coord[id2], coord[id3])
        angle_2 = angle_3D(coord[id2], coord[id3], coord[id4])
        angle_3 = angle_3D(coord[id3], coord[id4], coord[id0])
        angle_4 = angle_3D(coord[id4], coord[id0], coord[id1])
        return angle_0, angle_1, angle_2, angle_3, angle_4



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


def test_live_angles():
    """ฟังก์ชันทดสอบมุมแบบ Real-time จากกล้อง"""
    import cv2
    cap = cv2.VideoCapture(0)
    if not cap.isOpened(): return
    detector = DetectHands()
    calc = Calculate()


    while cap.isOpened():
        ret, frame = cap.read()
        if not ret: break
        frame = cv2.flip(frame, 1)
        results = detector.detect_hands(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

        if results.multi_hand_landmarks:
            for lms in results.multi_hand_landmarks:
                calc.drawing(frame, lms.landmark, (0,255,0), (255,0,0))
                combos = calc.calculate_all_combinations_angles(lms.landmark)
                details = [f"V{idx+1}({c['vertex']}):{int(c['angle'])}" for idx, c in enumerate(combos["index"])]
                print(f"\rIndex (30 Angles): {' | '.join(details)}", end="")

        cv2.imshow("Live Test", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'): break
    cap.release(); cv2.destroyAllWindows()

def handlandmark():
    """รันการทดสอบด้วย Mock Data"""
    Calculate().run_test_suite()


if __name__ == '__main__':
    test_live_angles()
