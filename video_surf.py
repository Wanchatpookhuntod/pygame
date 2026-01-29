import cv2
import numpy as np
import pygame

class Video:
    def __init__(self, width=320, height=240, cam_index=0, mirror=True):
        self.width = width
        self.height = height
        self.cam_index = cam_index
        self.mirror = mirror
        self.cap = None

    def open_camera(self):
        if self.cap is not None:
            return
        self.cap = cv2.VideoCapture(self.cam_index)
        if not self.cap.isOpened():
            self.cap = None
            raise RuntimeError("Cannot open camera")

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)

    def run(self):
        """คืนค่า frame (BGR) หรือ None"""
        if self.cap is None:
            return None

        ret, frame = self.cap.read()
        if not ret or frame is None:
            return None

        frame = cv2.resize(frame, (self.width, self.height), interpolation=cv2.INTER_AREA)
        return frame

    def frame_to_surface(self, frame):
        """BGR frame -> pygame.Surface"""
        if frame is None:
            return None

        if self.mirror:
            frame = cv2.flip(frame, 1)

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb = np.swapaxes(rgb, 0, 1)  # (h,w,3) -> (w,h,3)

        surf = pygame.surfarray.make_surface(rgb).convert()
        return surf

    def get_surface(self):
        """อ่านกล้องแล้วคืน pygame.Surface หรือ None"""
        frame = self.run()
        return self.frame_to_surface(frame)

    def close_camera(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None

import pygame

class Image:
    def __init__(self, image_path, scale=1.0, BASE_W=1280, BASE_H=720):
        self.original_image = pygame.image.load(image_path).convert_alpha()

        self.BASE_W = BASE_W
        self.BASE_H = BASE_H
        self.scale = float(scale)

        self.width = self.original_image.get_width()
        self.height = self.original_image.get_height()

        self.current_image = self.original_image
        self.rect = self.current_image.get_rect()

        # normalized position (0..1)
        self.x = 0.0
        self.y = 0.0
        self.center = False

        # visual
        self.alpha = 255

        # ---- video overlay settings ----
        self.video_surface = None             # pygame.Surface ของกล้อง (อัปเดตทุกเฟรม)
        self.video_slot = None                # pygame.Rect บน "ภาพต้นฉบับ" (หน่วยพิกเซลของไฟล์ภาพ)
        self.video_cover = True               # True = เติมเต็มช่อง (ครอปได้), False = เห็นครบ (อาจมีขอบ)
        self.video_alpha = 255                # alpha ของวิดีโอ (แยกจากกรอบ)
        self._ratio = 1.0                     # ratio ล่าสุดหลัง update_scale()

    def set_position(self, x, y, center=False):
        self.x = float(x)
        self.y = float(y)
        self.center = bool(center)

    def set_scale(self, scale):
        self.scale = float(scale)

    def set_alpha(self, alpha):
        self.alpha = max(0, min(255, int(alpha)))
        self.current_image.set_alpha(self.alpha)

    # ---------- NEW ----------
    def set_video_slot(self, x, y, w, h, cover=True, alpha=255):
        """
        กำหนดช่องวิดีโอ "บนภาพต้นฉบับ" (original image pixels)
        x,y,w,h เป็นพิกเซลของไฟล์ภาพกรอบ (ก่อน scale)
        """
        self.video_slot = pygame.Rect(int(x), int(y), int(w), int(h))
        self.video_cover = bool(cover)
        self.video_alpha = max(0, min(255, int(alpha)))

    def set_video_surface(self, surf: pygame.Surface | None):
        """ส่ง surface จากกล้องเข้ามา (ควรเป็น RGB surface พร้อม blit)"""
        self.video_surface = surf

    def update_scale(self, surface_size):
        w, h = surface_size
        ratio = min(w / self.BASE_W, h / self.BASE_H)
        self._ratio = ratio

        new_width = max(1, int(self.width * self.scale * ratio))
        new_height = max(1, int(self.height * self.scale * ratio))

        self.current_image = pygame.transform.scale(self.original_image, (new_width, new_height))
        if self.alpha != 255:
            self.current_image.set_alpha(self.alpha)

        self.rect = self.current_image.get_rect()

        pos_x = int(w * self.x)
        pos_y = int(h * self.y)

        if self.center:
            self.rect.center = (pos_x, pos_y)
        else:
            self.rect.topleft = (pos_x, pos_y)

    # ---------- NEW ----------
    def _blit_video_into_slot(self, dst: pygame.Surface):
        """วาดวิดีโอลงบน dst (ซึ่งคือภาพกรอบที่ scale แล้ว)"""
        if self.video_surface is None or self.video_slot is None:
            return

        # slot ในพิกัด "ภาพที่ scale แล้ว"
        slot = pygame.Rect(
            int(self.video_slot.x * self.scale * self._ratio),
            int(self.video_slot.y * self.scale * self._ratio),
            int(self.video_slot.w * self.scale * self._ratio),
            int(self.video_slot.h * self.scale * self._ratio),
        )

        if slot.w <= 0 or slot.h <= 0:
            return

        src = self.video_surface
        sw, sh = src.get_size()
        dw, dh = slot.size

        # คำนวณ scale แบบ cover หรือ fit
        if self.video_cover:
            s = max(dw / sw, dh / sh)   # เติมเต็มช่อง (อาจโดนครอป)
        else:
            s = min(dw / sw, dh / sh)   # เห็นครบ (อาจมีขอบ)

        new_size = (max(1, int(sw * s)), max(1, int(sh * s)))
        scaled = pygame.transform.scale(src, new_size)

        if self.video_alpha != 255:
            scaled = scaled.copy()
            scaled.set_alpha(self.video_alpha)

        # สร้าง surface ชั่วคราวขนาดเท่าช่อง แล้ววาง scaled ให้ “อยู่กลาง”
        tmp = pygame.Surface((dw, dh)).convert()
        tmp.fill((0, 0, 0))
        tmp.blit(scaled, ((dw - new_size[0]) // 2, (dh - new_size[1]) // 2))

        dst.blit(tmp, slot.topleft)

    def draw(self, surface):
        # ถ้ามีวิดีโอ -> ทำ composite แล้ววาด
        if self.video_surface is not None and self.video_slot is not None:
            composite = self.current_image.copy()
            self._blit_video_into_slot(composite)
            surface.blit(composite, self.rect)
        else:
            surface.blit(self.current_image, self.rect)

    def collidepoint(self, point):
        return self.rect.collidepoint(point)







if __name__ == "__main__":
    import sys
    pygame.init()
    screen = pygame.display.set_mode((1280, 720), pygame.RESIZABLE)
    pygame.display.set_caption("Scene")
    running = True
    clock = pygame.time.Clock()
    frame_ui = Image("assets/images/console.png", scale=4.0)
    frame_ui.set_position(0.5, 0.85, center=True)
    frame_ui.set_video_slot(20, 15, 260, 140, cover=True, alpha=255)  # <-- ปรับให้ตรงช่องในไฟล์จริง

    video = Video(width=320, height=240, cam_index=0, mirror=True)
    video.open_camera()


    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        screen.fill((50, 50, 50))

        

        # ใน loop
        cam_surf = video.get_surface()          # pygame.Surface
        frame_ui.set_video_surface(cam_surf)    # ใส่วิดีโอเข้า Image

        frame_ui.update_scale(screen.get_size())
        frame_ui.draw(screen)    
            
        pygame.display.flip()

    pygame.quit()
    sys.exit()