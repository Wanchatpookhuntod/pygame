import pygame

class Text:
    def __init__(self, W=1280, H=720, path="assets/fonts/TA_8bit/TA_8_bit.ttf"):
        self.path_8bit = path
        self.BASE_W = W
        self.BASE_H = H
    
    def draw(self, screen:pygame, text:str, pos:tuple, size:int, color="white", alpha=255, center=False, align=None, outline: int = 0, outline_color="black"):
        # pygame.font.render ไม่ได้จัดการ tab ให้เหมือน terminal/editor
        # เลยขยาย \t เป็น spaces เพื่อใช้จัดระยะได้
        if isinstance(text, str):
            text = text.expandtabs(4)
        w, h = screen.get_size()
        ratio = min(w / self.BASE_W, h/self.BASE_H)
        font = pygame.font.Font(self.path_8bit, max(12, int(size * ratio)))
        surface = font.render(text, True, color)
        surface.set_alpha(alpha)

        outline_surface = None
        outline_px = int(outline) if outline else 0
        if outline_px > 0:
            outline_surface = font.render(text, True, outline_color)
            outline_surface.set_alpha(alpha)

        rect = surface.get_rect()
        pos = int(w * pos[0]), int(h * pos[1])

        if align is None:
            if center:
                rect.center = pos
            else:
                rect.topleft = pos
        else:
            a = str(align).lower()
            if a == "center":
                rect.center = pos
            elif a == "right":
                rect.topright = pos
            else:
                rect.topleft = pos

        if outline_surface is not None:
            # Draw simple stroke by blitting the text around the main position
            for dx in range(-outline_px, outline_px + 1):
                for dy in range(-outline_px, outline_px + 1):
                    if dx == 0 and dy == 0:
                        continue
                    screen.blit(outline_surface, rect.move(dx, dy))

        screen.blit(surface, rect)

class Button():
    def __init__(self, image_path, scale, BASE_W=1280, BASE_H=720):
        # Load and scale the image
        self.original_image = pygame.image.load(image_path).convert_alpha()
        self.BASE_W = BASE_W
        self.BASE_H = BASE_H
        self.scale = scale
        self.width = self.original_image.get_width()
        self.height = self.original_image.get_height()
        
        # State variables
        self.clicked = False
        self.rect = pygame.Rect(0, 0, 0, 0)
        self.current_image = self.original_image

    def update(self, surface_size, x, y):
        """Update button state and position"""
        w, h = surface_size
        ratio = min(w / self.BASE_W, h / self.BASE_H)
        
        # Update image and rect
        new_width = int(self.width * self.scale * ratio)
        new_height = int(self.height * self.scale * ratio)
        self.current_image = pygame.transform.scale(self.original_image, (new_width, new_height))
        self.rect = self.current_image.get_rect()
        self.rect.center = int(w * x), int(h * y)

    def handle_event(self, event):
        """Handle button click events"""
        action = False
        
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:  # Left click
                if self.rect.collidepoint(event.pos):
                    if not self.clicked:
                        self.clicked = True
                        action = True
        
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:  # Left click released
                self.clicked = False
        
        return action

    def is_hovered(self, mouse_pos):
        """Check if mouse is hovering over button"""
        return self.rect.collidepoint(mouse_pos)

    def draw(self, surface):
        """Draw the button"""
        surface.blit(self.current_image, self.rect)


class Image:
    def __init__(self, image_path, sub_rect=None, scale=1.0, BASE_W=1280, BASE_H=720):

        self.original_image = pygame.image.load(image_path).convert_alpha()

        if sub_rect:
            self.original_image = self.original_image.subsurface(
                pygame.Rect(sub_rect)
            )
        
        self.BASE_W = BASE_W
        self.BASE_H = BASE_H
        self.scale = scale
        self.width = self.original_image.get_width()
        self.height = self.original_image.get_height()
        
        # Current scaled image
        self.current_image = self.original_image
        self.rect = pygame.Rect(0, 0, self.width, self.height)
        
        # Position variables
        self.x = 0
        self.y = 0
    
    def set_position(self, x, y, center=False):
        self.x = x
        self.y = y
        self.center = center
    
    def update_scale(self, surface_size):
        w, h = surface_size
        ratio = min(w / self.BASE_W, h / self.BASE_H)
        
        # Calculate new size with pixel-perfect scaling
        new_width = max(1, int(self.width * self.scale * ratio))
        new_height = max(1, int(self.height * self.scale * ratio))
        
        # Use nearest neighbor scaling to maintain pixel art quality
        self.current_image = pygame.transform.scale(self.original_image, (new_width, new_height))
        
        # Update rect
        self.rect = self.current_image.get_rect()
        
        # Set position
        pos_x = int(w * self.x)
        pos_y = int(h * self.y)
        
        if hasattr(self, 'center') and self.center:
            self.rect.center = (pos_x, pos_y)
        else:
            self.rect.topleft = (pos_x, pos_y)
    
    def set_scale(self, scale):
        self.scale = scale
    
    def get_size(self):
        return self.current_image.get_size()
    
    def get_rect(self):
        return self.rect
    
    def set_alpha(self, alpha):
        self.current_image.set_alpha(alpha)
    
    def draw(self, surface):
        surface.blit(self.current_image, self.rect)
    
    def collidepoint(self, point):
        return self.rect.collidepoint(point)


class ImageVideo:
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

