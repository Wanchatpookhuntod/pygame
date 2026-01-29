import cv2
import pygame
import pygame.gfxdraw  # เพิ่มสำหรับการวาดวงกลมแบบ anti-aliased
import sys
import numpy as np
from calculate import Calculate
import mediapipe as mp
import random
import pymunk  # เพิ่มการนำเข้า PyMunk สำหรับฟิสิกส์
import math  # เพิ่มเพื่อใช้ฟังก์ชัน sin สำหรับการเคลื่อนไหวแบบคลื่น
import json  # เพิ่มเพื่อจัดการการเก็บคะแนนในรูปแบบ JSON
import os  # เพิ่มเพื่อตรวจสอบการมีอยู่ของไฟล์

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

class Circle:
    def __init__(self, x, y, radius=20, space=None):
        self.radius = radius
        self.color = (255, 100, 100)
        self.flap_count = 0
        self.flap_force = 18000  # เพิ่มแรงกระพือให้เหมาะกับความสูงหน้าจอ HD
        self.last_update_time = pygame.time.get_ticks() / 1000.0  # เวลาล่าสุดที่อัปเดต (วินาที)
        self.prev_velocity = 0  # เก็บความเร็วก่อนหน้าเพื่อใช้ตรวจสอบการเปลี่ยนทิศทาง
        self.hit_boundary = False  # เพิ่มตัวแปรใหม่สำหรับการตรวจสอบการชนขอบ
        
        # สร้าง PyMunk body และ shape
        mass = 30
        moment = pymunk.moment_for_circle(mass, 0, radius)
        self.body = pymunk.Body(mass, moment)
        self.body.position = (x, y)
        
        # ปรับความหน่วงอากาศเพื่อให้การเคลื่อนไหวลื่นไหลมากขึ้น
        self.body.velocity_func = self.velocity_func
        
        self.shape = pymunk.Circle(self.body, radius)
        self.shape.friction = 0.7
        self.shape.elasticity = 0.2  # การเด้งกลับเมื่อชน
        
        # เพิ่ม body และ shape เข้า space
        if space:
            space.add(self.body, self.shape)

    @property
    def x(self):
        return self.body.position.x
        
    @property
    def y(self):
        return self.body.position.y
            
    def flap(self):
        """ ทำให้วงกลมกระโดดขึ้นโดยการเพิ่มแรงทางด้านบน """
        # ยกเลิกความเร็วในแนวตั้งก่อน (เพื่อให้เหมือน Flappy Bird)
        self.body.velocity = (self.body.velocity.x, 0)
        
        # ส่งแรงในทิศทางขึ้นด้านบน (แกน y เป็นลบ)
        self.body.apply_impulse_at_local_point((0, -self.flap_force), (0, 0))
        self.flap_count += 1
    
    def apply_force(self, force):
        """ ใช้แรงกับวงกลมโดยตรง (สำหรับการผลัก) """
        self.body.apply_impulse_at_local_point((0, -force * 500), (0, 0))
    
    def velocity_func(self, body, gravity, damping, dt):
        """ ฟังก์ชันที่ควบคุมพฤติกรรมความเร็วของวัตถุ (ทำให้การเคลื่อนไหวลื่นไหลขึ้น) """
        # เก็บความเร็วเดิมไว้เพื่อตรวจสอบการเปลี่ยนทิศทาง
        old_velocity_y = body.velocity.y
        
        # ปรับแรงโน้มถ่วงเพิ่มเติมถ้าความเร็วเป็นลบ (กำลังขึ้น) และใกล้จุดสูงสุด
        gravity_multiplier = 1.0
        if old_velocity_y < 0 and old_velocity_y > -200:
            # ใกล้จุดสูงสุดแล้ว (ความเร็วขึ้นน้อยลง) เพิ่มแรงโน้มถ่วง
            gravity_multiplier = 1.2
        elif old_velocity_y > 0:
            # กำลังตกลงมา เพิ่มแรงโน้มถ่วงให้ตกเร็วขึ้น
            gravity_multiplier = 1.4
            
        # คำนวณความเร็วใหม่ตามปกติด้วยแรงโน้มถ่วงที่ปรับแล้ว
        adjusted_gravity = (gravity[0], gravity[1] * gravity_multiplier)
        pymunk.Body.update_velocity(body, adjusted_gravity, damping * 0.98, dt)
        
        # เพิ่มการปรับความเร็วด้วย interpolation เพื่อความลื่นไหล
        return body.velocity
    
    def update(self, screen_height=768):
        """ อัปเดตตำแหน่ง และตรวจสอบการเปลี่ยนทิศทาง """
        # เก็บความเร็วปัจจุบันไว้
        current_velocity = self.body.velocity.y
        current_time = pygame.time.get_ticks() / 1000.0
        
        # ตรวจสอบการเปลี่ยนทิศทางจากขึ้นเป็นตก (จุดสูงสุด)
        if hasattr(self, 'prev_velocity') and self.prev_velocity < 0 and current_velocity >= 0:
            # เพิ่งเปลี่ยนทิศทางจากขึ้นเป็นตก (ถึงจุดสูงสุดแล้ว)
            # เพิ่มแรงกระตุ้นเล็กน้อยเพื่อให้ตกเร็วขึ้น
            extra_impulse = 50.0  # แรงกระตุ้นเพิ่มเติมเมื่อเปลี่ยนทิศทาง
            self.body.apply_impulse_at_local_point((0, extra_impulse), (0, 0))
        
        # บันทึกความเร็วปัจจุบันเพื่อใช้ในการเปรียบเทียบรอบถัดไป
        self.prev_velocity = current_velocity
        
        # ตรวจสอบขอบเขตหน้าจอ
        if self.y > screen_height - self.radius or self.y < self.radius:
            # ถ้าชนขอบบนหรือล่าง ให้รีเซ็ตตำแหน่งเหมือนเมื่อชนกับ enemy
            # ตั้งค่าตัวแปร hit_boundary เพื่อให้ CameraGame จัดการต่อ
            self.hit_boundary = True
            # ไม่ต้องกำหนดตำแหน่งที่นี่ เพราะจะให้โค้ดหลักจัดการ
            
        self.last_update_time = current_time
            
    def draw(self, frame):
        # วาดวงกลมด้วย anti-aliasing สำหรับความลื่นไหล
        cv2.circle(frame, (int(self.x), int(self.y)), self.radius, self.color, -1, cv2.LINE_AA)


class Spam:
    def __init__(self, y, width=40, height=40, speed=5, screen_width=1024):
        # เริ่มต้นที่ด้านขวาของหน้าจอ (จะถูกกำหนดค่าใหม่โดย create_spams)
        # บันทึกความกว้างของหน้าจอเพื่อใช้ในการคำนวณตำแหน่งต่างๆ
        self.screen_width = screen_width
        # ตั้งค่าตำแหน่งเริ่มต้นให้อยู่พอดีที่ขอบขวาของหน้าจอ
        self.x = screen_width  # เริ่มที่ขอบขวาพอดี
        self.y = y
        self.width = width
        self.height = height
        self.speed = speed  # ความเร็วในการเคลื่อนที่
        # เพิ่ม float_x เพื่อเก็บตำแหน่งแบบทศนิยม (ทำให้เคลื่อนที่ลื่นไหล)
        self.float_x = float(self.x)
        self.float_y = float(self.y)
        # อัตราการเคลื่อนที่ในแนวตั้งเล็กน้อย (เพื่อเพิ่มความน่าสนใจ)
        self.y_velocity = random.uniform(-0.5, 0.5)
        # สร้างสีแบบสุ่มสำหรับ spam
        self.color = (random.randint(100, 255), random.randint(100, 255), random.randint(100, 255))
        # เก็บเวลาเริ่มต้นเพื่อใช้ในการคำนวณการเคลื่อนไหวแบบ sine wave
        self.start_time = pygame.time.get_ticks() / 1000.0
    
    def update(self, dt=1/60, screen_height=768):
        # เคลื่อนที่จากขวาไปซ้ายโดยใช้ dt เพื่อให้การเคลื่อนที่สม่ำเสมอ
        self.float_x -= self.speed * (dt * 30)  # ปรับความเร็วตาม delta time
        
        # คำนวณการเคลื่อนไหวในแนวตั้งเล็กน้อย (sine wave + y_velocity)
        current_time = pygame.time.get_ticks() / 1000.0
        elapsed_time = current_time - self.start_time
        wave = math.sin(elapsed_time * 2.0) * 0.5  # sine wave ความถี่ 2.0, amplitude 0.5
        
        # อัปเดตตำแหน่ง y ด้วยรูปแบบการเคลื่อนที่แบบคลื่น + ความเร็วคงที่
        self.float_y += (self.y_velocity + wave) * (dt * 30)
        
        # กำหนดขอบเขตของ y ให้อยู่ในหน้าจอ (ปรับตามขนาดจอ)
        top_margin = screen_height * 0.04  # ประมาณ 4% ของความสูงจอ
        bottom_margin = screen_height * 0.04  # ประมาณ 4% ของความสูงจอ
        
        if self.float_y < top_margin:
            self.float_y = top_margin
            self.y_velocity = -self.y_velocity  # สะท้อนกลับ
        elif self.float_y > screen_height - bottom_margin - self.height:
            self.float_y = screen_height - bottom_margin - self.height
            self.y_velocity = -self.y_velocity  # สะท้อนกลับ
        
        # อัปเดตตำแหน่งจริง
        self.x = self.float_x
        self.y = self.float_y
        
        # ถ้าออกนอกจอด้านซ้าย ให้ส่งสัญญาณว่าควรลบออก
        # ให้ค่า x น้อยกว่า -self.width*2 เพื่อให้แน่ใจว่าหลุดออกไปจากหน้าจอจริงๆ
        if self.x < -self.width*2:
            return True
            
        # ส่งค่า False หมายถึงยังไม่ต้องลบสี่เหลี่ยมนี้
        return False
    
    def draw(self, frame):
        # วาดสี่เหลี่ยมลงบนเฟรม
        # ตรวจสอบให้แน่ใจว่า x อยู่ในขอบเขตหน้าจอ (เพื่อป้องกันแถบดำ)
        if self.x < frame.shape[1]:  # อยู่ในขอบเขตความกว้างของเฟรม
            cv2.rectangle(frame, 
                        (int(self.x), int(self.y)), 
                        (int(self.x + self.width), int(self.y + self.height)), 
                        self.color, -1, cv2.LINE_AA)


class BackgroundCircle:
    """คลาสสำหรับวงกลมสีเทาขนาดเล็กที่เคลื่อนที่เป็นฉากหลัง"""
    def __init__(self, screen_width, screen_height):
        # กำหนดตำแหน่งเริ่มต้นจากด้านขวาของจอที่ตำแหน่งสุ่ม
        self.x = screen_width + random.randint(20, 100)  # เริ่มต้นนอกหน้าจอทางขวา
        self.y = random.randint(10, screen_height - 10)  # ตำแหน่งแกน Y สุ่ม
        
        # กำหนดขนาดวงกลมให้มีขนาดเล็กแตกต่างกัน
        self.radius = random.randint(3, 8)  # รัศมีระหว่าง 3-12 pixels
        
        # กำหนดความเร็วการเคลื่อนที่ไปทางซ้าย (แตกต่างกัน)
        self.speed = random.uniform(2.0, 6.0)  # ความเร็วระหว่าง 2-6 pixels ต่อเฟรม
        
        # สีเทาโดยมีความเข้มแตกต่างกัน
        gray_intensity = random.randint(50, 150)

        self.alpha = random.randint(50, 150)
        # สุ่มสี (โทนสีฟ้า)
        self.color = (100, 100, random.randint(200, 255), self.alpha)
        # self.color = (100, 100, random.randint(200, 255), self.alpha)  # สีเทาเข้มอ่อนแตกต่างกัน
        
    def update(self, dt):
        """อัปเดตตำแหน่งวงกลม"""
        # เคลื่อนที่ไปทางซ้ายด้วยความเร็วคงที่
        self.x -= self.speed * dt * 60  # ปรับความเร็วตาม delta time
        
        # ส่งคืน True ถ้าวงกลมหลุดออกนอกจอด้านซ้าย (เพื่อให้ลบออกจากรายการ)
        return self.x < -self.radius * 2
    
    def draw(self, surface):
        """วาดวงกลมลงบนพื้นผิว (pygame Surface)"""
        # วาดวงกลมด้วย anti-aliased circle สำหรับความลื่นไหล
        pygame.gfxdraw.aacircle(
            surface,
            int(self.x),
            int(self.y),
            self.radius,
            self.color
        )
        pygame.gfxdraw.filled_circle(
            surface,
            int(self.x),
            int(self.y),
            self.radius,
            self.color
        )


class ExplosionParticle:
    """คลาสสำหรับอนุภาคการระเบิด"""
    def __init__(self, x, y):
        # ตำแหน่งเริ่มต้นของอนุภาค
        self.x = x
        self.y = y
        
        # ขนาดของอนุภาคการระเบิด
        self.radius = random.randint(5, 15)
        
        # อายุของอนุภาค (จำนวนเฟรมที่จะแสดง)
        self.lifetime = random.randint(20, 40)
        self.age = 0
        
        # ความเร็วอนุภาค (กระจายออกทุกทิศทาง)
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(3.0, 10.0)
        self.velocity_x = math.cos(angle) * speed
        self.velocity_y = math.sin(angle) * speed
        
        # สีของอนุภาคการระเบิด (สีส้ม แดง เหลือง)
        colors = [(255, 165, 0), (255, 69, 0), (255, 215, 0), (255, 255, 0)]
        self.color = random.choice(colors)
        
        # ความโปร่งใสของอนุภาค (เริ่มต้นทึบ และจะค่อยๆ จางลง)
        self.alpha = 255
    
    def update(self):
        # อัพเดทตำแหน่ง
        self.x += self.velocity_x
        self.y += self.velocity_y
        
        # เพิ่มอายุ
        self.age += 1
        
        # ลดความโปร่งใสตามอายุ
        self.alpha = max(0, 255 - (255 * self.age / self.lifetime))
        
        # ลดขนาดตามอายุ
        if self.age > self.lifetime / 2:
            self.radius = max(1, self.radius - 0.2)
    
    def draw(self, surface):
        # สร้าง surface ที่มีความโปร่งใสสำหรับวาดอนุภาค
        radius_int = int(self.radius)
        surface_size = radius_int * 2 + 2
        s = pygame.Surface((surface_size, surface_size), pygame.SRCALPHA)
        
        # วาดวงกลมด้วย anti-aliased circle สำหรับความลื่นไหล
        center_pos = radius_int + 1
        pygame.gfxdraw.aacircle(
            s,
            center_pos,
            center_pos,
            radius_int,
            (*self.color, int(self.alpha))
        )
        pygame.gfxdraw.filled_circle(
            s,
            center_pos,
            center_pos,
            radius_int,
            (*self.color, int(self.alpha))
        )
        
        # วาดลงบนพื้นหลัก
        surface.blit(s, (int(self.x - self.radius), int(self.y - self.radius)))
    
    def is_dead(self):
        # อนุภาคหมดอายุหรือไม่
        return self.age >= self.lifetime


