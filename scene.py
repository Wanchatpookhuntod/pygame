import pygame
from UI import Text, Image, SubSprite
from video import VideoPixel
from gestur_reg_game import Gesture
from manage_json import load_quiz
from quiz_state import QuizState
from score_system import run_score_system


TYPE_SPEED = 30
WAIT_DURATION = 5.0


COUNTDOWN_START = 3
COUNTDOWN_STEP_SEC = 1.0
COUNTDOWN_GO_SEC = 0.6


ANSWER_ANIM_START_SIZE = 30.0
ANSWER_ANIM_MAX_SIZE = 300.0
ANSWER_ANIM_SPEED = 500.0

THEME_MUSIC_PATH = "assets/sounds/game-music-loop-3.mp3"
ANSWER_SFX_PATH = "assets/sounds/jump-8-bit.mp3"

BG_IMAGE_PATH = "assets/images/bg3.png"

class ConsoleUI:
    def __init__(self):
        self.load_image_console = pygame.image.load("assets/images/console_new.png")
        
        # กำหนด sprite coordinates แบบรวมกัน
        self.sprites = {
            'console': [0, 23, 230, 47],
            'hp1': [0, 0, 9, 6],
            'hp2': [0, 7, 18, 6], 
            'hp3': [0, 14, 26, 6],
            'btn_reset': [27, 0, 12, 12],
            'btn_scene': [40, 0, 12, 12],
            'btn_stop': [53, 0, 12, 12],
            'btn_next': [66, 0, 12, 12],
            'display_screen': [79, 0, 52, 38]
        }
        
        # กำหนดตำแหน่งปุ่มต่างๆ
        self.button_positions = {
            'reset': (132, 26),
            'scene': (154, 26),
            'stop': (176, 26),
            'next': (198, 26)
        }
        
        # สร้าง sprite images
        self.images = {}
        for name, coords in self.sprites.items():
            self.images[name] = self._sprite_sheet(*coords)
    
    def _sprite_sheet(self, frame_x, frame_y, width, height):
        rect = pygame.Rect(frame_x, frame_y, width, height)
        return self.load_image_console.subsurface(rect).copy()


