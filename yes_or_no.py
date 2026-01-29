import pygame
import sys
from UI import Text
from manage_json import load_quiz
from gestur_reg_game import Gesture, video_capture
import numpy as np

from quiz_state import QuizState

gesture = Gesture()
video = video_capture()


def gesture_to_pred(gest_value_right, gest_value_left=None):
    """
    รับค่าได้ทั้ง:
    - string: "Thumb_Up" / "Thumb_Down"
    - int: 5 / 4
    คืนค่า:
    - True / False / None
    """
    if gest_value_right is None and gest_value_left is None:
        return None

    if gest_value_left.strip() == "Open_Palm":
    # numeric mapping
        if isinstance(gest_value_right, (int, np.integer)):
            if gest_value_right == 5:
                return True
            if gest_value_right == 4:
                return False
            return None

        # string mapping
        if isinstance(gest_value_right, str):
            name = gest_value_right.strip()
            if name == "Thumb_Up":
                return True
            if name == "Thumb_Down":
                return False
            return None

    return None


# -----------------------------
# Config
# -----------------------------
BASE_W, BASE_H = 1280, 720
FONT_PATH = "assets/fonts/"
font_ta_8 = FONT_PATH + "TA_8bit/TA_8_bit.ttf"

TYPE_SPEED = 30
WAIT_DURATION = 5

KEY_TRUE = pygame.K_y
KEY_FALSE = pygame.K_n
KEY_FULLSCREEN = pygame.K_f


# -----------------------------
# Helpers
# -----------------------------
def safe_font(text_tool: Text, size: int, font_path: str = font_ta_8):
    try:
        return text_tool.font(font_path, size)
    except:
        return pygame.font.SysFont("Arial", size)

def get_ratio(w, h):
    return min(w / BASE_W, h / BASE_H)

def make_fonts(text_tool: Text, w, h):
    r = get_ratio(w, h)
    font_th = safe_font(text_tool, max(12, int(88 * r)))
    font_en = safe_font(text_tool, max(12, int(48 * r)))
    font_hint = safe_font(text_tool, max(12, int(25 * r)))
    font_score_big = safe_font(text_tool, max(12, int(80 * r)))
    return r, font_th, font_en, font_hint, font_score_big

def make_font(text_tool: Text, w, h, size: int):
    r = get_ratio(w, h)
    font = safe_font(text_tool, max(12, int(size * r)))
    return font

def typewriter_step(text: str, index: float, speed: float, dt: float):
    if index < len(text):
        index = min(len(text), index + speed * dt)
        finished = False
    else:
        finished = True
    return index, text[: int(index)], finished

def parse_question(raw: str):
    # รอง đảm กรณีไม่มีวงเล็บ
    if "(" in raw and ")" in raw:
        left, right = raw.split("(", 1)
        th = left.strip()
        en = right.replace(")", "").strip()
        return th, en
    return raw.strip(), ""


def submit_answer(state: QuizState, pred: bool):
    state.submit_answer(pred)


# -----------------------------
# Main
# -----------------------------
pygame.init()
text_tool = Text()

screen = pygame.display.set_mode((BASE_W, BASE_H), pygame.RESIZABLE)
pygame.display.set_caption("English Quiz - Time & Key Control")
clock = pygame.time.Clock()

quiz_list = load_quiz("static/quiz.json")
state = QuizState(quiz_list=quiz_list)
state.reset_for_question()

fullscreen = False
running = True

gesture_cooldown = 0.0
GESTURE_COOLDOWN_TIME = 2  # กันตอบซ้ำ 0.8 วิ

while running:
    dt = clock.tick(60) / 1000.0
    win_w, win_h = screen.get_size()
    ratio, font_th, font_en, font_hint, font_score_big = make_fonts(text_tool, win_w, win_h)

    # -----------------------------
    # Events
    # -----------------------------
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.VIDEORESIZE:
            if not fullscreen:
                screen = pygame.display.set_mode((event.w, event.h), pygame.RESIZABLE)

        elif event.type == pygame.KEYDOWN:
            if event.key == KEY_FULLSCREEN:
                fullscreen = not fullscreen
                screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN) if fullscreen else pygame.display.set_mode((BASE_W, BASE_H), pygame.RESIZABLE)

            if event.key == KEY_TRUE:
                submit_answer(state, True)

            elif event.key == KEY_FALSE:
                submit_answer(state, False)

    # -----------------------------
    # Update
    # -----------------------------
    frame = video.read()
    if frame is None:
        break

    gesture_cooldown = max(0.0, gesture_cooldown - dt)
    gest = gesture.recognite(frame)

    if "Right" in gest and "Left" in gest  :
        print(f'Right: {gest["Right"]}')

        pred = gesture_to_pred(gest["Right"], gest["Left"])

        if (not state.game_over) and (not state.answered_this_question) and (gesture_cooldown <= 0.0) and (pred is not None):
            submit_answer(state, pred)
            gesture_cooldown = GESTURE_COOLDOWN_TIME

    if not state.game_over:
        state.update_typing_and_timer(dt, TYPE_SPEED, WAIT_DURATION)

    # -----------------------------
    # Draw
    # -----------------------------
    screen.fill((30, 30, 30))
    if frame is not None:
        cam_surface = video.frame_to_pygame_surface(frame)
        screen.blit(cam_surface, ((win_w // 2) - (320//2), 20))

    if state.game_over:
        msg = "จบการทดสอบแล้ว! เก่งมาก"
        text_tool.draw_text(screen, font_th, msg, (win_w // 2, int(win_h * 0.45)), color="white", center=True)

        score_msg = f"คะแนนของคุณ: {state.score} / {len(state.quiz_list)}"
        text_tool.draw_text(screen, font_score_big, score_msg, (win_w // 2, int(win_h * 0.60)), color="lightgreen", center=True)

    else:
        # คำถามไทย (พิมพ์ทีละตัว)
        text_tool.draw_text(
            screen, font_th, state.displayed_th,
            (win_w // 2, int(win_h * 0.40)),
            color="white", center=True
        )

        # เมื่อพิมพ์จบ แสดงอังกฤษ + เฉลย/คำตอบประกอบ
        if state.typing_finished:
            if state.question_en:
                text_tool.draw_text(
                    screen, font_en, f"({state.question_en})",
                    (win_w // 2, int(win_h * 0.50)),
                    color="lightblue", center=True
                )

            if state.answer_text:
                text_tool.draw_text(
                    screen, font_en, f"{state.answer_text}",
                    (win_w // 2, int(win_h * 0.58)),
                    color="yellow", center=True
                )

            remaining = max(0.0, WAIT_DURATION - state.wait_timer)
            hint = f"ข้อถัดไปใน {remaining:.1f} วินาที | ตอบ: กด Y (ใช่) / N (ไม่ใช่)"
            text_tool.draw_text(screen, font_hint, hint, (win_w // 2, int(win_h * 0.70)), color="yellow", center=True)
        else:
            hint = "ตอบได้ทันที: กด Y (ใช่) / N (ไม่ใช่)"
            text_tool.draw_text(screen, font_hint, hint, (win_w // 2, int(win_h * 0.70)), color="gray", center=True)

        score_msg = f"คะแนนของคุณ: {state.score} / {len(state.quiz_list)}"
        text_tool.draw_text(screen, font_hint, score_msg, (20, int(20 * win_h)), color="lightgreen")

    pygame.display.flip()

pygame.quit()
video.release()
sys.exit()