class ExhaustParticle:
    """คลาสสำหรับอนุภาคไอพ่นของยานอวกาศ"""
    def __init__(self, x, y, ship_velocity):
        # ตำแหน่งเริ่มต้นของอนุภาค
        self.x = x
        self.y = y
        
        # ขนาดของอนุภาคไอพ่น (สุ่มเล็กน้อย)
        self.radius = random.randint(2, 6)
        
        # อายุของอนุภาค (จำนวนเฟรมที่จะแสดง)
        self.lifetime = random.randint(10, 30)
        self.age = 0
        
        # ความเร็วอนุภาค (เพิ่มความเร็วในแนวนอน)
        # ไอพ่นจะพุ่งจากขวาไปซ้ายแรงขึ้น
        self.velocity_x = random.uniform(-12.0, -8.0)  # เพิ่มความเร็วพุ่งจากขวาไปซ้าย
        
        # สุ่มความเร็วในแนวตั้งเล็กน้อย (ลดการกระจายตัวในแนวดิ่ง)
        vertical_spread = abs(ship_velocity.y) / 30.0 if ship_velocity else 0.1  # ลดค่าลง
        self.velocity_y = random.uniform(-vertical_spread, vertical_spread)  # ทำให้ไอพ่นกระจายตัวในแนวดิ่งน้อยลง
        
        # สีของอนุภาคไอพ่น (สีส้มหรือสีเหลืองหรือสีขาว)
        colors = [(255, 200, 100), (255, 255, 100), (255, 255, 255)]
        self.color = random.choice(colors)
        
        # ความโปร่งใสของอนุภาค (เริ่มต้นทึบ และจะค่อยๆ จางลง)
        self.alpha = 255
    
    def update(self):
        # อัพเดทตำแหน่ง
        self.x += self.velocity_x
        self.y += self.velocity_y
        
        # เพิ่มอายุ
        self.age += 1
        
        # ลดความโปร่งใสตามอายุ
        self.alpha = max(0, 255 - (255 * self.age / self.lifetime))
        
        # ลดขนาดตามอายุ
        if self.age > self.lifetime / 2:
            self.radius = max(1, self.radius - 0.2)
    
    def draw(self, surface):
        # สร้าง surface ที่มีความโปร่งใสสำหรับวาดอนุภาค
        radius_int = int(self.radius)
        surface_size = radius_int * 2 + 2
        s = pygame.Surface((surface_size, surface_size), pygame.SRCALPHA)
        
        # วาดวงกลมด้วย anti-aliased circle สำหรับความลื่นไหล
        center_pos = radius_int + 1
        pygame.gfxdraw.aacircle(
            s,
            center_pos,
            center_pos,
            radius_int,
            (*self.color, int(self.alpha))
        )
        pygame.gfxdraw.filled_circle(
            s,
            center_pos,
            center_pos,
            radius_int,
            (*self.color, int(self.alpha))
        )
        
        # วาดลงบนพื้นหลัก
        surface.blit(s, (int(self.x - self.radius), int(self.y - self.radius)))
    
    def is_dead(self):
        # อนุภาคหมดอายุหรือไม่
        return self.age >= self.lifetime


detect = DetectHands()
calculate_obj = Calculate()