class Scene:
    def __init__(self, screen):
        self.screen = screen
        self.console_ui = ConsoleUI()

        # Background
        self.bg_image_path = BG_IMAGE_PATH
        self._bg_image = None
        self._bg_scaled = None
        self._bg_last_size = None
        try:
            self._bg_image = pygame.image.load(self.bg_image_path).convert()
        except Exception:
            self._bg_image = None

        # Audio
        self.theme_music_path = THEME_MUSIC_PATH
        self.answer_sfx_path = ANSWER_SFX_PATH
        self.answer_sfx = None
        self._init_audio()
        
        
        # UI Components
        self.image_console = Image("assets/images/console.png", scale=3.0)
        self.image_console.set_position(0.5, 0.85, center=True)
        # Text() รับ W/H (ตัวเลข) ไม่ใช่ pygame.Surface
        self.Text = Text()

        self.image_monitor = pygame.image.load("assets/images/pose_hand_2.png")
        self.moniter = SubSprite(self.image_monitor, rect=(75*3, 75, 75, 75), scale= 3)
        self.moniter.set_position(0.8, 0.02, center=False)

        # coold gesture cooldow
        self.gesture_cooldown = 0.0
        self.GESTURE_COOLDOWN_TIME = 0.25

        # clickable UI rects (updated each frame)
        self.btn_reset_rect = pygame.Rect(0, 0, 0, 0)

        # ต้องจับท่าให้คงที่ก่อน (ทั้งภาพที่วาด และการส่งคำตอบ)
        self.pose_candidate_key = "none"
        self.pose_candidate_time = 0.0
        self.POSE_STABLE_SEC = 0.25

        # กันการส่งรัว: ส่งได้ครั้งเดียวต่อการ "ยกท่า" (ต้องปล่อย/เปลี่ยนท่าก่อนถึงส่งได้อีก)
        self.answer_armed = True


        # Video
        self.video = VideoPixel()
        self.video.open_camera()
        self.frame = None

        # Gesture
        self.gesture = Gesture()
        self.gest = None
        self.pose_hand = 75*3, 75, 75, 75

        # Quiz (ปิดไว้ก่อนเพื่อไม่รบกวน scene หลัก)
        quiz_list = load_quiz("static/quiz.json") or []
        self.quiz_state = QuizState(quiz_list=quiz_list, shuffle_questions=True)
        if self.quiz_state.quiz_list:
            self.quiz_state.reset_for_question()
        else:
            self.quiz_state.game_over = True

        # เริ่มคำถามทันที
        self.quiz_enabled = True
        self.quiz_answer_cooldown = 0.0
        self.QUIZ_ANSWER_COOLDOWN_TIME = 1.0

        # End-game score saving (เรียกครั้งเดียวตอน game_over)
        self.score_save_prompted = False

        # Pre-game countdown
        self.countdown_active = True
        self.countdown_value = COUNTDOWN_START
        self.countdown_phase_time = 0.0
        self._countdown_start_quiz = True
        
        # Stats
        self.num_click = 0

        # Answer animation (เล่นเมื่อผู้ใช้ส่งคำตอบ)
        self.answer_anim_active = False
        self.answer_anim_text = ""
        self.answer_anim_color = "white"
        self.answer_anim_size = ANSWER_ANIM_START_SIZE
        self.answer_anim_alpha = 255.0

        size = 75
        self.pose_hand_loc = {
            "closed_fist" : (0, 0, size, size),
            "open_palm" : (size, 0, size, size),
            "pointing_up" : (size*2, 0, size, size),
            "thumb_down" : (size*3, 0, size, size),
            "thumb_up"  : (0, size, size, size),
            "vitory" : (size, size, size, size),
            "iloveyou" : (size*2, size, size, size),
            "none" : (size*3, size, size, size),
        }

    def reset_game(self):
        # reset quiz flow
        self.score_save_prompted = False
        self.quiz_enabled = True

        # reset cooldown/gesture state
        self.gesture_cooldown = 0.0
        self.quiz_answer_cooldown = 0.0
        self.pose_candidate_key = "none"
        self.pose_candidate_time = 0.0
        self.answer_armed = True

        # reset animation
        self.answer_anim_active = False
        self.answer_anim_text = ""
        self.answer_anim_alpha = 255.0

        # restart countdown then start quiz when countdown ends
        self.begin_countdown(start_quiz=True)

        # resume theme music if it was stopped (e.g. after score screen)
        try:
            if pygame.mixer.get_init() is not None and (not pygame.mixer.music.get_busy()):
                pygame.mixer.music.load(self.theme_music_path)
                pygame.mixer.music.set_volume(0.35)
                pygame.mixer.music.play(-1)
        except Exception:
            pass

    def handle_event(self, event: pygame.event.Event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.btn_reset_rect.collidepoint(event.pos):
                self.reset_game()

    def draw_background(self, surface: pygame.Surface | None = None):
        """Draw background scaled to the current window size."""
        if surface is None:
            surface = self.screen

        if self._bg_image is None:
            surface.fill((50, 50, 50))
            return

        size = surface.get_size()
        if self._bg_scaled is None or self._bg_last_size != size:
            self._bg_scaled = pygame.transform.scale(self._bg_image, size)
            self._bg_last_size = size

        surface.blit(self._bg_scaled, (0, 0))

    def _init_audio(self):
        """Init mixer + start theme music loop (best-effort)."""
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init()

            try:
                pygame.mixer.music.load(self.theme_music_path)
                pygame.mixer.music.set_volume(0.35)
                pygame.mixer.music.play(-1)
            except Exception:
                # ignore missing/unsupported audio files
                pass

            try:
                self.answer_sfx = pygame.mixer.Sound(self.answer_sfx_path)
                self.answer_sfx.set_volume(0.7)
            except Exception:
                self.answer_sfx = None

        except Exception:
            self.answer_sfx = None

    def play_answer_sfx(self):
        if self.answer_sfx is None:
            return
        try:
            self.answer_sfx.play()
        except Exception:
            pass

    def begin_countdown(self, *, start_quiz: bool = True):
        self.countdown_active = True
        self.countdown_value = COUNTDOWN_START
        self.countdown_phase_time = 0.0
        self._countdown_start_quiz = bool(start_quiz)

    def _update_countdown(self, dt: float):
        if not self.countdown_active:
            return

        self.countdown_phase_time += dt

        if self.countdown_value > 0:
            if self.countdown_phase_time >= COUNTDOWN_STEP_SEC:
                self.countdown_value -= 1
                self.countdown_phase_time = 0.0
        else:
            # countdown_value == 0 => show GO for a short time then start game
            if self.countdown_phase_time >= COUNTDOWN_GO_SEC:
                self.countdown_active = False
                self.countdown_phase_time = 0.0

                # start quiz/game
                if self._countdown_start_quiz and self.quiz_state.quiz_list:
                    self.quiz_state.start()
                self._countdown_start_quiz = False
                self.score_save_prompted = False

    def _draw_countdown(self):
        if not self.countdown_active:
            return

        # Animate: scale up + fade out within the current phase
        if self.countdown_value > 0:
            dur = COUNTDOWN_STEP_SEC
            label = str(self.countdown_value)
        else:
            dur = COUNTDOWN_GO_SEC
            label = "GO"

        t = min(max(self.countdown_phase_time / max(0.0001, dur), 0.0), 1.0)
        size = 40 + int(220 * t)
        alpha = int(max(0, 255 * (1.0 - t)))
        color = "lightgreen" if label == "GO" else "white"

        self.Text.draw(self.screen, label, (0.5, 0.5), size, color=color, alpha=alpha, center=True)

    def start_answer_animation(self, text: str, kind: str = ""):
        self.answer_anim_active = True
        self.answer_anim_size = ANSWER_ANIM_START_SIZE
        self.answer_anim_alpha = 255.0
        self.answer_anim_text = text
        k = (kind or "").lower()
        if k == "correct":
            self.answer_anim_color = "lightgreen"
        else:
            # wrong / timeout / default
            self.answer_anim_color = "red"

    def update_answer_animation(self, dt: float):
        if not self.answer_anim_active:
            return

        self.answer_anim_size += dt * ANSWER_ANIM_SPEED
        self.answer_anim_alpha -= dt * ANSWER_ANIM_SPEED

        if self.answer_anim_size >= ANSWER_ANIM_MAX_SIZE or self.answer_anim_alpha <= 0:
            self.answer_anim_active = False

    def draw_answer_animation(self):
        if not self.answer_anim_active:
            return

        self.Text.draw(
            self.screen,
            self.answer_anim_text,
            (0.5, 0.5),
            int(self.answer_anim_size),
            color=self.answer_anim_color,
            alpha=int(max(0, min(255, self.answer_anim_alpha))),
            center=True,
        )


    def _draw_ui_elements(self, base_surface):
        """วาด UI elements ทั้งหมดลงบน base surface"""
        # วาด HP bars (แบบซ้อนกัน)
        hp_pos = (94, 30)
        wrong_count = getattr(self.quiz_state, "wrong_count", 0) if getattr(self, "quiz_enabled", False) else 0
        max_wrong = getattr(self.quiz_state, "max_wrong", 3)

        remaining = max(0, int(max_wrong) - int(wrong_count))
        if remaining >= 3:
            base_surface.blit(self.console_ui.images['hp3'], hp_pos)
        elif remaining == 2:
            base_surface.blit(self.console_ui.images['hp2'], hp_pos)
        elif remaining == 1:
            base_surface.blit(self.console_ui.images['hp1'], hp_pos)
        # remaining == 0: ไม่วาด (หมด)
        
        # วาดปุ่มต่างๆ
        for btn_name, pos in self.console_ui.button_positions.items():
            base_surface.blit(self.console_ui.images[f'btn_{btn_name}'], pos)
        
        # วาดจอแสดงผลวิดีโอ
        self.frame = self.video.run()
        frame_rgb = self.video.frame_to_pygame(self.frame)
        if frame_rgb is not None:
            base_surface.blit(frame_rgb, (19, 4))
        
        # วาดเฟรมรอบจอ
        base_surface.blit(self.console_ui.images['display_screen'], (16, 0))

    def console(self):
        """อัพเดทและวาด console"""
        # คำนวณ scaling
        self.image_console.update_scale(self.screen.get_size())
        w_scr, h_scr = self.screen.get_size()
        ratio = min(w_scr / self.image_console.BASE_W, h_scr / self.image_console.BASE_H)

        # สร้าง base surface และวาด UI
        base = self.image_console.original_image.copy()
        self._draw_ui_elements(base)

        # Scale และอัพเดท console
        new_w = max(1, int(self.image_console.width * self.image_console.scale * ratio))
        new_h = max(1, int(self.image_console.height * self.image_console.scale * ratio))
        self.image_console.current_image = pygame.transform.scale(base, (new_w, new_h))
        self.image_console.rect = self.image_console.current_image.get_rect(center=self.image_console.rect.center)

        # update clickable rects (map from base coords -> screen coords)
        try:
            base_w = float(self.image_console.width)
            base_h = float(self.image_console.height)
            sx = new_w / base_w
            sy = new_h / base_h

            bx, by = self.console_ui.button_positions.get('reset', (0, 0))
            bw, bh = self.console_ui.images['btn_reset'].get_size()
            self.btn_reset_rect = pygame.Rect(
                int(self.image_console.rect.left + bx * sx),
                int(self.image_console.rect.top + by * sy),
                int(bw * sx),
                int(bh * sy),
            )
        except Exception:
            self.btn_reset_rect = pygame.Rect(0, 0, 0, 0)
        
        # วาดลงหน้าจอ
        self.image_console.draw(self.screen)

    def gesture_manager(self, dt):
        self.gesture_cooldown = max(0.0,self.gesture_cooldown - dt)
        self.quiz_answer_cooldown = max(0.0, self.quiz_answer_cooldown - dt)
         
        if self.frame is not None:
            self.gest = self.gesture.recognite(self.frame)
            right_gesture = self.gest.get("Right", None)

            # normalize ชื่อ gesture (กันเคสมีช่องว่าง/ตัวพิมพ์)
            gesture_name = None
            if isinstance(right_gesture, str):
                gesture_name = right_gesture.strip()

            # อัปเดตรูปมือทุกเฟรมให้ตรงกับ gesture ล่าสุด
            pose_key = "none"
            if gesture_name:
                g = gesture_name.lower()
                pose_key = {
                    "closed_fist": "closed_fist",
                    "open_palm": "open_palm",
                    "pointing_up": "pointing_up",
                    "thumb_down": "thumb_down",
                    "thumb_up": "thumb_up",
                    "victory": "vitory",
                    "iloveyou": "iloveyou",
                }.get(g, "none")

            # อัปเดต gesture แบบ stable เพื่อให้ภาพหน่วง และส่งคำตอบหลังค้างท่าครบเวลา
            if pose_key != self.pose_candidate_key:
                self.pose_candidate_key = pose_key
                self.pose_candidate_time = 0.0
            else:
                self.pose_candidate_time += dt

            # อัปเดตภาพมือเฉพาะเมื่อท่าคงที่ครบเวลา
            if self.pose_candidate_time >= self.POSE_STABLE_SEC:
                self.pose_hand = self.pose_hand_loc[self.pose_candidate_key]

            # re-arm การส่ง เมื่อ "ปล่อย" หรือเปลี่ยนเป็นท่าที่ไม่ใช่คำตอบ (คงที่ครบเวลา)
            if self.pose_candidate_time >= self.POSE_STABLE_SEC:
                if self.pose_candidate_key not in ("thumb_up", "thumb_down"):
                    self.answer_armed = True

            # ใช้ QuizState เมื่อเปิดโหมด quiz เท่านั้น
            if self.countdown_active:
                return

            if self.quiz_enabled:
                pred = None
                if self.pose_candidate_key == "thumb_up":
                    pred = True
                elif self.pose_candidate_key == "thumb_down":
                    pred = False

                if (
                    pred is not None
                    and (not self.quiz_state.game_over)
                    and (not self.quiz_state.answered_this_question)
                    and self.answer_armed
                    and self.gesture_cooldown <= 0.0
                    and self.quiz_answer_cooldown <= 0.0
                    and self.pose_candidate_time >= self.POSE_STABLE_SEC
                ):
                    self.play_answer_sfx()
                    # submit_answer() จะไปข้อถัดไปทันที ไม่ต้องตอบถูก
                    self.quiz_state.submit_answer(pred)
                    fb_text, fb_kind = self.quiz_state.pop_feedback()
                    if fb_text:
                        self.start_answer_animation(fb_text, fb_kind)
                    self.gesture_cooldown = self.GESTURE_COOLDOWN_TIME
                    self.quiz_answer_cooldown = self.QUIZ_ANSWER_COOLDOWN_TIME
                    # ล็อกไม่ให้ส่งซ้ำจนกว่าจะปล่อย/เปลี่ยนท่า
                    self.answer_armed = False

    def update_quiz(self, dt: float):
        self.update_answer_animation(dt)

        # Pre-game countdown (ระหว่างนี้ยังไม่อัปเดต quiz/ไม่ให้ตอบ)
        if self.countdown_active:
            self._update_countdown(dt)
            return

        if self.quiz_enabled and (not self.quiz_state.game_over):
            self.quiz_state.update_typing_and_timer(
                dt,
                TYPE_SPEED,
                WAIT_DURATION,
                english_first=True,
                thai_typewriter=False,
            )

            # timeout feedback (หมดเวลา)
            fb_text, fb_kind = self.quiz_state.pop_feedback()
            if fb_text:
                self.start_answer_animation(fb_text, fb_kind)

        # เมื่อจบเกม -> เปิดหน้าบันทึกคะแนน
        if self.quiz_enabled and self.quiz_state.game_over and (not self.score_save_prompted):
            self.score_save_prompted = True
            # stop theme while showing score UI
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
            result = run_score_system(self.screen, self.quiz_state.score)
            action = None
            if isinstance(result, tuple) and len(result) == 2:
                scr, action = result
            else:
                scr = result
            self.screen = scr or self.screen

            if action == "restart":
                self.reset_game()

    def draw_quiz(self):
        if not self.quiz_enabled:
            return

        # countdown overlay
        if self.countdown_active:
            self._draw_countdown()
            return

        state = self.quiz_state
        if not state.quiz_list:
            self.Text.draw(self.screen, "ไม่พบข้อมูล quiz", (0.5, 0.17), 36, color="white", center=True)
            return

        if state.game_over:
            msg = "จบการทดสอบแล้ว!"
            if getattr(state, "wrong_count", 0) >= getattr(state, "max_wrong", 3):
                msg = f"ตอบผิดครบ {state.max_wrong} ครั้ง เกมจบ"
            self.Text.draw(self.screen, msg, (0.5, 0.20), 48, color="white", center=True)
            self.Text.draw(
                self.screen,
                f"คะแนน: {state.score} / {len(state.quiz_list)}",
                (0.5, 0.32),
                36,
                color="lightgreen",
                center=True,
            )
            self.Text.draw(self.screen, "กด RESET เพื่อเริ่มใหม่", (0.5, 0.40), 26, color="yellow", center=True)
            return

        # คำถามอังกฤษ (พิมพ์ทีละตัว) ก่อน
        if state.question_en:
            self.Text.draw(self.screen, f"{state.displayed_en}", (0.5, 0.22), 72, color=(185, 200, 195), center=True)

        # คำถามไทย: เริ่มแสดงทันทีหลังอังกฤษพิมพ์จบ (และยังพิมพ์ทีละตัวได้)
        if state.en_typing_finished and state.displayed_th:
            self.Text.draw(self.screen, f"({state.displayed_th})", (0.5, 0.34), 40, color="white", center=True)

        # แสดงคำตอบ/เวลา หลังจากพิมพ์ไทย+อังกฤษจบ
        if state.typing_finished and state.en_typing_finished:
            if state.answer_text:
                self.Text.draw(self.screen, f"{state.answer_text}", (0.5, 0.44), 82, color="yellow", center=True)

            remaining = max(0.0, WAIT_DURATION - state.wait_timer)
            self.Text.draw(self.screen, f"{remaining:.1f} วินาที", (0.5, 0.52), 22, color="yellow", center=True)

        self.Text.draw(self.screen, f"{state.score}/{len(state.quiz_list)}", (0.03, 0.03), 32, color="lightgreen", center=False)

        self.draw_answer_animation()
                

    def monitor_hand_pose(self,src):
        self.moniter.set_rect(*self.pose_hand)
        self.moniter.update_layout(src.get_size())
        self.moniter.draw(src)



if __name__ == "__main__":
    import sys
    pygame.init()
    screen = pygame.display.set_mode((1280, 720), pygame.RESIZABLE)
    pygame.display.set_caption("Scene")
    running = True
    clock = pygame.time.Clock()

    scene = Scene(screen)
    # เริ่มด้วย countdown 3-2-1-GO ก่อนเริ่มเกม
    scene.begin_countdown()
    
    while running:
        dt = clock.tick(60) / 1000.0
        # ใช้ surface ล่าสุดจาก Scene (กรณีมีการ resize ตอนอยู่หน้า save score)
        screen = scene.screen
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            scene.handle_event(event)

        scene.draw_background(screen)
        scene.console()
        scene.gesture_manager(dt)
        scene.update_quiz(dt)
        scene.monitor_hand_pose(screen)
        scene.draw_quiz()
        # scene.moniter.draw()
        
        pygame.display.flip()
        # NOTE: อย่าเรียก clock.tick() ซ้ำในเฟรมเดียว
        # เพราะจะทำให้ dt เพี้ยนและกระทบการพิมพ์แบบ typewriter
        
    pygame.quit()
    sys.exit()