class SubSprite:
    """
    Subsurface-only sprite:
    - รับ parent_surface ที่โหลดไว้แล้ว (ห้ามโหลดซ้ำ)
    - crop ด้วย rect ได้ตลอดใน loop
    - มีระบบ position แบบ normalized (0-1) เหมือนเดิม
    """

    def __init__(self, parent_surface: pygame.Surface, rect, scale=1.0, BASE_W=1280, BASE_H=720):
        self.parent = parent_surface
        self.BASE_W = BASE_W
        self.BASE_H = BASE_H
        self.scale = scale

        self.x = 0.0
        self.y = 0.0
        self.center = False

        self._src_rect = pygame.Rect(rect)
        self._view = self.parent.subsurface(self._src_rect)  # view (ไม่ copy)

        self.current_image = self._view
        self.rect = self.current_image.get_rect()

    # -----------------------------
    # Crop / Change rect (ใช้ใน loop)
    # -----------------------------
    def set_rect(self, x, y, w, h):
        self._src_rect.update(x, y, w, h)
        # clamp กันหลุดขอบภาพแม่
        self._src_rect.clamp_ip(self.parent.get_rect())
        self._view = self.parent.subsurface(self._src_rect)
        self.current_image = self._view

    def set_rect_obj(self, rect: pygame.Rect):
        self._src_rect = rect.copy()
        self._src_rect.clamp_ip(self.parent.get_rect())
        self._view = self.parent.subsurface(self._src_rect)
        self.current_image = self._view

    def get_source_rect(self):
        return self._src_rect.copy()

    # -----------------------------
    # Position
    # -----------------------------
    def set_position(self, x, y, center=False):
        self.x = x
        self.y = y
        self.center = center

    # -----------------------------
    # Scale / layout (เรียกตอน resize หรือก่อน draw ถ้าจำเป็น)
    # -----------------------------
    def update_layout(self, surface_size):
        w, h = surface_size
        ratio = min(w / self.BASE_W, h / self.BASE_H)

        src_w, src_h = self._src_rect.size
        new_w = max(1, int(src_w * self.scale * ratio))
        new_h = max(1, int(src_h * self.scale * ratio))

        # NOTE: subsurface คือ view; scale จะสร้าง Surface ใหม่ (ปกติ)
        self.current_image = pygame.transform.scale(self._view, (new_w, new_h))
        self.rect = self.current_image.get_rect()

        px = int(w * self.x)
        py = int(h * self.y)
        if self.center:
            self.rect.center = (px, py)
        else:
            self.rect.topleft = (px, py)

    # -----------------------------
    # Draw / Collision
    # -----------------------------
    def draw(self, surface):
        current_image = self.current_image.copy()
        surface.blit(self.current_image, self.rect)

    def collidepoint(self, point):
        return self.rect.collidepoint(point)

    def set_alpha(self, alpha):
        self.current_image.set_alpha(alpha)



if __name__ == '__main__':
    import sys
    text = Text()

    pygame.init()
    screen = pygame.display.set_mode((1280, 720), pygame.RESIZABLE)
    pygame.display.set_caption("Pixel Perfect Image Demo")
    running = True
    clock = pygame.time.Clock()

    # Create a simple pixel art image for testing
    # You can replace this with your own image path
    try:
        # Try to load an existing image
        test_image = Image("assets/images/console.png", scale=4.0)
        test_image.set_position(0.5, 0.85, center=True)
    except:
        # If no image found, create a simple colored surface for demo
        demo_surface = pygame.Surface((16, 16))
        demo_surface.fill((255, 0, 0))
        pygame.image.save(demo_surface, "temp_pixel_art.png")
        test_image = Image("temp_pixel_art.png", scale=8.0)
        test_image.set_position(0.2, 0.3, center=True)

    w, h = screen.get_size()
    btn_w, btn_h = 100, 50
    btn_rect = pygame.Rect(w//2 - btn_w //2 , h//2 - btn_h //2, 100, 50)
    
    size = 30
    t = 0
    alpha = 255
    
    while running:
        dt = clock.tick(60) / 1000.0
        pos_mouse = pygame.mouse.get_pos()

        click = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            
            if event.type == pygame.VIDEORESIZE:
                # Handle window resize
                screen = pygame.display.set_mode(event.size, pygame.RESIZABLE)
                
            if btn_rect.collidepoint(pos_mouse):
                current_color = (0, 170, 170)
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    click = True
                    current_color = (0, 0, 170)
            else:
                current_color = (100, 100, 100)

        screen.fill((50, 50, 50))
        
        # Update and draw pixel-perfect image
        test_image.update_scale(screen.get_size())
        test_image.draw(screen)
        
        # Draw text showing image properties
        text.draw(screen, "Pixel Perfect Image Demo", (0.5, 0.1), 24, color="white", center=True)
        text.draw(screen, f"Image Size: {test_image.get_size()}", (0.05, 0.85), 16, color="yellow")
        text.draw(screen, f"Scale: {test_image.scale}x", (0.05, 0.9), 16, color="yellow")
        text.draw(screen, "Resize window to test scaling", (0.05, 0.95), 14, color="gray")

        # Original animation code
        t += dt
        speed = 200
        if t > 3:
            if size < 300:
                size += (dt * speed)
                alpha -= (dt* speed)
            else:
                size = 30
                alpha = 255
            text.draw(screen, "HELLO", (0.5, 0.5), size, color=(255, 255, 255), alpha=int(max(alpha, 0)), center=True)
        if t > 4:
            if size < 300:
                size += (dt * 500)
                alpha -= (dt* 500)
            else:
                size = 30
                alpha = 255
            text.draw(screen, "HELLO", (0.5, 0.5), size, color="red", alpha=int(max(alpha, 0)), center=True)

        pygame.display.flip()

    pygame.quit()
    sys.exit()
    