class CameraGame:
    def __init__(self, width=1920, height=1080, is_fullscreen=False):
        # Initialize pygame
        pygame.init()

        # Initialize pygame mixer for audio
        pygame.mixer.init()
        
        # เล่นเพลง cyberpunk-reset.mp3 เป็นเพลง background แบบวนซ้ำ
        try:
            pygame.mixer.music.load("spaceship-arcad.mp3")
            # ตั้งค่าระดับเสียงให้เหลือ 60% (ลดลง 40%)
            pygame.mixer.music.set_volume(0.6)
            pygame.mixer.music.play(-1)  # -1 คือเล่นวนไม่รู้จบ
            print("เริ่มเล่นเพลง background: cyberpunk-reset.mp3 (ระดับเสียง 60%)")
        except Exception as e:
            print(f"ไม่สามารถโหลดหรือเล่นเพลง background ได้: {e}")

        # ตั้งค่าขนาดหน้าจอตามที่รับมา
        self.WIDTH = width
        self.HEIGHT = height
        self.is_fullscreen = is_fullscreen
        self.windowed_size = (width, height)

        # สร้างหน้าจอตามโหมดที่กำหนด
        if self.is_fullscreen:
            self.screen = pygame.display.set_mode(
                (0, 0), 
                pygame.FULLSCREEN | pygame.HWSURFACE | pygame.DOUBLEBUF
            )
            self.WIDTH, self.HEIGHT = self.screen.get_size()
        else:
            self.screen = pygame.display.set_mode(
                (self.WIDTH, self.HEIGHT),
                pygame.RESIZABLE | pygame.HWSURFACE | pygame.DOUBLEBUF,
            vsync=1
        )
        pygame.mouse.set_visible(True)  # แสดงเมาส์
        print("Starting in HD mode:", self.WIDTH, "x", self.HEIGHT)
        pygame.display.set_caption("Camera Game for TRU 105 - HD")
        # เพิ่มประสิทธิภาพการแสดงผล และเพิ่มการรองรับเหตุการณ์ window ต่างๆ
        pygame.event.set_allowed([pygame.QUIT, pygame.KEYDOWN, pygame.KEYUP, 
                                pygame.WINDOWRESIZED, pygame.WINDOWMAXIMIZED,
                                pygame.WINDOWENTER, pygame.WINDOWFOCUSGAINED])
        # แสดงเมาส์เมื่อไม่ใช่โหมดเต็มจอ
        pygame.mouse.set_visible(True)
        
        # โหลดคะแนนสูงสุดจากไฟล์ JSON (ถ้ามี)
        self.load_high_score()
        
        # สร้าง PyMunk space สำหรับการจำลองฟิสิกส์
        self.space = pymunk.Space()
        self.space.gravity = (0, 1000)  # เพิ่มแรงโน้มถ่วงให้มากขึ้น (จาก 800 เป็น 1000)
        
        # ตัวแปรเกี่ยวกับ pinch แบบปุ่มกด
        self.last_pinch_time = 0        # เวลาล่าสุดที่ pinch (ms)
        self.cooldown_time = 200        # เวลา cooldown ระหว่างการกดปุ่ม (ms)
        self.pinch_button_pressed = False  # สถานะปุ่มกด (กดหรือไม่กด)
        self.button_ready = True        # พร้อมที่จะรับการกดปุ่มใหม่หรือไม่
        self.button_press_threshold = 0.03  # ระยะห่างที่ถือว่ากดปุ่ม (pinch)
        self.button_release_threshold = 0.10  # ระยะห่างที่ถือว่าปล่อยปุ่ม (release)

        # Initialize camera (0 is usually the default camera)
        self.camera = cv2.VideoCapture(0)
        if not self.camera.isOpened():
            print("Error: Could not open camera.")
            sys.exit()

        # กำหนดความละเอียดกล้องให้ใกล้เคียงกับขนาด HD
        # แต่ไม่จำเป็นต้องเท่ากัน เพราะเราไม่ได้แสดงภาพจากกล้องโดยตรง
        # เราใช้กล้องสำหรับการตรวจจับ gesture เท่านั้น
        # กล้อง webcam บางรุ่นอาจไม่รองรับ HD ให้ใช้ความละเอียดสูงสุดที่กล้องรองรับ
        target_width = min(1920, self.WIDTH)  # ไม่เกิน HD
        target_height = min(1080, self.HEIGHT)  # ไม่เกิน HD
        
        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, target_width)
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, target_height)
        
        # เก็บค่าความละเอียดจริงของกล้อง (อาจแตกต่างจากที่ขอ)
        self.cam_width = int(self.camera.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.cam_height = int(self.camera.get(cv2.CAP_PROP_FRAME_HEIGHT))

        # Game variables
        self.running = True
        self.clock = pygame.time.Clock()
        self.fps = 60  # ปรับ FPS ให้เหมาะสมกับขนาด HD (60Hz) เพื่อการเคลื่อนไหวที่ลื่นไหล
        self.last_time = pygame.time.get_ticks()
        self.dt = 0  # delta time สำหรับการเคลื่อนไหวที่สม่ำเสมอ
        self.physics_substeps = 4  # จำนวนการคำนวณฟิสิกส์ย่อยต่อเฟรม (เพิ่มความแม่นยำ)
        
        # อนุภาคการระเบิด
        self.explosion_particles = []
        self.explosion_active = False
        self.explosion_duration = 60  # เฟรมที่แสดงการระเบิด
        
        # ตัวแปรสำหรับการดีเลย์การเกิดใหม่ของยาน
        self.respawn_delay = 1000  # 1 วินาที (หน่วยเป็น ms)
        self.respawn_timer = 0  # นับเวลาที่ผ่านไปหลังชน
        self.ship_hidden = False  # สถานะการซ่อนยาน
        self.collision_handled = False  # ตัวแปรใหม่เพื่อติดตามว่าการชนได้รับการจัดการแล้วในเฟรมนี้หรือยัง
        
        # ตัวแปรสำหรับภาวะอมตะชั่วคราว
        self.invulnerable = False  # สถานะอมตะ
        self.invulnerable_duration = 2000  # ระยะเวลาอมตะ 2 วินาที (ms) - เพิ่มเป็น 2 วินาที
        self.invulnerable_timer = 0  # นับเวลาที่อยู่ในภาวะอมตะ
        self.blink_interval = 100  # ช่วงกระพริบ (ms) - ปรับให้กระพริบช้าลงเล็กน้อย
        self.last_blink_time = 0  # เวลาล่าสุดที่เปลี่ยนสถานะการกระพริบ
        self.ship_visible = True  # ช่วยในการกระพริบ
        
        # ตัวแปรสำหรับระบบชีวิต
        self.lives = 3  # จำนวนชีวิตเริ่มต้น (เล่นได้ 3 ครั้ง)
        self.game_over = False  # สถานะจบเกม
        self.last_time_before_game_over = 0  # เวลาล่าสุดก่อนเกมจบ (ใช้เพื่อหยุดเวลา)

        # Colors
        self.BLACK = (0, 0, 0)
        self.WHITE = (255, 255, 255)
        self.RED = (255, 0, 0)
        self.GREEN = (0, 255, 0)
        self.GRAY = (150, 150, 150)
        self.LIGHT_BLUE = (100, 100, 255)
        
        # ตัวแปรสำหรับระบบคะแนน
        self.score = 0
        self.high_score = 0
        
        # ตัวแปรสำหรับระบบบันทึกคะแนน
        self.score_file = "game_scores.json"
        self.player_name = ""
        self.input_active = False
        self.saved = False
        self.max_name_length = 12  # จำกัดความยาวชื่อผู้เล่น
        self.scores_list = []  # รายการคะแนนทั้งหมด
        self.show_high_scores = False  # สถานะการแสดงตารางคะแนนสูงสุด
        self.max_scores_display = 50  # จำนวนสูงสุดของคะแนนที่จะแสดง
        
        # ตัวแปรสำหรับระบบ scroll ตารางคะแนน
        self.scroll_y = 0  # ตำแหน่ง y ปัจจุบันของการเลื่อน
        self.scroll_speed = 30  # ความเร็วในการเลื่อน (pixels ต่อการเลื่อนหนึ่งครั้ง)
        self.scroll_bar_width = 15  # ความกว้างของแถบเลื่อน
        
        # โหลดรูปภาพยานอวกาศและศัตรู
        try:
            # โหลดรูปภาพยานอวกาศ (ship.png)
            self.ship_image = pygame.image.load("1x/ship.png").convert_alpha()
            # ปรับขนาดภาพให้เหมาะสมกับหน้าจอ HD
            ship_size = int(100 * (self.HEIGHT / 720))  # ขนาดประมาณ 90 pixels ที่ความละเอียด HD
            self.ship_image = pygame.transform.scale(self.ship_image, (ship_size, ship_size))
            # หมุนรูปภาพ -90 องศาตั้งแต่เริ่มต้น (หันไปทางซ้าย)
            # ในระบบ PyGame การหมุน -90 หมายถึงหมุนตามเข็มนาฬิกา 90 องศา
            self.ship_image = pygame.transform.rotate(self.ship_image, -90)
            # เก็บภาพที่หมุนแล้วเป็นภาพถาวรไม่มีการหมุนเพิ่มเติม
            print("โหลดรูปภาพ ship.png สำเร็จและหมุน -90 องศา (หันไปทางซ้าย)")
            
            # โหลดรูปภาพศัตรู (enemy.png)
            self.enemy_image = pygame.image.load("1x/enemy.png").convert_alpha()
            # ปรับขนาดภาพให้เหมาะสมกับขนาดของ spam
            enemy_size = int(70 * (self.HEIGHT / 720))  # ขนาดประมาณ 45 pixels ที่ความละเอียด HD
            self.enemy_image = pygame.transform.scale(self.enemy_image, (enemy_size, enemy_size))
            print("โหลดรูปภาพ enemy.png สำเร็จ")
        except pygame.error as e:
            print(f"ไม่สามารถโหลดรูปภาพได้: {e}")
            # ถ้าไม่สามารถโหลดรูปภาพได้ จะใช้รูปทรงเรขาคณิตแทน
            self.ship_image = None
            self.enemy_image = None
            
        # Create a single circle at 1/3 of the screen width from the left
        self.circles = []
        x = int(self.WIDTH // 3)  # 1/3 ของความกว้างหน้าจอจากด้านซ้าย
        y = self.HEIGHT // 2      # กึ่งกลางแนวตั้งของหน้าจอ
        
        # ปรับขนาดวงกลมตามความสูงของหน้าจอ HD
        circle_radius = int(45 * (self.HEIGHT / 720))  # เพิ่มขนาดเริ่มต้นให้เหมาะกับ HD
        self.circles.append(Circle(x, y, radius=circle_radius, space=self.space))  # สร้างวงกลมที่มี physics
        
        # กำหนดขอบเขตของพื้นที่เกม
        self.game_width = self.WIDTH
        self.game_height = self.HEIGHT
        
        # สร้างระบบเพิ่มความยาก
        self.game_start_time = pygame.time.get_ticks()  # เวลาเริ่มเกม
        self.difficulty_level = 2  # ระดับความยากเริ่มต้น (จำนวน enemy)
        self.difficulty_interval = 18000  # เวลาในการเพิ่มความยาก (20 วินาที)
        self.last_difficulty_update = pygame.time.get_ticks()  # เวลาล่าสุดที่อัพเดทความยาก
        
        # สร้าง spams (สี่เหลี่ยมที่เคลื่อนที่)
        self.spams = []
        self.create_spams(self.difficulty_level)  # สร้าง spam ตามระดับความยาก (เริ่มต้น = 1)
        self.spawn_interval = 2000  # ช่วงเวลาระหว่างการสร้าง spam ใหม่ 2 วินาที (ms)
        self.last_spawn_time = pygame.time.get_ticks()  # เวลาที่สร้าง spam ล่าสุด
        
        # สร้างวงกลมสีแดงขนาดเล็กสำหรับฉากหลัง
        self.bg_circles = []
        self.create_bg_circles(15)  # สร้างวงกลมฉากหลัง 15 วงเริ่มต้น
        self.bg_circle_spawn_interval = 500  # สร้างวงกลมใหม่ทุก 0.5 วินาที
        self.last_bg_circle_spawn_time = pygame.time.get_ticks()
        
        # สร้างลิสต์สำหรับเก็บอนุภาคไอพ่นของยานอวกาศ
        self.exhaust_particles = []
        self.exhaust_spawn_interval = 20  # ลดเวลาสร้างไอพ่น จาก 50 เป็น 20 ms (สร้างถี่ขึ้น)
        self.last_exhaust_spawn_time = pygame.time.get_ticks()

    def create_spams(self, count):
        """สร้าง spam (สี่เหลี่ยม) ตามจำนวนที่ระบุ"""
        for _ in range(count):
            # สุ่มตำแหน่งแกน Y ให้ครอบคลุมทั้งหน้าจอ รวมถึงตรงกลาง
            margin = self.HEIGHT // 20  # ลดขนาด margin เพื่อให้มีพื้นที่มากขึ้น
            
            # สุ่มตำแหน่ง Y ในช่วงทั้งหมดของหน้าจอ ยกเว้นขอบบนและล่าง
            y = random.randint(margin, self.HEIGHT - margin)
            
            # ใช้ความเร็วคงที่ ปรับตามขนาดหน้าจอ
            # เพิ่มความเร็วเล็กน้อยให้เหมาะสมกับจอกว้าง
            speed = 10 * (self.WIDTH / 1024) * 1.1  # ปรับความเร็วตามขนาดจอ
            
            # กำหนดขนาดตามรูปภาพ enemy
            if hasattr(self, 'enemy_image') and self.enemy_image:
                size = self.enemy_image.get_width()  # ใช้ขนาดของรูปภาพ
            else:
                # ถ้าไม่มีรูปภาพ สร้างขนาดตามเดิม
                size = random.randint(25, 45) * (self.HEIGHT / 768)  # ปรับขนาดตามความสูงของจอ
                size = int(size)
            
            # สร้าง spam ที่ด้านขวาของจอและเพิ่มเข้าไปในรายการ
            # ใช้ความกว้างจอจริง ไม่มีการลดขนาด
            spam = Spam(y, width=size, height=size, speed=speed, screen_width=self.WIDTH)
            self.spams.append(spam)
    
    def create_bg_circles(self, count):
        """สร้างวงกลมสีแดงขนาดเล็กเป็นฉากหลังตามจำนวนที่กำหนด"""
        for _ in range(count):
            # สร้างวงกลมฉากหลัง
            bg_circle = BackgroundCircle(self.WIDTH, self.HEIGHT)
            # วางตำแหน่งสุ่มทั่วทั้งหน้าจอ (ไม่ใช่แค่ด้านขวา)
            bg_circle.x = random.randint(0, self.WIDTH)
            self.bg_circles.append(bg_circle)
            
    def cleanup(self):
        """Clean up resources"""
        if hasattr(self, 'camera') and self.camera is not None:
            self.camera.release()
            print("Camera released")
        # หยุดเพลงถ้ากำลังเล่นอยู่
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
        # ล้างทรัพยากรอื่นๆ ถ้ามี
        self.running = False
        # ล้างอนุภาคและเอฟเฟกต์ต่างๆ
        self.explosion_particles.clear()
        self.exhaust_particles.clear()
        # เคลียร์ spam objects
        self.spams.clear()
        
    def create_explosion(self, x, y):
        """สร้างเอฟเฟกต์ระเบิดที่ตำแหน่งที่กำหนด"""
        # ตรวจสอบว่าการชนถูกจัดการแล้วหรือไม่
        if self.collision_handled:
            return  # ไม่สร้างระเบิดซ้ำในเฟรมเดียวกัน
            
        # ล้างอนุภาคระเบิดเดิม (ถ้ามี) เพื่อป้องกันการสะสม
        self.explosion_particles.clear()
            
        # สร้างอนุภาคการระเบิดหลายๆ อัน
        num_particles = random.randint(20, 30)  # จำนวนอนุภาค
        
        for _ in range(num_particles):
            # สุ่มตำแหน่งเริ่มต้นรอบๆ จุดระเบิดเล็กน้อย
            particle_x = x + random.randint(-5, 5)
            particle_y = y + random.randint(-5, 5)
            
            # สร้างอนุภาคระเบิดใหม่
            particle = ExplosionParticle(particle_x, particle_y)
            self.explosion_particles.append(particle)

    def check_collision(self, circle, spam):
        """ตรวจสอบการชนกันระหว่างยานอวกาศและสี่เหลี่ยม"""
        # ถ้าใช้รูปภาพ ship ให้ปรับขนาด collision radius
        collision_radius = circle.radius
        
        # ถ้ามีการโหลดรูปภาพ ใช้ขนาดของรูปภาพหารด้วย 2.5 เป็น collision radius
        # (เนื่องจากรูปภาพใหญ่กว่าวงกลม แต่พื้นที่ที่ชนจริงอาจเล็กกว่า)
        if hasattr(self, 'ship_image') and self.ship_image:
            ship_size = max(self.ship_image.get_width(), self.ship_image.get_height())
            collision_radius = ship_size / 2.5  # ใช้ขนาดที่เล็กกว่ารูปภาพจริงเล็กน้อย
            
        # ตรวจสอบระยะห่างระหว่างจุดศูนย์กลางของยานและจุดที่ใกล้ที่สุดบนสี่เหลี่ยม
        closest_x = max(spam.x, min(circle.x, spam.x + spam.width))
        closest_y = max(spam.y, min(circle.y, spam.y + spam.height))
        
        # คำนวณระยะห่างระหว่างจุดศูนย์กลางของยานและจุดที่ใกล้ที่สุด
        distance_x = circle.x - closest_x
        distance_y = circle.y - closest_y
        distance = (distance_x ** 2 + distance_y ** 2) ** 0.5
        
        # ถ้าระยะห่างน้อยกว่ารัศมีที่กำหนด ถือว่ามีการชนกัน
        return distance < collision_radius
    
    # ลบฟังก์ชัน toggle_fullscreen ที่ไม่ต้องการใช้งานแล้ว
            
    def process_frame(self, frame):
        """Process the camera frame - เฉพาะสำหรับการตรวจจับ gesture เท่านั้น ไม่ได้แสดงผล"""
        # Flip horizontally for a mirror effect
        frame = cv2.flip(frame, 1)
        
        # ไม่จำเป็นต้องปรับขนาดเป็นเต็มจอ เพราะเราจะไม่แสดงภาพจากกล้องในหน้าจอเกม
        # เราเพียงแค่ใช้กล้องเพื่อตรวจจับมือเท่านั้น
        
        # แปลง BGR เป็น RGB สำหรับการประมวลผล (ไม่ใช่สำหรับแสดงผล)
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # เราจะไม่นำภาพจากกล้องไปแสดงในหน้าจอเกมอีกต่อไป
        return frame
    
    def reset_game(self):
        """รีเซ็ตสถานะเกมทั้งหมดเพื่อเริ่มเกมใหม่"""
        # รีเซ็ตสถานะเกม
        self.game_over = False
        self.lives = 3  # คืนชีวิตกลับเป็น 3
        self.score = 0  # รีเซ็ตคะแนนเป็น 0
        self.last_time_before_game_over = 0  # รีเซ็ตเวลาก่อนเกมจบ
        
        # รีเซ็ตสถานะระบบบันทึกคะแนน
        self.player_name = ""
        self.input_active = False
        self.saved = False
        self.show_high_scores = False  # ปิดการแสดงตารางคะแนนเมื่อเริ่มเกมใหม่
        self.scroll_y = 0  # รีเซ็ตตำแหน่งเลื่อนเป็นบนสุด
        
        # รีเซ็ตสถานะอมตะ
        self.invulnerable = False
        self.ship_visible = True
        
        # เคลียร์สิ่งกีดขวางและอนุภาคทั้งหมด
        self.spams = []  # สร้างลิสต์ใหม่แทนที่จะเคลียร์
        self.explosion_particles = []  # สร้างลิสต์ใหม่แทนที่จะเคลียร์
        self.exhaust_particles = []  # สร้างลิสต์ใหม่แทนที่จะเคลียร์
        self.bg_circles = []  # สร้างลิสต์ใหม่แทนที่จะเคลียร์
        
        # รีเซ็ตระบบฟิสิกส์ทั้งหมด
        # ลบวัตถุเดิมออกจาก space และสร้าง space ใหม่
        if hasattr(self, 'space'):
            self.space = pymunk.Space()  # สร้าง space ใหม่
            self.space.gravity = (0, 1000)  # ตั้งค่าแรงโน้มถ่วงใหม่
        
        # สร้างวงกลม (ยานอวกาศ) ใหม่
        self.circles = []  # เคลียร์ลิสต์เดิม
        x = int(self.WIDTH // 3)  # 1/3 ของความกว้างหน้าจอจากด้านซ้าย
        y = self.HEIGHT // 2      # กึ่งกลางแนวตั้งของหน้าจอ
        
        # ปรับขนาดวงกลมตามความสูงของหน้าจอ
        circle_radius = int(45 * (self.HEIGHT / 720))
        self.circles.append(Circle(x, y, radius=circle_radius, space=self.space))  # สร้างวงกลมใหม่
        
        # แสดงยานอวกาศ
        self.ship_hidden = False
        self.collision_handled = False
        
        # รีเซ็ตระดับความยาก
        self.difficulty_level = 1
        
        # รีเซ็ตเวลาเกม
        current_time = pygame.time.get_ticks()
        self.game_start_time = current_time  # รีเซ็ตเวลาเริ่มต้นเกม
        
        # รีเซ็ตตัวแปรเวลาทั้งหมด
        self.last_spawn_time = current_time  # เวลาสร้าง spam ล่าสุด
        self.last_bg_circle_spawn_time = current_time  # เวลาสร้างวงกลมพื้นหลังล่าสุด
        self.last_level_up_time = current_time  # เวลาเพิ่มระดับความยากล่าสุด
        self.last_exhaust_spawn_time = current_time  # เวลาสร้างไอพ่นล่าสุด
        self.last_difficulty_update = current_time  # เวลาล่าสุดที่อัพเดทความยาก
        self.respawn_timer = 0  # เวลานับถอยหลังการเกิดใหม่
        self.pinch_button_pressed = False  # สถานะปุ่มกด
        self.button_ready = True  # พร้อมรับการกดปุ่มใหม่
        
        # รีเซ็ตช่วงเวลาการสร้าง spam
        self.spawn_interval = 2000  # รีเซ็ตเป็นค่าเริ่มต้น (2 วินาที)
        
        # สร้างวงกลมพื้นหลังใหม่
        self.create_bg_circles(30)  # สร้างวงกลมพื้นหลังเริ่มต้น
        
        # สร้าง spam เริ่มต้นตามระดับความยาก
        self.create_spams(self.difficulty_level)
        
        # เริ่มเล่นเพลงใหม่ (ถ้ามี)
        if hasattr(self, 'background_music'):
            pygame.mixer.music.stop()  # หยุดเพลงที่เล่นอยู่ก่อน
            pygame.mixer.music.play(-1)  # เล่นเพลงแบบวนซ้ำ
        
        print("เริ่มเกมใหม่! ชีวิต: 3, คะแนน: 0, ระดับความยาก: 1")
    
    def run(self):
        """Main game loop"""
        pygame.display.set_caption("Midair Ship")
        while self.running:
            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.VIDEORESIZE:
                    # จัดการเมื่อมีการปรับขนาดหน้าจอ
                    if not self.is_fullscreen:  # ไม่ต้องทำอะไรถ้าอยู่ในโหมดเต็มจอ
                        self.WIDTH, self.HEIGHT = event.size
                        self.screen = pygame.display.set_mode((self.WIDTH, self.HEIGHT), pygame.RESIZABLE | pygame.HWSURFACE | pygame.DOUBLEBUF)
                        # บันทึกขนาดหน้าต่างใหม่
                        self.windowed_size = (self.WIDTH, self.HEIGHT)
                        
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        # ถ้าตารางคะแนนสูงสุดกำลังแสดงอยู่ กด Escape จะปิดตาราง
                        if self.show_high_scores:
                            self.show_high_scores = False
                        else:
                            self.running = False
                    elif event.key == pygame.K_F11 or (event.key == pygame.K_f and pygame.key.get_mods() & pygame.KMOD_ALT):
                        # สลับโหมดเต็มจอ
                        self.is_fullscreen = not self.is_fullscreen
                        if self.is_fullscreen:
                            # บันทึกขนาดหน้าจอปกติ
                            self.windowed_size = (self.WIDTH, self.HEIGHT)
                            # สลับเป็นโหมดเต็มจอ
                            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN | pygame.HWSURFACE | pygame.DOUBLEBUF)
                            self.WIDTH, self.HEIGHT = self.screen.get_size()
                        else:
                            # กลับไปยังโหมดหน้าต่าง
                            self.screen = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE | pygame.HWSURFACE | pygame.DOUBLEBUF)
                            self.WIDTH, self.HEIGHT = self.windowed_size
                        if self.show_high_scores:
                            self.show_high_scores = False
                        else:
                            # ถ้าไม่มีตารางคะแนนแสดงอยู่ ให้ออกจากเกม
                            self.running = False
                    elif self.game_over and self.input_active:
                        if event.key == pygame.K_RETURN:
                            # ถ้ากด Enter และชื่อไม่ว่างเปล่า ให้บันทึกคะแนน
                            if self.player_name.strip() and not self.saved:
                                self.saved = self.save_score()
                                self.input_active = False  # ปิดการรับข้อความ
                        elif event.key == pygame.K_BACKSPACE:
                            # ลบตัวอักษรสุดท้าย
                            self.player_name = self.player_name[:-1]
                        else:
                            # เพิ่มตัวอักษรเข้าไปใน player_name
                            # ใช้ได้เฉพาะตัวอักษรที่พิมพ์ได้ และจำกัดความยาว
                            if len(self.player_name) < self.max_name_length and event.unicode.isprintable():
                                self.player_name += event.unicode
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mouse_pos = pygame.mouse.get_pos()
                    
                    # ตรวจสอบการคลิกปุ่ม Back
                    if hasattr(self, 'back_button') and self.back_button.collidepoint(mouse_pos):
                        self.cleanup()  # ทำความสะอาดทรัพยากรก่อนออก
                        return "main_menu"  # กลับไปยัง main_menu
                    
                    # ตรวจสอบว่าเกมจบแล้วหรือไม่
                    if self.game_over:
                        # ตรวจสอบการคลิกที่ช่องกรอกชื่อ
                        if hasattr(self, 'input_box') and self.input_box.collidepoint(mouse_pos):
                            self.input_active = True
                        else:
                            self.input_active = False
                        
                        # ตรวจสอบการคลิกที่ปุ่ม Save
                        if not self.saved and hasattr(self, 'save_button') and self.save_button.collidepoint(mouse_pos):
                            # บันทึกคะแนนเฉพาะเมื่อมีชื่อ
                            if self.player_name.strip():
                                self.saved = self.save_score()
                                # โหลดคะแนนใหม่หลังจากบันทึก
                                self.load_high_score()
                        
                        # ตรวจสอบการคลิกที่ปุ่ม Restart
                        if hasattr(self, 'restart_button') and self.restart_button.collidepoint(mouse_pos):
                            # เรียกใช้ฟังก์ชันเริ่มเกมใหม่
                            self.reset_game()
                # กรณีมีการเลื่อนเมาส์ (mouse wheel)
                elif event.type == pygame.MOUSEWHEEL and self.show_high_scores:
                    # เลื่อนขึ้น/ลงตามการหมุนล้อเมาส์
                    if event.y > 0:
                        # เลื่อนขึ้น
                        self.scroll_y = max(0, self.scroll_y - self.scroll_speed)
                    elif event.y < 0:
                        # เลื่อนลง
                        max_scroll = max(0, self.content_height - self.visible_content_height)
                        self.scroll_y = min(max_scroll, self.scroll_y + self.scroll_speed)
                
                # กรณีมีการเปลี่ยนขนาดหน้าต่าง
                elif event.type == pygame.WINDOWRESIZED:
                    print(f"Window resized to: {event.x}x{event.y}")
                    # ไม่ต้องทำอะไร เมื่อหน้าต่างถูกปรับขนาด

            # Clear the screen
            self.screen.fill(self.BLACK)

            # Capture frame from camera - ใช้สำหรับการตรวจจับ gesture เท่านั้น
            ret, frame = self.camera.read()
            if not ret:
                print("Error: Failed to capture image")
                break

            # Process the frame - ใช้สำหรับการตรวจจับ gesture เท่านั้น ไม่แสดงผลบนหน้าจอเกม
            processed_frame = self.process_frame(frame)
            
            # สร้าง surface สำหรับวาดผลการตรวจจับเท่านั้น ไม่ใช่วิดีโอจริง
            # เราจะไม่แสดงวิดีโอจากกล้อง แต่เป็นแค่การแสดงผลการตรวจจับ gesture

            # ตรวจจับมือจากวิดีโอ (ใช้สำหรับการตรวจจับ gesture เท่านั้น)
            results = detect.detect_hands(processed_frame)
            vetor_hand = detect.split_hands_normal(results)

            # ใช้ข้อมูลการตรวจจับมือเพื่อควบคุมเกมเท่านั้น ไม่ได้แสดงภาพวิดีโอ
            distance_text = "No hand detected"
            current_time = pygame.time.get_ticks()  # เวลาปัจจุบัน

            if vetor_hand and vetor_hand.right:
                calculate_obj.drawing(processed_frame, vetor_hand.right, (255, 0, 0), (255, 255, 255))
                p1 = vetor_hand.right[4]  # Thumb tip
                p2 = vetor_hand.right[8]  # Index finger tip
                
                # คำนวณระยะห่าง - ใช้แค่ x และ y เพื่อความแม่นยำในมุมมอง 2D
                distance = np.sqrt((p2.x - p1.x)**2 + (p2.y - p1.y)**2)
                
                # คำนวณแรงผลักตามระยะห่าง
                pinch_status = "Ready"
                
                # คำนวณเวลาตั้งแต่ pinch ครั้งล่าสุด
                time_since_last_pinch = current_time - self.last_pinch_time
                
                # ระบบการกดปุ่มแบบ pinch
                # 1. ถ้าระยะห่างน้อยกว่าเกณฑ์การกดปุ่ม (นิ้วชิดกัน) -> ถือว่ากดปุ่ม
                if distance < self.button_press_threshold:
                    # ถ้าปุ่มยังไม่ถูกกด และพร้อมที่จะรับการกดใหม่ และเกมยังไม่จบ
                    if not self.pinch_button_pressed and self.button_ready and not self.game_over:
                        # ส่งแรงผลักทันทีเมื่อกดปุ่ม (เหมือนกดปุ่ม)
                        
                        # ใช้ flap เพื่อสร้างแรงผลักทันทีผ่าน PyMunk
                        if self.circles:
                            self.circles[0].flap()  # ใช้ฟังก์ชัน flap ที่เราสร้างขึ้นใหม่
                        
                        self.pinch_button_pressed = True  # ตั้งค่าว่าปุ่มถูกกดแล้ว
                        self.button_ready = False  # ยังไม่พร้อมรับการกดใหม่จนกว่าจะปล่อย
                        self.last_pinch_time = current_time
                        pinch_status = "BUTTON PRESSED! (FLAP)"
                    else:
                        # ปุ่มถูกกดค้างอยู่
                        pinch_status = "Button Held"
                        # ไม่มีการส่งแรงเพิ่มเติมเมื่อกดค้าง
                
                # 2. ถ้าระยะห่างมากกว่าเกณฑ์การปล่อยปุ่ม -> ถือว่าปล่อยปุ่ม
                elif distance > self.button_release_threshold:
                    if self.pinch_button_pressed:  # ถ้าปุ่มถูกกดอยู่ก่อนหน้า
                        self.pinch_button_pressed = False  # ปล่อยปุ่ม
                        self.button_ready = True  # พร้อมรับการกดปุ่มใหม่
                        pinch_status = "BUTTON RELEASED"
                    else:
                        pinch_status = "No Button"
                    
                    # ไม่ต้องทำอะไรกับแรงเมื่อปล่อยปุ่ม เพราะใช้ flap ครั้งเดียวแล้ว
                
                # 3. อยู่ในช่วงระหว่างการกดและปล่อย - ไม่มีการเปลี่ยนแปลงสถานะ
                else:
                    # คงสถานะเดิม
                    if self.pinch_button_pressed:
                        pinch_status = "Still Pressed"
                    else:
                        pinch_status = "Still Released"
                    
                    # ไม่ต้องจัดการแรงเพิ่มเติม ใช้ flap โดยตรงแล้ว
                
                # เพิ่มข้อมูลการแสดงผล
                distance_text = f"Distance: {distance:.2f} | Flaps: {self.circles[0].flap_count} | {pinch_status}"
                # ปรับขนาดและตำแหน่งตามขนาดหน้าจอ
                
                # สีของเส้นเปลี่ยนตามสถานะ pinch (แบบปุ่มกด)
                if self.pinch_button_pressed and not self.game_over:
                    line_color = (0, 0, 255)  # สีแดงเข้มเมื่อกดปุ่ม
                    line_width = 5  # เส้นหนาขึ้นเมื่อกดปุ่ม
                else:
                    line_color = (0, 255, 255)  # สีฟ้าเมื่อไม่ได้กดปุ่ม
                    line_width = 2  # เส้นปกติเมื่อไม่ได้กดปุ่ม

                # Draw a line between the fingers in processed_frame
                # เราจะใช้ข้อมูลการตรวจจับมาเป็นข้อมูลควบคุมเกมเท่านั้น
                # ไม่จำเป็นต้องแสดงภาพจากกล้องในหน้าจอเกม
                
                # ขยายพิกัดเต็มพื้นที่หน้าจอด้วยการคูณกับความกว้างและความสูงทั้งหมดของเกม
                start_point = (int(p1.x * self.WIDTH), int(p1.y * self.HEIGHT))
                end_point = (int(p2.x * self.WIDTH), int(p2.y * self.HEIGHT))
                
                # วาดเส้นเชื่อมนิ้ว
                cv2.line(processed_frame, start_point, end_point, line_color, line_width)
                
                # คำนวณจุดกึ่งกลางระหว่างนิ้วโป้งและนิ้วชี้
                # ใช้พิกัดนี้สำหรับการตรวจจับ gesture และการควบคุมเท่านั้น
                # ไม่ได้แสดงภาพจากกล้องในหน้าจอเกม
                center_x = int((p1.x + p2.x)/2 * self.WIDTH)
                center_y = int((p1.y + p2.y)/2 * self.HEIGHT)
                center_point = (center_x, center_y)
                
                # กำหนดขนาดปุ่มตามสัดส่วนของหน้าจอเกมโดยตรง
                base_button_radius = 25 * (self.HEIGHT / 768)  # รัศมีของปุ่มปรับตามความสูงของหน้าจอ
                button_radius = int(base_button_radius)
                
                # คำนวณขนาดของปุ่มตามระยะห่าง (ยิ่งนิ้วชิดกัน ปุ่มยิ่งเล็กลง)
                dynamic_radius = button_radius
                if distance < 0.1:
                    scale_factor = 0.7 + (distance / 0.1) * 0.3
                    dynamic_radius = int(button_radius * scale_factor)
                
                # วาดวงกลมที่แสดงปุ่ม
                if self.pinch_button_pressed:
                    # ปุ่มถูกกด - สีแดง, วงกลมทึบ
                    cv2.circle(processed_frame, center_point, dynamic_radius, (0, 0, 200), -1, cv2.LINE_AA)
                    cv2.circle(processed_frame, center_point, dynamic_radius, (0, 0, 255), 3, cv2.LINE_AA)
                    # วาดสัญลักษณ์การกด
                    cv2.line(processed_frame, (center_x-10, center_y), (center_x+10, center_y), (255, 255, 255), 3)
                    
                    # แสดงสัญลักษณ์การกดปุ่ม
                    font_scale = 0.5 * (self.HEIGHT / 768)  # ปรับขนาดตัวอักษรตามความสูงของหน้าจอ
                    cv2.putText(processed_frame, "FLAP!", 
                                (center_x - int(20 * (self.WIDTH / 1024)), center_y + int(5 * (self.HEIGHT / 768))), 
                                cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), max(1, int(self.HEIGHT / 768)))
                else:
                    # ปุ่มไม่ถูกกด - สีฟ้า, วงกลมโปร่ง
                    cv2.circle(processed_frame, center_point, dynamic_radius, (200, 200, 0), -1, cv2.LINE_AA)
                    cv2.circle(processed_frame, center_point, dynamic_radius, (255, 255, 0), 3, cv2.LINE_AA)
                    # วาดเครื่องหมายบวก
                    cv2.line(processed_frame, (center_x-10, center_y), (center_x+10, center_y), (255, 255, 255), 3)
                    cv2.line(processed_frame, (center_x, center_y-10), (center_x, center_y+10), (255, 255, 255), 3)
                
                # แสดงจำนวน flap count ใต้ปุ่ม
                if isinstance(center_point, tuple) and len(center_point) == 2:
                    flap_text = f"Flaps: {self.circles[0].flap_count}"
                    font_scale = 0.6 * (self.HEIGHT / 768)  # ปรับขนาดตัวอักษรตามความสูงของหน้าจอ
                    x_offset = int(40 * (self.WIDTH / 1024))
                    y_offset = int(40 * (self.HEIGHT / 768))
                    cv2.putText(processed_frame, flap_text, 
                                (center_point[0] - x_offset, center_point[1] + y_offset), 
                                cv2.FONT_HERSHEY_SIMPLEX, font_scale, (200, 200, 200), max(1, int(self.HEIGHT / 768)), cv2.LINE_AA)

            if vetor_hand and vetor_hand.left:
                calculate_obj.drawing(processed_frame, vetor_hand.left, (0, 255, 0), (255, 255, 255))

            # คำนวณ delta time เพื่อให้การเคลื่อนที่สม่ำเสมอไม่ว่า framerate จะเป็นเท่าไร
            # ใช้ค่าคงที่สำหรับการคำนวณฟิสิกส์เพื่อความเสถียร
            dt = 1/60.0  # คงที่ที่ 60 FPS สำหรับการคำนวณฟิสิกส์
            
            # อัปเดต PyMunk physics ด้วยการแบ่งเป็น substeps เพื่อความแม่นยำและลื่นไหล
            for _ in range(self.physics_substeps):  # เพิ่มเป็น 4 substeps
                self.space.step(dt/self.physics_substeps)
            
            # รับเวลาปัจจุบัน
            current_time = pygame.time.get_ticks()
            
            # รีเซ็ตตัวแปร collision_handled ในแต่ละเฟรม
            # รีเซ็ตเฉพาะเมื่อ:
            # 1. ยานไม่ได้ซ่อนอยู่
            # 2. ไม่อยู่ในสถานะอมตะ หรือ ถ้าอยู่ในสถานะอมตะต้องผ่านไปแล้วอย่างน้อย 100ms
            if not self.ship_hidden:
                if not self.invulnerable or (current_time - self.invulnerable_timer > 100):
                    self.collision_handled = False
            
            # อัพเดทสถานะอมตะชั่วคราว
            if self.invulnerable:
                # ตรวจสอบว่าหมดเวลาอมตะหรือยัง
                if current_time - self.invulnerable_timer >= self.invulnerable_duration:
                    self.invulnerable = False
                    self.ship_visible = True  # รีเซ็ตให้มองเห็นยานตลอด
                    print("สิ้นสุดภาวะอมตะ")
                else:
                    # ทำให้ยานกระพริบเพื่อแสดงว่าอยู่ในภาวะอมตะ (เร็วขึ้น)
                    if current_time - self.last_blink_time >= self.blink_interval:
                        self.ship_visible = not self.ship_visible
                        self.last_blink_time = current_time
            
            # อัพเดทอนุภาคการระเบิด (ไม่ขึ้นกับสถานะของยาน ทำงานเสมอ)
            for particle in self.explosion_particles[:]:
                particle.update()
                if particle.is_dead():
                    self.explosion_particles.remove(particle)
            
            # ตรวจสอบการเกิดใหม่ของยาน
            if self.ship_hidden and not self.game_over:
                # ถ้าเวลาผ่านไปตามที่กำหนด ให้เกิดยานใหม่
                if current_time - self.respawn_timer >= self.respawn_delay:
                    if self.circles:
                        # รีเซ็ตตำแหน่งยานไปที่ตำแหน่งเริ่มต้น
                        spawn_x = int(self.WIDTH // 3)
                        spawn_y = self.HEIGHT // 2
                        self.circles[0].body.position = (spawn_x, spawn_y)
                        self.circles[0].body.velocity = (0, 0)
                        # เคลียร์สถานะการชน
                        self.circles[0].hit_boundary = False
                    
                    # เริ่มภาวะอมตะ
                    self.invulnerable = True
                    self.invulnerable_timer = current_time
                    self.last_blink_time = current_time
                    self.ship_hidden = False
                    self.collision_handled = True  # ตั้งเป็น True เพื่อป้องกันการชนทันที
                    
                    # ล้าง enemies ที่อยู่ใกล้จุดเกิด
                    safe_radius = 150  # รัศมีปลอดภัยรอบจุดเกิด
                    self.spams = [spam for spam in self.spams if 
                                abs(spam.x - spawn_x) > safe_radius or 
                                abs(spam.y - spawn_y) > safe_radius]
                    
                    print(f"อมตะชั่วคราว! {self.invulnerable_duration/1000:.1f} วินาที")
            
            # ตรวจสอบและอัปเดตวงกลมฉากหลัง
            # 1. อัปเดตวงกลมที่มีอยู่
            for bg_circle in self.bg_circles[:]:  # ใช้ copy ของรายการเพื่อสามารถลบระหว่างวนรอบได้
                if bg_circle.update(self.dt):  # ส่ง delta time เพื่อการเคลื่อนที่ที่สม่ำเสมอ
                    # ถ้าวงกลมออกนอกหน้าจอ ให้ลบออก
                    self.bg_circles.remove(bg_circle)
            
            # 2. สร้างวงกลมฉากหลังใหม่
            if current_time - self.last_bg_circle_spawn_time > self.bg_circle_spawn_interval:
                # สร้างวงกลมใหม่ 1-3 วง
                new_circles = random.randint(1, 3)
                for _ in range(new_circles):
                    self.bg_circles.append(BackgroundCircle(self.WIDTH, self.HEIGHT))
                self.last_bg_circle_spawn_time = current_time
            
            # ตรวจสอบการเพิ่มระดับความยาก (เฉพาะเมื่อเกมยังไม่จบ)
            if not self.game_over and current_time - self.last_difficulty_update > self.difficulty_interval:
                # เพิ่มระดับความยากทุก 20 วินาที
                self.difficulty_level += 1
                self.last_difficulty_update = current_time
                
                # ให้คะแนนโบนัสเมื่อระดับความยากเพิ่มขึ้น (คะแนนโบนัสเพิ่มตามระดับความยาก)
                level_bonus = self.difficulty_level * 100
                self.score += level_bonus
                
                # อัพเดทคะแนนสูงสุดถ้าจำเป็น
                if self.score > self.high_score:
                    self.high_score = self.score
                
                # แสดงระดับความยากใหม่
                print(f"ระดับความยากเพิ่มเป็น: {self.difficulty_level} (จำนวน enemy) - ได้รับโบนัส {level_bonus} คะแนน!")
            
            # ตรวจสอบว่าถึงเวลาสร้าง spam เพิ่มหรือไม่
            # สร้าง spam ใหม่เมื่อ:
            # 1. เวลาผ่านไปตามกำหนด (spawn_interval) หรือ
            # 2. จำนวน spam น้อยกว่าจำนวนตามระดับความยาก
            min_spams = self.difficulty_level  # จำนวนน้อยสุดคือระดับความยากปัจจุบัน
            
            # ตรวจสอบเงื่อนไขการสร้าง spam ใหม่
            spawn_new = False
            
            # ถ้ามี spam น้อยกว่า min_spams หรือถึงเวลาสร้างใหม่ ให้สร้าง spam
            if len(self.spams) < min_spams:
                spawn_new = True
            elif (current_time - self.last_spawn_time > self.spawn_interval):
                spawn_new = True
            
            if spawn_new:
                # สร้าง spam ตามจำนวนของระดับความยากปัจจุบัน
                self.create_spams(self.difficulty_level)
                self.last_spawn_time = current_time
                
                # ปรับความถี่ในการสร้าง spam ตามขนาดจอ (จอใหญ่สร้างถี่ขึ้น)
                base_interval = 2000  # 2 วินาที
                width_factor = self.WIDTH / 1024  # อัตราส่วนความกว้างจอเทียบกับขนาดมาตรฐาน
                self.spawn_interval = int(base_interval / width_factor)
            
            # อัปเดตและวาด spams (สี่เหลี่ยม)
            for spam in self.spams[:]:  # ใช้ copy ของ list เพื่อสามารถลบระหว่างการวนซ้ำได้
                # update() จะส่งค่า True กลับมาถ้าสี่เหลี่ยมออกนอกหน้าจอแล้ว
                # ส่ง dt และความสูงของหน้าจอเพื่อให้การเคลื่อนที่สม่ำเสมอ
                if spam.update(self.dt, self.HEIGHT):
                    # ลบสี่เหลี่ยมที่ออกนอกจอแล้ว และเพิ่มคะแนน (เมื่อหลบผ่านได้)
                    self.spams.remove(spam)
                    
                    # เพิ่มคะแนนเมื่อหลบหลีกศัตรูได้สำเร็จ เฉพาะเมื่อเกมยังไม่จบ
                    if not self.game_over:
                        # คะแนนฐาน 10 คูณด้วยระดับความยาก
                        points = 10 * self.difficulty_level
                        self.score += points
                        
                        # อัพเดทคะแนนสูงสุดถ้าจำเป็น
                        if self.score > self.high_score:
                            self.high_score = self.score
                    continue  # ข้ามไปตัวถัดไป
                
                # วาดสี่เหลี่ยมที่ยังอยู่ในจอ
                spam.draw(processed_frame)
                
                # ตรวจสอบการชนกับวงกลม
                if self.circles and not self.collision_handled and self.check_collision(self.circles[0], spam) and not self.invulnerable:
                    # บันทึกตำแหน่งที่ชน (ก่อนที่จะย้ายยาน)
                    collision_x = self.circles[0].x
                    collision_y = self.circles[0].y
                    
                    # สร้างเอฟเฟกต์การระเบิด (ทำงานโดยไม่สนใจว่ายานจะซ่อนอยู่หรือไม่)
                    self.create_explosion(collision_x, collision_y)
                    
                    # เฉพาะเมื่อยานไม่ได้ซ่อนอยู่แล้ว จึงซ่อนยาน
                    if not self.ship_hidden and not self.game_over:
                        # ลดจำนวนชีวิต
                        self.lives -= 1
                        print(f"เสียชีวิต! เหลือ {self.lives} ชีวิต")
                        
                        # ตรวจสอบว่าหมดชีวิตหรือยัง
                        if self.lives <= 0:
                            self.game_over = True
                            print("เกมจบ! ชีวิตหมด")
                        
                        # ตั้งค่าเวลาเริ่มต้นสำหรับการดีเลย์การเกิดใหม่
                        self.respawn_timer = pygame.time.get_ticks()
                        self.ship_hidden = True
                        
                        # ลบอนุภาคไอพ่นทั้งหมดเมื่อเกิดการชน
                        self.exhaust_particles.clear()
                        
                        # ลดคะแนนเมื่อชนศัตรู (ลด 50 คะแนนแต่ไม่ต่ำกว่า 0)
                        self.score = max(0, self.score - 50)
                    
                    # กำหนดว่าการชนได้รับการจัดการแล้วในเฟรมนี้
                    self.collision_handled = True
                    
                    # และลบ spam นั้นออก
                    self.spams.remove(spam)

                    # เล่นเสียง explosion เมื่อชนกับ spam
                    try:
                        if not hasattr(self, 'explosion_sound'):
                            self.explosion_sound = pygame.mixer.Sound("explosion_01.wav")
                        self.explosion_sound.play()
                    except Exception as e:
                        pass
            
            # Update circles - อัพเดทตำแหน่งตามฟิสิกส์
            # แต่ไม่วาดลงใน processed_frame เพราะเราไม่ได้แสดง processed_frame อีกต่อไป
            # เราจะวาดวงกลมลงใน dark_bg (หน้าจอเกม) โดยตรงแทน
            for circle in self.circles:
                circle.update(self.HEIGHT)  # ส่งความสูงของหน้าจอไปด้วย
                
                # ตรวจสอบการชนขอบหน้าจอ
                if circle.hit_boundary and not self.collision_handled and not self.invulnerable:
                    # บันทึกตำแหน่งที่ชน (ก่อนที่จะย้ายยาน)
                    collision_x = circle.x
                    collision_y = circle.y
                    
                    # สร้างเอฟเฟกต์การระเบิด (ทำงานโดยไม่สนใจว่ายานจะซ่อนอยู่หรือไม่)
                    self.create_explosion(collision_x, collision_y)
                    
                    # เฉพาะเมื่อยานไม่ได้ซ่อนอยู่แล้ว จึงซ่อนยาน
                    if not self.ship_hidden and not self.game_over:
                        # ลดจำนวนชีวิต
                        self.lives -= 1
                        print(f"เสียชีวิต! เหลือ {self.lives} ชีวิต")
                        
                        # ตรวจสอบว่าหมดชีวิตหรือยัง
                        if self.lives <= 0:
                            self.game_over = True
                            print("เกมจบ! ชีวิตหมด")
                            
                        # ตั้งค่าเวลาเริ่มต้นสำหรับการดีเลย์การเกิดใหม่
                        self.respawn_timer = pygame.time.get_ticks()
                        self.ship_hidden = True
                        
                        # ลบอนุภาคไอพ่นทั้งหมดเมื่อเกิดการชน
                        self.exhaust_particles.clear()
                        
                        # ลดคะแนนเมื่อชนขอบ (ลด 30 คะแนนแต่ไม่ต่ำกว่า 0) เฉพาะเมื่อเกมยังไม่จบ
                        if not self.game_over:
                            self.score = max(0, self.score - 30)
                    
                    # กำหนดว่าการชนได้รับการจัดการแล้วในเฟรมนี้
                    self.collision_handled = True
                    
                    # รีเซ็ตตัวแปรการชนขอบ
                    circle.hit_boundary = False
                    
                    # เล่นเสียงเมื่อชน (เหมือนการชน enemy)
                    try:
                        if not hasattr(self, 'explosion_sound'):
                            self.explosion_sound = pygame.mixer.Sound("explosion_01.wav")
                        self.explosion_sound.play()
                    except Exception as e:
                        pass
                        
            # สร้างและอัพเดทอนุภาคไอพ่น
            if self.circles and not self.ship_hidden:
                # สร้างอนุภาคไอพ่นตามช่วงเวลาที่กำหนด (เมื่อยานไม่ได้ซ่อนอยู่)
                if current_time - self.last_exhaust_spawn_time > self.exhaust_spawn_interval:
                    # ตำแหน่งเริ่มต้นของไอพ่นคือด้านหลังของยาน
                    ship = self.circles[0]
                    ship_direction = -90  # ยานหันไปทางซ้าย (-90 องศา)
                    
                    # คำนวณตำแหน่งที่ด้านซ้ายสุดของยาน
                    if hasattr(self, 'ship_image') and self.ship_image:
                        ship_size = self.ship_image.get_width()
                        # ตำแหน่งไอพ่นเริ่มต้นที่ด้านซ้ายสุดของยาน
                        exhaust_x = ship.x - ship_size//2  # จุดซ้ายสุดของยาน
                        exhaust_y = ship.y + random.randint(-3, 3)  # ลดการสุ่มตำแหน่ง Y ให้น้อยลง
                    else:
                        # กรณีไม่มีภาพยาน ให้คำนวณจากรัศมีวงกลม
                        exhaust_x = ship.x - ship.radius  # จุดซ้ายสุดของวงกลม
                        exhaust_y = ship.y + random.randint(-2, 2)  # ลดการสุ่มตำแหน่ง Y ให้น้อยลง
                    
                    # สร้างอนุภาคไอพ่นหลายอัน (เพิ่มจำนวน)
                    num_particles = random.randint(3, 5)  # เพิ่มจำนวนอนุภาคจากเดิม 1-3 เป็น 3-5
                    for _ in range(num_particles):
                        # สุ่มตำแหน่งรอบๆ จุดไอพ่นเล็กน้อย
                        particle_x = exhaust_x + random.randint(-1, 1)
                        particle_y = exhaust_y + random.randint(0, 0)
                        
                        # สร้างอนุภาคไอพ่นใหม่
                        particle = ExhaustParticle(particle_x, particle_y, ship.body.velocity)
                        self.exhaust_particles.append(particle)
                    
                    self.last_exhaust_spawn_time = current_time
                
                # อัพเดทและลบอนุภาคไอพ่นที่หมดอายุ
                for particle in self.exhaust_particles[:]:  # ใช้สำเนาลิสต์เพื่อป้องกันการเปลี่ยนแปลงขณะวนลูป
                    particle.update()
                    if particle.is_dead():
                        self.exhaust_particles.remove(particle)

            # ไม่ต้องวาดข้อความใน processed_frame อีกต่อไป เพราะเราไม่ได้แสดงภาพจากกล้อง
            # แทนที่จะวาดข้อความใน processed_frame ให้วาดใน dark_bg (หน้าจอเกม) ด้วย Pygame โดยตรง
            
            # เตรียมค่าสำหรับการแสดงผลใน dark_bg
            font_scale_large = 0.8 * (self.HEIGHT / 768)
            font_scale = 0.7 * (self.HEIGHT / 768)
            text_thickness = max(1, int(2 * (self.HEIGHT / 768)))
            y_padding = int(30 * (self.HEIGHT / 768))
            x_padding = int(20 * (self.WIDTH / 1024))
            
            # ไม่ต้องวาดข้อความใน processed_frame อีกต่อไป
            # ข้อมูลจากการตรวจจับมือจะถูกนำไปใช้ในการควบคุมเกมเท่านั้น

            # สร้างหน้าจอเกมหลักที่ไม่เกี่ยวข้องกับวิดีโอ
            # เรียกใช้ข้อมูลตำแหน่งมือที่ตรวจจับได้มาใช้ในการควบคุมเกมเท่านั้น
            # ไม่แสดงภาพจากกล้องในหน้าจอเกม
            
            # สร้างพื้นหลักสีเข้มเต็มจอสำหรับเป็นหน้าจอเกม
            dark_bg = pygame.Surface((self.WIDTH, self.HEIGHT))
            dark_bg.fill((13, 14, 50))  # สีเข้ม
            
            # วาดวงกลมสีแดงขนาดเล็กเป็นฉากหลัง
            for bg_circle in self.bg_circles:
                bg_circle.draw(dark_bg)
                
            # วาดอนุภาคการระเบิด (ถ้ามี)
            for particle in self.explosion_particles:
                particle.draw(dark_bg)
            
            # แสดงสถานะการ pitch
            if vetor_hand and vetor_hand.right:
                pitch_status = "DETECTED"
                pitch_color = (0, 255, 0)  # สีเขียว
                
                # หากกำลัง pinch
                if distance < self.button_press_threshold:
                    pitch_status = "PINCH ACTIVE"
                    pitch_color = (255, 255, 0)  # สีเหลือง
                    
                if self.pinch_button_pressed and not getattr(self, 'flap_sound_played', False) and not self.game_over:
                    pitch_status = "FLAPPING"
                    pitch_color = (0, 200, 255)  # สีฟ้า
                    # เล่นเสียงเมื่อ flap (ต้องมีไฟล์เสียง "jump-8-bit.mp3" ในโฟลเดอร์เดียวกับไฟล์นี้)
                    try:
                        if not hasattr(self, 'flap_sound'):
                            self.flap_sound = pygame.mixer.Sound("jump-8-bit.mp3")
                        self.flap_sound.play()
                        self.flap_sound_played = True
                    except Exception as e:
                        pass
                elif not self.pinch_button_pressed:
                    self.flap_sound_played = False
            else:
                pitch_status = "NO HAND"
                pitch_color = (150, 150, 150)  # สีเทา
            
            # กำหนดขนาดตัวอักษรตามขนาดหน้าจอ
            font_size_big = int(72 * (self.HEIGHT / 768))
            font_size_med = int(30 * (self.HEIGHT / 768))
            
            # แสดงเฉพาะสถานะสำคัญที่จำเป็น
            font_big = pygame.font.SysFont(None, font_size_big)
            font_med = pygame.font.SysFont(None, font_size_med)
            
            # แสดงสถานะการ pitch ที่จำเป็น (ภาษาอังกฤษ)
            # แปลงข้อความสถานะเป็นภาษาอังกฤษ
            if pitch_status == "DETECTED":
                eng_pitch_status = "DETECTED"
            elif pitch_status == "PINCH ACTIVE":
                eng_pitch_status = "PINCH ACTIVE"
            elif pitch_status == "FLAPPING":
                eng_pitch_status = "FLAPPING"
            elif pitch_status == "NO HAND":
                eng_pitch_status = "NO HAND"
            else:
                eng_pitch_status = pitch_status
                
            status_text = font_big.render(eng_pitch_status, True, pitch_color)
            dark_bg.blit(status_text, (self.WIDTH//2 - status_text.get_width()//2, self.HEIGHT * 0.06))
            
            # แสดงข้อความเมื่อยานกำลังจะเกิดใหม่ (แบบ loading bar สี่เหลี่ยม)
            if self.ship_hidden:
                # คำนวณเวลาที่เหลือก่อนการเกิดใหม่
                remaining_time = max(0, (self.respawn_delay - (current_time - self.respawn_timer)) / 1000)
                progress_ratio = remaining_time / (self.respawn_delay/1000)  # อัตราส่วนเวลาที่เหลือ (0.0-1.0)
                
                # กำหนดขนาดและตำแหน่งของแถบโหลด
                bar_width = 300  # ความกว้างทั้งหมดของแถบโหลด
                bar_height = 30  # ความสูงของแถบโหลด
                bar_x = self.WIDTH // 2 - bar_width // 2  # ตำแหน่ง x (กึ่งกลางจอ)
                bar_y = self.HEIGHT * 0.13  # ตำแหน่ง y
                
                # คำนวณความยาวของส่วนที่โหลดแล้ว (สีดำ)
                loaded_width = int(bar_width * (1 - progress_ratio))
                
                # วาดพื้นหลังสี่เหลี่ยมสีขาว (ส่วนที่ยังไม่โหลด)
                pygame.draw.rect(dark_bg, (255, 255, 0), (bar_x, bar_y, bar_width, bar_height))
                
                # วาดส่วนที่โหลดแล้วเป็นสีดำ
                pygame.draw.rect(dark_bg, (0, 0, 0), (bar_x, bar_y, loaded_width, bar_height))
                
                # วาดกรอบสี่เหลี่ยมรอบแถบโหลด
                pygame.draw.rect(dark_bg, (0, 0, 0), (bar_x, bar_y, bar_width, bar_height), 2)
                
                # แสดงข้อความเวลาที่เหลือ
                time_text = font_med.render(f"{remaining_time:.1f}s", True, (255, 255, 255))
                text_x = bar_x + bar_width + 10  # ข้อความอยู่ทางขวาของแถบโหลด
                text_y = bar_y + (bar_height - time_text.get_height()) // 2  # จัดให้อยู่กึ่งกลางตามแนวตั้ง
                dark_bg.blit(time_text, (text_x, text_y))
                
                # แสดงข้อความ "Respawning..." ด้านบน
                # respawn_text = font_med.render("Respawning...", True, (255, 255, 0))
                # dark_bg.blit(respawn_text, (self.WIDTH//2 - respawn_text.get_width()//2, bar_y - respawn_text.get_height() - 10))
            
            # แสดงสถานะปุ่มที่จำเป็นสำหรับการควบคุมเกม
            
            # แสดงเฉพาะสถานะการตกที่สำคัญ
            if self.circles:
                # วาดไอพ่นเฉพาะเมื่อยานไม่ได้ซ่อนอยู่และเกมยังไม่จบ
                if not self.ship_hidden and not self.game_over:
                    for particle in self.exhaust_particles:
                        particle.draw(dark_bg)
                
                # วาดยานเฉพาะเมื่อไม่ได้ซ่อนอยู่
                if not self.ship_hidden:
                    # วาดรูปภาพ ship แทนวงกลม
                    if hasattr(self, 'ship_image') and self.ship_image:
                        # คำนวณตำแหน่งสำหรับวางรูปภาพ (ให้จุดศูนย์กลางของภาพอยู่ที่ตำแหน่งของวงกลม)
                        ship_rect = self.ship_image.get_rect()
                        ship_rect.center = (int(self.circles[0].x), int(self.circles[0].y))
                        
                        # กรณีอมตะ - ทำให้ยานกระพริบโดยเปลี่ยนสี
                        if self.invulnerable:
                            # ถ้ากำลังอมตะ สร้างภาพใหม่ที่เปลี่ยนสีตามจังหวะการกระพริบ
                            ship_copy = self.ship_image.copy()
                            
                            if self.ship_visible:
                                # สร้างเอฟเฟกต์แสงสว่าง/เรืองแสง
                                # เพิ่มสีฟ้าหรือขาวให้ภาพเพื่อแสดงว่าอมตะ
                                blue_overlay = pygame.Surface(ship_copy.get_size()).convert_alpha()
                                blue_overlay.fill((50, 150, 255, 100))  # สีฟ้าโปร่งแสง
                                ship_copy.blit(blue_overlay, (0, 0), special_flags=pygame.BLEND_ADD)
                            else:
                                # ทำให้ภาพจางลงในจังหวะกระพริบ
                                ship_copy.set_alpha(150)  # ปรับความโปร่งใสให้จางลง
                            
                            # วาดภาพลงบนพื้นหลัง
                            dark_bg.blit(ship_copy, ship_rect.topleft)
                        else:
                            # ไม่อมตะ ใช้ภาพปกติ
                            dark_bg.blit(self.ship_image, ship_rect.topleft)
                    else:
                        # กรณีไม่มีรูปภาพ ให้วาดวงกลมแทน (ใช้ anti-aliased circle สำหรับความลื่นไหล)
                        circle_radius = int(self.circles[0].radius * (self.HEIGHT / 720))
                        pygame.gfxdraw.aacircle(
                            dark_bg,
                            int(self.circles[0].x),
                            int(self.circles[0].y),
                            circle_radius,
                            (255, 100, 100)  # สีแดงอ่อน
                        )
                        pygame.gfxdraw.filled_circle(
                            dark_bg,
                            int(self.circles[0].x),
                            int(self.circles[0].y),
                            circle_radius,
                        (255, 100, 100)  # สีแดงอ่อน
                    )
                
                # วาด spams (ศัตรู) บนพื้นหลังใหม่
                for spam in self.spams:
                    # ถ้ามีการโหลดรูปภาพ enemy ให้ใช้รูปแทน
                    if hasattr(self, 'enemy_image') and self.enemy_image:
                        # วาดรูปภาพ enemy
                        enemy_rect = self.enemy_image.get_rect()
                        enemy_rect.center = (int(spam.x + spam.width/2), int(spam.y + spam.height/2))
                        dark_bg.blit(self.enemy_image, enemy_rect)
                    else:
                        # ถ้าไม่มีรูปภาพ ให้วาดสี่เหลี่ยมแทน
                        rect = pygame.Rect(int(spam.x), int(spam.y), spam.width, spam.height)
                        pygame.draw.rect(dark_bg, spam.color, rect, 0, border_radius=int(4 * (self.HEIGHT / 720)))
            
            # พื้นหลังเป็นหน้าจอเกมหลัก มีขนาดเท่ากับหน้าจอจริง
            # วาดพื้นหลังลงบนหน้าจอโดยตรง เต็มพื้นที่
            self.screen.blit(dark_bg, (0, 0))

            # Draw only essential text instructions and back button
            font_size = int(28 * (self.HEIGHT / 720))  # ปรับขนาดตัวอักษรตามขนาดจอ HD
            font = pygame.font.SysFont(None, max(font_size, 24))  # กำหนดขนาดตัวอักษรขั้นต่ำ
            
            # สร้างปุ่ม Back
            back_btn_width, back_btn_height = 100, 40
            back_btn_rect = pygame.Rect(self.WIDTH - 120 , 20, back_btn_width, back_btn_height)
            button_color = (100, 100, 200)  # สีปุ่มมาตรฐาน
            
            # วาดปุ่ม Back
            pygame.draw.rect(self.screen, button_color, back_btn_rect)
            pygame.draw.rect(self.screen, self.WHITE, back_btn_rect, 2)  # ขอบสีขาว
            
            # ข้อความบนปุ่ม Back
            back_text = font.render("Back", True, self.WHITE)
            back_text_rect = back_text.get_rect(center=back_btn_rect.center)
            self.screen.blit(back_text, back_text_rect)
            
            # เก็บตำแหน่งของปุ่ม Back ไว้ตรวจสอบการคลิก
            self.back_button = back_btn_rect
            
            # ข้อความ ESC
            exit_text = font.render("Press ESC to exit", True, self.WHITE)
            self.screen.blit(exit_text, (20, 20))
            
            # แสดงระดับความยาก
            # เวลาที่เล่นเป็นวินาที (หยุดเมื่อเกมจบ)
            if self.game_over:
                # เมื่อเกมจบ ใช้เวลาตอนที่เกมจบ (ไม่เพิ่มขึ้นอีก)
                game_time = (self.last_time_before_game_over - self.game_start_time) // 1000
            else:
                # ยังเล่นอยู่ ใช้เวลาปัจจุบัน
                game_time = (current_time - self.game_start_time) // 1000
                # เก็บเวลาปัจจุบันไว้ใช้เมื่อเกมจบ
                self.last_time_before_game_over = current_time
                
            level_text = font.render(f"Level: {self.difficulty_level} | Time: {game_time} s", True, 
                                    (255, 255, 0) if self.difficulty_level > 3 else self.WHITE)
            self.screen.blit(level_text, (20, 60))
            
            # แสดงคะแนน
            score_text = font.render(f"Score: {self.score}", True, self.GREEN)
            self.screen.blit(score_text, (20, 140))
            
            # แสดงคะแนนสูงสุด
            highscore_text = font.render(f"High Score: {self.high_score}", True, (255, 215, 0))  # Gold color
            self.screen.blit(highscore_text, (20, 100))
            
            
            # แสดงจำนวนชีวิตที่เหลือ
            lives_color = (255, 0, 0) if self.lives == 1 else (255, 165, 0) if self.lives == 2 else self.GREEN
            lives_text = font.render(f"Lives: {self.lives}", True, lives_color)
            self.screen.blit(lives_text, (20, 180))
            
            # ตัวแปรเก็บสถานะการแสดงตารางคะแนน (เพื่อแสดงผลภายหลัง)
            show_scores_table = self.show_high_scores and self.scores_list
                

                
                # กำหนดขนาดตาราง (ไม่เกินขอบหน้าต่าง 10%)
            # แสดงข้อความเมื่อเกมจบ
            if self.game_over:
                # สร้างแบบอักษรขนาดใหญ่สำหรับข้อความเกมจบ
                gameover_font = pygame.font.SysFont(None, int(72 * (self.HEIGHT / 720)))
                gameover_text = gameover_font.render("GAME OVER", True, (255, 0, 0))
                # วางข้อความตรงกลางจอ
                text_rect = gameover_text.get_rect(center=(self.WIDTH/2, self.HEIGHT/2 - 120))
                self.screen.blit(gameover_text, text_rect)
                
                # แสดงคะแนนสุดท้าย
                final_score = font.render(f"Final Score: {self.score}", True, self.WHITE)
                score_rect = final_score.get_rect(center=(self.WIDTH/2, self.HEIGHT/2 - 60))
                self.screen.blit(final_score, score_rect)
                
                # สร้างกล่องป้อนชื่อ
                name_prompt = font.render("Enter your name:", True, self.WHITE)
                name_prompt_rect = name_prompt.get_rect(center=(self.WIDTH/2, self.HEIGHT/2))
                self.screen.blit(name_prompt, name_prompt_rect)
                
                # สร้างช่องกรอกข้อความ
                input_width, input_height = 300, 40
                input_rect = pygame.Rect(0, 0, input_width, input_height)
                input_rect.center = (self.WIDTH/2, self.HEIGHT/2 + 40)
                
                # สีกรอบของช่องกรอกข้อความขึ้นอยู่กับสถานะ active
                input_border_color = self.LIGHT_BLUE if self.input_active else self.WHITE
                pygame.draw.rect(self.screen, self.BLACK, input_rect)
                pygame.draw.rect(self.screen, input_border_color, input_rect, 2)
                
                # แสดงชื่อผู้เล่นในช่องกรอกข้อความ
                name_text = font.render(self.player_name, True, self.WHITE)
                # จำกัดพื้นที่แสดงข้อความให้อยู่ในช่องกรอก
                name_rect = name_text.get_rect(midleft=(input_rect.left + 10, input_rect.centery))
                self.screen.blit(name_text, name_rect)
                
                # เพิ่มเครื่องหมาย | กระพริบเมื่อกล่องข้อความ active
                if self.input_active and (pygame.time.get_ticks() // 500) % 2 == 0:
                    cursor_x = name_rect.right + 2
                    cursor_y1 = input_rect.centery - 15
                    cursor_y2 = input_rect.centery + 15
                    pygame.draw.line(self.screen, self.WHITE, (cursor_x, cursor_y1), (cursor_x, cursor_y2), 2)
                
                    # สร้างปุ่ม Save ถ้ายังไม่ได้บันทึก
                if not self.saved:
                    save_button_width, save_button_height = 150, 40
                    save_button_rect = pygame.Rect(0, 0, save_button_width, save_button_height)
                    save_button_rect.center = (self.WIDTH/2 - 90, self.HEIGHT/2 + 100)
                    
                    # วาดพื้นหลังของปุ่ม
                    pygame.draw.rect(self.screen, button_color, save_button_rect)
                    pygame.draw.rect(self.screen, self.WHITE, save_button_rect, 2)                    # ข้อความบนปุ่ม Save
                    save_text = font.render("SAVE", True, self.WHITE)
                    save_rect = save_text.get_rect(center=save_button_rect.center)
                    self.screen.blit(save_text, save_rect)
                    
                    # เก็บตำแหน่งของปุ่ม Save
                    self.save_button = save_button_rect
                
                # สร้างปุ่ม Restart
                button_width, button_height = 150, 40
                button_rect = pygame.Rect(0, 0, button_width, button_height)
                button_rect.center = (self.WIDTH/2 + 90, self.HEIGHT/2 + 100)
                
                # วาดพื้นหลังของปุ่ม
                pygame.draw.rect(self.screen, button_color, button_rect)  # ใช้สีปุ่มมาตรฐาน
                pygame.draw.rect(self.screen, self.WHITE, button_rect, 2)  # กรอบสีขาว
                
                # ข้อความบนปุ่ม
                restart_text = font.render("RESTART", True, self.WHITE)
                restart_rect = restart_text.get_rect(center=button_rect.center)
                self.screen.blit(restart_text, restart_rect)
                
                # เก็บตำแหน่งของปุ่มเพื่อใช้ในการตรวจสอบการคลิก
                self.restart_button = button_rect
                
                # เก็บตำแหน่งของช่องกรอกข้อความ
                self.input_box = input_rect

            # คำนวณ delta time ใหม่สำหรับเฟรมถัดไป (ก่อนการ flip เพื่อความแม่นยำ)
            now = pygame.time.get_ticks()
            self.dt = (now - self.last_time) / 1000.0  # แปลงเป็นวินาที
            self.last_time = now
            
            # แสดงตารางคะแนนสูงสุดเมื่อ show_high_scores เป็น True (วาดหลังสุดเพื่อให้อยู่บน layer บนสุด)
            if show_scores_table:
                # สร้างพื้นหลังกึ่งโปร่งใสสำหรับตารางคะแนน (ทั้งหน้าจอ)
                overlay = pygame.Surface((self.WIDTH, self.HEIGHT), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 180))  # สีดำโปร่งใสเพิ่มขึ้น 70%
                self.screen.blit(overlay, (0, 0))
                
                # คำนวณขนาดสูงสุดของตารางไม่เกิน 90% ของความสูงหน้าต่าง
                max_table_height = int(self.HEIGHT * 0.9)
                # คำนวณความสูงของตารางตามจำนวนแถว
                # 80 pixels สำหรับส่วนหัว + 30 pixels ต่อแถว + 30 pixels สำหรับส่วนล่าง
                content_height = 110 + len(self.scores_list) * 30
                
                # กำหนดขนาดตาราง (ไม่เกินขอบหน้าต่าง 10%)
                table_width = min(600, int(self.WIDTH * 0.9))
                table_height = min(content_height, max_table_height)
                table_rect = pygame.Rect(0, 0, table_width, table_height)
                table_rect.center = (self.WIDTH // 2, self.HEIGHT // 2)
                
                # วาดพื้นหลังตาราง
                pygame.draw.rect(self.screen, (30, 30, 50), table_rect)
                pygame.draw.rect(self.screen, (100, 100, 255), table_rect, 3)
                
                # หัวข้อตาราง
                title_font = pygame.font.SysFont(None, int(36 * (self.HEIGHT / 720)))
                title = title_font.render("HIGH SCORES", True, (255, 255, 0))
                title_rect = title.get_rect(center=(table_rect.centerx, table_rect.top + 25))
                self.screen.blit(title, title_rect)
                
                # คอลัมน์หัวตาราง
                header_font = pygame.font.SysFont(None, int(28 * (self.HEIGHT / 720)))
                headers = ["Rank", "Name", "Score", "Level", "Time"]
                header_widths = [0.1, 0.35, 0.25, 0.15, 0.15]  # สัดส่วนความกว้าง
                
                # กำหนดความสูงของส่วนต่างๆ ในตาราง
                title_height = 50  # ความสูงส่วนหัวตาราง
                header_height = 40  # ความสูงแถวหัวคอลัมน์
                row_height = 30     # ความสูงแต่ละแถวของข้อมูล
                footer_height = 30  # ความสูงส่วนท้ายตาราง
                
                # คำนวณพื้นที่ที่ใช้แสดงเนื้อหา
                content_top = table_rect.top + title_height + header_height
                content_bottom = table_rect.bottom - footer_height
                self.visible_content_height = content_bottom - content_top
                
                # คำนวณความสูงทั้งหมดของเนื้อหา
                self.content_height = len(self.scores_list) * row_height
                
                # สร้าง surface สำหรับเนื้อหาที่มีขนาดตามเนื้อหาจริงทั้งหมด
                scrollable_width = table_width - self.scroll_bar_width
                content_surface = pygame.Surface((scrollable_width, self.content_height), pygame.SRCALPHA)
                content_surface.fill((0, 0, 0, 0))  # โปร่งใส
                
                # กำหนดพื้นที่ที่สามารถเลื่อนได้
                content_rect = pygame.Rect(table_rect.left, content_top, scrollable_width, self.visible_content_height)
                self.table_content_rect = content_rect  # เก็บไว้ใช้ในการตรวจสอบการคลิก
                
                # กำหนดแนวเส้นแบ่งส่วนหัวตาราง
                header_y = table_rect.top + title_height
                
                # วาดเส้นแบ่งส่วนหัวตาราง
                pygame.draw.line(self.screen, (100, 100, 255), 
                               (table_rect.left, header_y),
                               (table_rect.right, header_y), 2)
                
                # แสดงหัวตาราง
                for i, header in enumerate(headers):
                    # คำนวณตำแหน่ง x ตามสัดส่วน
                    col_width = int(scrollable_width * header_widths[i])
                    start_x = table_rect.left + sum(int(scrollable_width * w) for w in header_widths[:i])
                    
                    header_text = header_font.render(header, True, (200, 200, 255))
                    if header == "Rank" or header == "Level" or header == "Time":
                        # จัดกลาง
                        header_rect = header_text.get_rect(
                            center=(start_x + col_width // 2, header_y + header_height // 2)
                        )
                    elif header == "Name":
                        # จัดชิดซ้าย
                        header_rect = header_text.get_rect(
                            midleft=(start_x + 10, header_y + header_height // 2)
                        )
                    else:  # Score
                        # จัดชิดขวา
                        header_rect = header_text.get_rect(
                            midright=(start_x + col_width - 10, header_y + header_height // 2)
                        )
                    
                    self.screen.blit(header_text, header_rect)
                
                # วาดเส้นแบ่งใต้หัวตาราง
                pygame.draw.line(self.screen, (100, 100, 255), 
                               (table_rect.left, content_top),
                               (table_rect.right, content_top), 2)
                
                # วาดข้อมูลในตารางที่สามารถเลื่อนได้
                row_font = pygame.font.SysFont(None, int(24 * (self.HEIGHT / 720)))
                
                # วนลูปสร้างเนื้อหาทั้งหมดใน content_surface
                for i, score_data in enumerate(self.scores_list[:self.max_scores_display]):
                    row_y = i * row_height  # ตำแหน่ง y ใน content_surface
                    
                    # แสดงลำดับ (Rank)
                    rank_text = row_font.render(f"{i+1}", True, self.WHITE)
                    col_width = int(scrollable_width * header_widths[0])
                    start_x = 0  # เริ่มจาก 0 เพราะอยู่ใน surface ใหม่
                    rank_rect = rank_text.get_rect(center=(start_x + col_width // 2, row_y + row_height // 2))
                    content_surface.blit(rank_text, rank_rect)
                    
                    # แสดงชื่อ (Name)
                    name_text = row_font.render(score_data["name"], True, self.WHITE)
                    col_width = int(scrollable_width * header_widths[1])
                    start_x = int(scrollable_width * header_widths[0])
                    name_rect = name_text.get_rect(midleft=(start_x + 10, row_y + row_height // 2))
                    content_surface.blit(name_text, name_rect)
                    
                    # แสดงคะแนน (Score)
                    score_text = row_font.render(f"{score_data['score']:,}", True, self.WHITE)
                    col_width = int(scrollable_width * header_widths[2])
                    start_x = sum(int(scrollable_width * w) for w in header_widths[:2])
                    score_rect = score_text.get_rect(midright=(start_x + col_width - 10, row_y + row_height // 2))
                    content_surface.blit(score_text, score_rect)
                    
                    # แสดงระดับ (Level)
                    level_text = row_font.render(f"{score_data['level']}", True, self.WHITE)
                    col_width = int(scrollable_width * header_widths[3])
                    start_x = sum(int(scrollable_width * w) for w in header_widths[:3])
                    level_rect = level_text.get_rect(center=(start_x + col_width // 2, row_y + row_height // 2))
                    content_surface.blit(level_text, level_rect)
                    
                    # แสดงเวลา (Time)
                    time_text = row_font.render(f"{score_data['time']} s", True, self.WHITE)
                    col_width = int(scrollable_width * header_widths[4])
                    start_x = sum(int(scrollable_width * w) for w in header_widths[:4])
                    time_rect = time_text.get_rect(center=(start_x + col_width // 2, row_y + row_height // 2))
                    content_surface.blit(time_text, time_rect)
                
                # กำหนดกรอบตัด (clipping) เพื่อให้แสดงเฉพาะส่วนที่อยู่ในพื้นที่เนื้อหา
                original_clip = self.screen.get_clip()
                self.screen.set_clip(content_rect)
                
                # แสดง content_surface โดยคำนึงถึงตำแหน่งการเลื่อน
                self.screen.blit(content_surface, (content_rect.left, content_rect.top - self.scroll_y))
                
                # คืนค่ากรอบตัดเดิม
                self.screen.set_clip(original_clip)
                
                # สร้างแถบเลื่อนหากเนื้อหาสูงเกินพื้นที่แสดงผล
                if self.content_height > self.visible_content_height:
                    # พื้นที่แถบเลื่อน
                    scroll_bar_x = table_rect.right - self.scroll_bar_width
                    scroll_bar_rect = pygame.Rect(scroll_bar_x, content_top, self.scroll_bar_width, self.visible_content_height)
                    self.scroll_bar_rect = scroll_bar_rect
                    
                    # วาดพื้นหลังแถบเลื่อน
                    pygame.draw.rect(self.screen, (50, 50, 70), scroll_bar_rect)
                    
                    # คำนวณขนาดและตำแหน่งตัวเลื่อน
                    thumb_height = max(30, int(self.visible_content_height * self.visible_content_height / self.content_height))
                    thumb_top = content_top + int((self.visible_content_height - thumb_height) * self.scroll_y / max(1, self.content_height - self.visible_content_height))
                    thumb_rect = pygame.Rect(scroll_bar_x, thumb_top, self.scroll_bar_width, thumb_height)
                    
                    # วาดตัวเลื่อน
                    pygame.draw.rect(self.screen, (120, 120, 200), thumb_rect)
                    pygame.draw.rect(self.screen, (160, 160, 255), thumb_rect, 1)
                    
                    # สร้างปุ่มเลื่อนขึ้น
                    up_button_size = self.scroll_bar_width
                    up_button_rect = pygame.Rect(scroll_bar_x, content_top - up_button_size, up_button_size, up_button_size)
                    self.scroll_up_button = up_button_rect
                    pygame.draw.rect(self.screen, (70, 70, 100), up_button_rect)
                    
                    # วาดลูกศรขึ้น
                    arrow_points = [
                        (scroll_bar_x + up_button_size // 2, content_top - up_button_size // 4),
                        (scroll_bar_x + up_button_size // 4, content_top - up_button_size // 4 * 3),
                        (scroll_bar_x + up_button_size // 4 * 3, content_top - up_button_size // 4 * 3)
                    ]
                    pygame.draw.polygon(self.screen, (200, 200, 255), arrow_points)
                    
                    # สร้างปุ่มเลื่อนลง
                    down_button_rect = pygame.Rect(scroll_bar_x, content_bottom, up_button_size, up_button_size)
                    self.scroll_down_button = down_button_rect
                    pygame.draw.rect(self.screen, (70, 70, 100), down_button_rect)
                    
                    # วาดลูกศรลง
                    arrow_points = [
                        (scroll_bar_x + up_button_size // 2, content_bottom + up_button_size // 4 * 3),
                        (scroll_bar_x + up_button_size // 4, content_bottom + up_button_size // 4),
                        (scroll_bar_x + up_button_size // 4 * 3, content_bottom + up_button_size // 4)
                    ]
                    pygame.draw.polygon(self.screen, (200, 200, 255), arrow_points)
                
                # วาดปุ่มปิดที่มุมขวาบน
                close_btn_size = 24
                close_btn_rect = pygame.Rect(table_rect.right - close_btn_size - 5, table_rect.top + 5, close_btn_size, close_btn_size)
                pygame.draw.rect(self.screen, (150, 50, 50), close_btn_rect)
                pygame.draw.rect(self.screen, (200, 100, 100), close_btn_rect, 2)
                
                # วาดเครื่องหมาย X
                line_color = (255, 255, 255)
                margin = 6
                pygame.draw.line(self.screen, line_color, 
                               (close_btn_rect.left + margin, close_btn_rect.top + margin),
                               (close_btn_rect.right - margin, close_btn_rect.bottom - margin), 2)
                pygame.draw.line(self.screen, line_color, 
                               (close_btn_rect.right - margin, close_btn_rect.top + margin),
                               (close_btn_rect.left + margin, close_btn_rect.bottom - margin), 2)
                self.close_button = close_btn_rect
                
                # แสดงข้อความที่ส่วนล่างของตาราง
                help_text = row_font.render("Use mouse wheel or arrows to scroll", True, (180, 180, 200))
                help_rect = help_text.get_rect(center=(table_rect.centerx, table_rect.bottom - 15))
                self.screen.blit(help_text, help_rect)
            
            # Update display
            pygame.display.flip()
            
            # จำกัด FPS ให้สม่ำเสมอ
            self.clock.tick(self.fps)

        # Clean up
        self.camera.release()
        # หยุดเพลง background ก่อนออกจากเกม
        try:
            pygame.mixer.music.stop()
        except:
            pass
        pygame.quit()
    
    def load_high_score(self):
        """โหลดคะแนนสูงสุดและรายการคะแนนทั้งหมดจากไฟล์ JSON"""
        try:
            self.scores_list = []  # เริ่มต้นด้วยรายการว่าง
            if os.path.exists(self.score_file):
                with open(self.score_file, 'r', encoding='utf-8') as file:
                    scores = json.load(file)
                    if scores:
                        # เรียงคะแนนจากมากไปน้อย
                        self.scores_list = sorted(scores, key=lambda x: x["score"], reverse=True)
                        # หาคะแนนสูงสุด
                        self.high_score = self.scores_list[0]["score"]
                        print(f"โหลดคะแนนสูงสุด: {self.high_score}")
                        print(f"โหลดรายการคะแนน {len(self.scores_list)} รายการ")
        except Exception as e:
            print(f"ไม่สามารถโหลดไฟล์คะแนนได้: {e}")
            self.high_score = 0
            self.scores_list = []
    
    def save_score(self):
        """บันทึกคะแนนผู้เล่นลงในไฟล์ JSON"""
        if not self.player_name.strip():
            return False  # ไม่บันทึกถ้าชื่อว่าง
        
        try:
            # โหลดคะแนนที่มีอยู่ หรือสร้างรายการใหม่
            scores = []
            if os.path.exists(self.score_file):
                try:
                    with open(self.score_file, 'r', encoding='utf-8') as file:
                        scores = json.load(file)
                except:
                    scores = []
            
            # เพิ่มคะแนนใหม่
            new_score = {
                "name": self.player_name,
                "score": self.score,
                "level": self.difficulty_level,
                "time": (self.last_time_before_game_over - self.game_start_time) // 1000
            }
            scores.append(new_score)
            
            # จัดเรียงคะแนนจากมากไปน้อย
            scores.sort(key=lambda x: x["score"], reverse=True)
            
            # บันทึกลงไฟล์
            with open(self.score_file, 'w', encoding='utf-8') as file:
                json.dump(scores, file, ensure_ascii=False, indent=2)
            
            # อัพเดทรายการคะแนนในเกม
            self.scores_list = scores
            # อัพเดทคะแนนสูงสุด
            if scores:
                self.high_score = scores[0]["score"]
            
            print(f"บันทึกคะแนน: {self.player_name} - {self.score} คะแนน")
            return True
        except Exception as e:
            print(f"ไม่สามารถบันทึกคะแนนได้: {e}")
            return False


# ---------------------
class HighScoreScreen:
    def __init__(self, width, height, score_file="game_scores.json", font_color=(255, 255, 255)):
        self.width = width
        self.height = height
        self.score_file = score_file
        self.font_color = font_color
        self.bg_color = (10, 10, 40) # สีเดียวกับ MainMenu
        self.title_font = pygame.font.SysFont(None, int(60 * (height / 720)))
        self.row_font = pygame.font.SysFont(None, int(32 * (height / 720)))
        self.scores = []
        self.max_display = 20
        self.scroll_y = 0
        self.row_height = 40
        self.scroll_bar_width = 20
        self.scroll_speed = 30  # เพิ่มความเร็วในการเลื่อน
        self.dragging_scroll = False  # สถานะการลากแถบเลื่อน
        self.last_mouse_y = 0  # ตำแหน่ง y ล่าสุดของเมาส์
        # เพิ่ม particles สำหรับ background
        self.bg_particles = [BackgroundParticle(width, height) for _ in range(50)]
        self.load_scores()
        
        # คำนวณขนาดและตำแหน่งของตาราง
        self.table_width = min(600, int(self.width * 0.8))
        title_height = 50
        header_height = 40
        footer_height = 30
        self.content_top = title_height + header_height
        self.content_bottom = self.height - footer_height - 60  # ลบ 60 สำหรับปุ่ม back
        self.visible_content_height = self.content_bottom - self.content_top

    def load_scores(self):
        self.scores = []
        if os.path.exists(self.score_file):
            try:
                with open(self.score_file, 'r', encoding='utf-8') as f:
                    scores = json.load(f)
                    self.scores = sorted(scores, key=lambda x: x["score"], reverse=True)
            except Exception:
                self.scores = []

    def draw(self, surface):
        # วาดพื้นหลังหลัก
        surface.fill(self.bg_color)
        
        # วาด particles ในพื้นหลัง
        for particle in self.bg_particles:
            particle.update()
            particle.draw(surface)
        
        # สร้างพื้นหลังกึ่งโปร่งใส
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 0))
        surface.blit(overlay, (0, 0))
        
        # วาดหัวข้อ HIGH SCORES ที่ margin-top = 60
        title_surf = self.title_font.render("HIGH SCORES", True, (255, 255, 0))
        title_rect = title_surf.get_rect(center=(self.width // 2, 60))
        surface.blit(title_surf, title_rect)
        
        # สร้างกรอบตาราง ห่างจาก HIGH SCORES 40px
        table_rect = pygame.Rect(0, title_rect.bottom + 20, self.table_width, self.height - 160)
        table_rect.centerx = self.width // 2

        # วาดพื้นหลังตาราง
        pygame.draw.rect(surface, (30, 30, 50), table_rect)
        pygame.draw.rect(surface, (100, 100, 255), table_rect, 3)
        
        # กำหนดคอลัมน์
        headers = ["Rank", "Name", "Score", "Level", "Time"]
        header_widths = [0.1, 0.35, 0.25, 0.15, 0.15]
        scrollable_width = self.table_width - self.scroll_bar_width
        
        # วาดหัวคอลัมน์
        x = table_rect.left + 20
        y = table_rect.top + 40
        for i, header in enumerate(headers):
            col_width = int(scrollable_width * header_widths[i])
            header_text = self.row_font.render(header, True, (200, 200, 255))
            if header in ["Rank", "Level", "Time"]:
                header_rect = header_text.get_rect(center=(x + col_width // 2, y))
            elif header == "Name":
                header_rect = header_text.get_rect(midleft=(x + 10, y))
            else:
                header_rect = header_text.get_rect(midright=(x + col_width - 10, y))
            surface.blit(header_text, header_rect)
            x += col_width
            
        # วาดเส้นคั่นใต้หัวคอลัมน์
        pygame.draw.line(surface, (100, 100, 255), (table_rect.left, y + 30), (table_rect.right , y + 30), 2)
        
        # คำนวณพื้นที่แสดงเนื้อหา
        content_rect = pygame.Rect(table_rect.left, y + 30,
                                 scrollable_width, table_rect.bottom - y - 60)
        
        # กำหนดพื้นที่สำหรับเนื้อหาและแถบเลื่อน
        content_width = table_rect.width - self.scroll_bar_width
        self.content_height = content_rect.height
        self.scroll_bar_area = pygame.Rect(
            content_rect.right - self.scroll_bar_width,
            content_rect.top,
            self.scroll_bar_width,
            content_rect.height
        )
        
        # คำนวณขนาดของ thumb (ตัวเลื่อน)
        content_height = len(self.scores) * self.row_height
        if content_height > self.content_height:
            thumb_height = max(30, int(self.content_height ** 2 / content_height))
            thumb_pos = int(self.scroll_y * (self.content_height - thumb_height) / 
                          (content_height - self.content_height))
            
            # วาดพื้นหลังของแถบเลื่อน
            pygame.draw.rect(surface, (50, 50, 70), self.scroll_bar_area)
            
            # วาดปุ่มเลื่อนขึ้น
            self.scroll_up_button = pygame.Rect(
                self.scroll_bar_area.x, 
                content_rect.top - 20,
                self.scroll_bar_width, 20
            )
            pygame.draw.rect(surface, (70, 70, 100), self.scroll_up_button)
            pygame.draw.polygon(surface, (200, 200, 255), [
                (self.scroll_bar_area.centerx, self.scroll_up_button.top + 5),
                (self.scroll_bar_area.left + 5, self.scroll_up_button.bottom - 5),
                (self.scroll_bar_area.right - 5, self.scroll_up_button.bottom - 5)
            ])
            
            # วาดปุ่มเลื่อนลง
            self.scroll_down_button = pygame.Rect(
                self.scroll_bar_area.x,
                content_rect.bottom,
                self.scroll_bar_width, 20
            )
            pygame.draw.rect(surface, (70, 70, 100), self.scroll_down_button)
            pygame.draw.polygon(surface, (200, 200, 255), [
                (self.scroll_bar_area.centerx, self.scroll_down_button.bottom - 5),
                (self.scroll_bar_area.left + 5, self.scroll_down_button.top + 5),
                (self.scroll_bar_area.right - 5, self.scroll_down_button.top + 5)
            ])
            
            # วาด thumb
            thumb_rect = pygame.Rect(
                self.scroll_bar_area.x,
                self.scroll_bar_area.y + thumb_pos,
                self.scroll_bar_width,
                thumb_height
            )
            pygame.draw.rect(surface, (120, 120, 200), thumb_rect)
            pygame.draw.rect(surface, (160, 160, 255), thumb_rect, 1)

        # ตัดส่วนที่เกินขอบเขต
        surface.set_clip(content_rect)
        
        # แสดงข้อมูล
        y = content_rect.top - self.scroll_y
        for idx, score in enumerate(self.scores):
            if y + self.row_height < content_rect.top:
                y += self.row_height
                continue
            if y > content_rect.bottom:
                break
                
            x = content_rect.left
            row = [
                str(idx + 1),
                score.get("name", ""),
                str(score.get("score", "")),
                str(score.get("level", "")),
                f"{score.get('time', 0)} s"
            ]
            
            for i, val in enumerate(row):
                col_width = int(scrollable_width * header_widths[i])
                text = self.row_font.render(val, True, self.font_color)
                if i in [0, 3, 4]:  # Rank, Level, Time
                    text_rect = text.get_rect(center=(x + col_width // 2, y + self.row_height // 2))
                elif i == 1:  # Name
                    text_rect = text.get_rect(midleft=(x + 10, y + self.row_height // 2))
                else:  # Score
                    text_rect = text.get_rect(midright=(x + col_width - 10, y + self.row_height // 2))
                surface.blit(text, text_rect)
                x += col_width
            y += self.row_height
        
        surface.set_clip(None)
        
        # วาดแถบเลื่อน
        if len(self.scores) * self.row_height > content_rect.height:
            scroll_bar_rect = pygame.Rect(content_rect.right, content_rect.top,
                                        self.scroll_bar_width, content_rect.height)
            pygame.draw.rect(surface, (50, 50, 70), scroll_bar_rect)
            
            # คำนวณขนาดตัวเลื่อน
            scroll_height = max(30, int(content_rect.height * content_rect.height /
                                      (len(self.scores) * self.row_height)))
            # คำนวณค่า max_scroll
            max_scroll = max(1, len(self.scores) * self.row_height - content_rect.height)
            scroll_pos = int(self.scroll_y * (content_rect.height - scroll_height) /
                           max_scroll)
            thumb_rect = pygame.Rect(scroll_bar_rect.x, content_rect.top + scroll_pos,
                                   self.scroll_bar_width, scroll_height)
            pygame.draw.rect(surface, (120, 120, 200), thumb_rect)
            pygame.draw.rect(surface, (160, 160, 255), thumb_rect, 1)
        
        # วาดปุ่ม Back
        btn_font = pygame.font.SysFont(None, int(36 * (self.height / 720)))
        btn_text = btn_font.render("BACK", True, (255, 255, 255))
        btn_rect = btn_text.get_rect(center=(self.width // 2, self.height - 40))
        pygame.draw.rect(surface, (80, 80, 120), btn_rect.inflate(40, 20))
        pygame.draw.rect(surface, (255, 255, 255), btn_rect.inflate(40, 20), 2)
        surface.blit(btn_text, btn_rect)
        self.back_btn_rect = btn_rect.inflate(40, 20)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                return True
            elif event.key == pygame.K_UP:
                self.scroll_y = max(0, self.scroll_y - self.scroll_speed)
            elif event.key == pygame.K_DOWN:
                max_scroll = max(0, len(self.scores) * self.row_height - self.content_height)
                self.scroll_y = min(max_scroll, self.scroll_y + self.scroll_speed)
                
        elif event.type == pygame.MOUSEBUTTONDOWN:
            mouse_pos = pygame.mouse.get_pos()
            if hasattr(self, "back_btn_rect") and self.back_btn_rect.collidepoint(mouse_pos):
                game = MainMenu(1920, 1080)
                game.run()
            elif hasattr(self, "scroll_bar_area") and self.scroll_bar_area.collidepoint(mouse_pos):
                # เริ่มการลากแถบเลื่อน
                self.dragging_scroll = True
                self.last_mouse_y = mouse_pos[1]
            elif hasattr(self, "scroll_up_button") and self.scroll_up_button.collidepoint(mouse_pos):
                self.scroll_y = max(0, self.scroll_y - self.scroll_speed)
            elif hasattr(self, "scroll_down_button") and self.scroll_down_button.collidepoint(mouse_pos):
                max_scroll = max(0, len(self.scores) * self.row_height - self.content_height)
                self.scroll_y = min(max_scroll, self.scroll_y + self.scroll_speed)
                
        elif event.type == pygame.MOUSEBUTTONUP:
            self.dragging_scroll = False
            
        elif event.type == pygame.MOUSEMOTION:
            if self.dragging_scroll:
                mouse_pos = pygame.mouse.get_pos()
                delta_y = mouse_pos[1] - self.last_mouse_y
                self.last_mouse_y = mouse_pos[1]
                
                # คำนวณการเลื่อนตามสัดส่วนของความสูงทั้งหมด
                scroll_ratio = self.content_height / self.scroll_bar_area.height
                self.scroll_y += delta_y * scroll_ratio
                
                # จำกัดการเลื่อน
                max_scroll = max(0, len(self.scores) * self.row_height - self.content_height)
                self.scroll_y = max(0, min(self.scroll_y, max_scroll))
                
        elif event.type == pygame.MOUSEWHEEL:
            # คำนวณระยะการเลื่อนสูงสุดที่เป็นไปได้
            max_scroll = max(0, len(self.scores) * self.row_height - self.content_height)
            # ปรับค่า scroll_y และจำกัดไม่ให้เกินขอบเขต
            self.scroll_y = max(0, min(
                max_scroll,
                self.scroll_y - event.y * self.scroll_speed
            ))
        return False

    def run(self):
        screen = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE)
        pygame.display.set_caption("Midair Ship")
        clock = pygame.time.Clock()
        running = True
        self.load_scores()
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                if self.handle_event(event):
                    running = False
            self.draw(screen)
            pygame.display.flip()
            clock.tick(60)
        pygame.quit()

class BackgroundParticle:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        # สุ่มตำแหน่งเริ่มต้น
        self.x = random.randint(0, width)
        self.y = random.randint(0, height)
        # สุ่มขนาด
        self.radius = random.randint(1, 3)
        # สุ่มความเร็ว
        self.speed_x = random.uniform(-0.5, 0.5)
        self.speed_y = random.uniform(-0.5, 0.5)
        # สุ่มความโปร่งใส
        self.alpha = random.randint(50, 150)
        # สุ่มสี (โทนสีฟ้า)
        self.color = (100, 100, random.randint(200, 255), self.alpha)
    
    def update(self):
        # เคลื่อนที่
        self.x += self.speed_x
        self.y += self.speed_y
        
        # ตรวจสอบขอบจอ
        if self.x < 0:
            self.x = self.width
        elif self.x > self.width:
            self.x = 0
        if self.y < 0:
            self.y = self.height
        elif self.y > self.height:
            self.y = 0
    
    def draw(self, surface):
        # สร้าง surface ใหม่สำหรับวงกลมที่มีความโปร่งใส
        particle_surface = pygame.Surface((self.radius * 2 + 2, self.radius * 2 + 2), pygame.SRCALPHA)
        # วาดวงกลมบน surface
        pygame.draw.circle(particle_surface, self.color, (self.radius + 1, self.radius + 1), self.radius)
        # วาดลง surface หลัก
        surface.blit(particle_surface, (int(self.x - self.radius), int(self.y - self.radius)))

class MainMenu:
    def __init__(self, width, height, font_color=(255, 255, 255)):
        pygame.init()

        self.width = width
        self.height = height
        
        # เพิ่มตัวแปรสำหรับเก็บสถานะโหมดเต็มจอ
        self.is_fullscreen = False
        self.windowed_size = (width, height)
        
        self.screen = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE)

        self.font_color = font_color
        self.bg_color = (20, 20, 60)
        self.title_font = pygame.font.SysFont(None, int(80 * (height / 720)))
        self.button_font = pygame.font.SysFont(None, int(40 * (height / 720)))
        self.title = "MIDAIR SHIP MT TRU"
        self.buttons = []
        self.selected = 0  # For keyboard navigation
        # เพิ่มระบบ particles
        self.particles = [BackgroundParticle(width, height) for _ in range(50)]  # สร้าง 50 particles

        # Button definitions: (text, rect, action)
        btn_w, btn_h = 260, 60
        spacing = 30
        start_y = height // 2 - btn_h - spacing // 2
        self.start_btn_rect = pygame.Rect(width // 2 - btn_w // 2, start_y, btn_w, btn_h)
        self.hiscore_btn_rect = pygame.Rect(width // 2 - btn_w // 2, start_y + btn_h + spacing, btn_w, btn_h)
        self.buttons = [
            ("Start Game", self.start_btn_rect),
            ("High Score", self.hiscore_btn_rect)
        ]
        self.active = True  # Show menu
        
    def update_button_positions(self):
        # อัปเดตขนาดและตำแหน่งของปุ่มตามขนาดหน้าจอใหม่
        btn_w, btn_h = 260, 60
        spacing = 30
        start_y = self.height // 2 - btn_h - spacing // 2
        
        # อัปเดตตำแหน่งปุ่ม
        self.start_btn_rect = pygame.Rect(self.width // 2 - btn_w // 2, start_y, btn_w, btn_h)
        self.hiscore_btn_rect = pygame.Rect(self.width // 2 - btn_w // 2, start_y + btn_h + spacing, btn_w, btn_h)
        
        # อัปเดต list ของปุ่ม
        self.buttons = [
            ("Start Game", self.start_btn_rect),
            ("High Score", self.hiscore_btn_rect)
        ]
        
        # อัปเดตขนาดฟอนต์
        self.title_font = pygame.font.SysFont(None, int(80 * (self.height / 720)))
        self.button_font = pygame.font.SysFont(None, int(40 * (self.height / 720)))

    def draw(self, surface):
        surface.fill(self.bg_color)
        
        # วาด particles
        for particle in self.particles:
            particle.update()
            particle.draw(surface)
        
        # Draw title
        title_surf = self.title_font.render(self.title, True, (255, 255, 0))
        surface.blit(title_surf, (self.width // 2 - title_surf.get_width() // 2, self.height // 4))
        # Draw buttons
        for idx, (text, rect) in enumerate(self.buttons):
            color = (100, 100, 200)
            pygame.draw.rect(surface, color, rect)
            pygame.draw.rect(surface, (255, 255, 255), rect, 3)
            btn_text = self.button_font.render(text, True, self.font_color)
            btn_rect = btn_text.get_rect(center=rect.center)
            surface.blit(btn_text, btn_rect)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected = (self.selected - 1) % len(self.buttons)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected = (self.selected + 1) % len(self.buttons)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                return self.selected
            elif event.key == pygame.K_F11 or (event.key == pygame.K_f and pygame.key.get_mods() & pygame.KMOD_ALT):
                # สลับโหมดเต็มจอ
                self.is_fullscreen = not self.is_fullscreen
                if self.is_fullscreen:
                    # บันทึกขนาดหน้าจอปกติ
                    self.windowed_size = (self.width, self.height)
                    # สลับเป็นโหมดเต็มจอ
                    self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                    self.width, self.height = self.screen.get_size()
                else:
                    # กลับไปยังโหมดหน้าต่าง
                    self.screen = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
                    self.width, self.height = self.windowed_size
                # อัปเดตขนาดและตำแหน่งของปุ่ม
                self.update_button_positions()
        elif event.type == pygame.VIDEORESIZE:
            # เมื่อมีการปรับขนาดหน้าต่าง
            if not self.is_fullscreen:  # ไม่ต้องทำอะไรถ้าอยู่ในโหมดเต็มจอ
                self.width, self.height = event.size
                self.screen = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE)
                # อัปเดตตำแหน่งของปุ่มและองค์ประกอบอื่นๆ
                self.update_button_positions()
                # สร้าง particles ใหม่ให้เหมาะกับขนาดหน้าจอ
                self.particles = [BackgroundParticle(self.width, self.height) for _ in range(50)]
        elif event.type == pygame.MOUSEBUTTONDOWN:
            mouse_pos = pygame.mouse.get_pos()
            for idx, (_, rect) in enumerate(self.buttons):
                if rect.collidepoint(mouse_pos):
                    return idx
        return None

    def run(self):
        self.screen = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE)
        pygame.display.set_caption("Midair Ship")
        clock = pygame.time.Clock()
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                result = self.handle_event(event)
                if result is not None:
                    if result == 0:  # Start Game
                        game = CameraGame(self.width, self.height, self.is_fullscreen)
                        game.run()
                    elif result == 1:  # High Score
                        game = HighScoreScreen(self.width, self.height)
                        game.run()

            self.draw(self.screen)
            pygame.display.flip()
            clock.tick(60)

        pygame.quit()


if __name__ == "__main__":
    game = MainMenu(1280, 720)
    game.run()
