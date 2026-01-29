from UI import Text, Button
from video import Video
from gestur_reg_game import Gesture
from dataclasses import dataclass
from manage_json import load_quiz


TYPE_SPEED = 30
WAIT_DURATION = 5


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




# -----------------------------
# Game State
# -----------------------------
@dataclass
class QuizState:
    quiz_list: list
    quiz_index: int = 0
    score: int = 0

    # typing
    char_index: float = 0.0
    displayed_th: str = ""
    typing_finished: bool = False

    # timing
    wait_timer: float = 0.0

    # current question cache
    question_th: str = ""
    question_en: str = ""
    answer_text: str = ""
    answer_fact: bool = False

    # answer
    answer_pred: bool | None = None  # None = ไม่ตอบ
    answered_this_question: bool = False  # กันการคิดคะแนนซ้ำ

    game_over: bool = False

def start_question(state: QuizState):
    state.quiz_index = 0

def load_current_question(state: QuizState):
    item = state.quiz_list[state.quiz_index]
    raw_q = item.get("คำถาม", "")
    state.question_th, state.question_en = parse_question(raw_q)
    state.answer_text = item.get("คำตอบ", "")
    state.answer_fact = item.get("เฉลย", False)

def reset_for_question(state: QuizState):
    state.char_index = 0.0
    state.displayed_th = ""
    state.typing_finished = False
    state.wait_timer = 0.0
    state.answer_pred = None
    state.answered_this_question = False
    load_current_question(state)

def go_next_question(state: QuizState):
    if state.quiz_index < len(state.quiz_list) - 1:
        state.quiz_index += 1
        reset_for_question(state)
    else:
        state.game_over = True

def submit_answer(state: QuizState, pred: bool):
    # ให้ตอบได้ครั้งเดียวต่อข้อ
    if state.game_over or state.answered_this_question:
        return
    state.answer_pred = pred
    state.answered_this_question = True
    if state.answer_pred == state.answer_fact:
        state.score += 1
    go_next_question(state)

def update_typing_and_timer(state: QuizState, dt: float):
    if state.game_over:
        return

    # typing
    state.char_index, state.displayed_th, state.typing_finished = typewriter_step(
        state.question_th, state.char_index, TYPE_SPEED, dt
    )

    # auto-next หลังพิมพ์เสร็จครบเวลา (ถ้ายังไม่ตอบ)
    if state.typing_finished:
        state.wait_timer += dt
        if state.wait_timer >= WAIT_DURATION:
            # ไม่ตอบ = ไม่ได้คะแนน และไปข้อถัดไป
            go_next_question(state)


quiz_list = load_quiz("static/quiz.json")
state = QuizState(quiz_list=quiz_list)
reset_for_question(state)

class TrueOrFalse:
    def __init__(self, screen):
        
        self.screen = screen
        self.video = Video(self.screen)
        self.gesture = Gesture()
        self.text = Text()
        self.frame = ""
        self.is_opencam = True
        self.btn_back_menu = Button("assets/images/icons/arrow_circle_left.png" , 1)
        self.scene_entered = False  # ตัวแปรตรวจสอบการเข้า scene ใหม่
        # self.name_scene = "true_or_false"
        self.prev_pred = None
        self.cooldown = 0.0
        self.COOLDOWN_TIME = 0.6  # ปรับได้ 0.3–1.0

    
    def run(self, dt):
        
        if self.is_opencam:
            self.video.open_camera()
            self.is_opencam = False
            self.scene_entered = True  # เซ็ตเมื่อเข้า scene ใหม่

        # รีเซ็ตทุกอย่างเมื่อเข้า scene ใหม่
        if self.scene_entered:
            start_question(state)  # รีเซ็ต quiz_index = 0 และ score = 0
            reset_for_question(state)  # รีเซ็ตสถานะคำถามและการพิมพ์
            self.scene_entered = False

        self.frame = self.video.run()
        gest_result = self.gesture.recognite(self.frame)

        w, h = self.screen.get_size()
        x = (w - 320) - 20
        y = (h - 240) - 20

        if not state.game_over:
            update_typing_and_timer(state, dt)
        
        # ===================================================
        if state.game_over:
            pass
        else:
            self.text.draw(self.screen, state.displayed_th, (0.5, 0.6), 50, center=True)
            if state.typing_finished:
                if state.question_en:
                    self.text.draw(self.screen, f"({state.question_en})", (0.5, 0.7), 40, color="lightblue", center=True)
                if state.answer_text:
                    self.text.draw(self.screen, f"({state.answer_text})", (0.5, 0.78), 20,color="yellow", center=True)

        self.video.frame_to_pygame(self.frame, (x, y))

        self.text.draw(self.screen, f'score: {state.score}', (0.1, 0.1), 32, color="red", center=True)

        if self.cooldown > 0:
            self.cooldown -= dt
            
        
        if "Right" in gest_result:
            ges = self.gesture.fix_gesture(gest_result["Right"], dt)
            self.text.draw(self.screen, ges, (0.5, 0.5), 120, color="red", center=True)

            pred = None
            if ges is not None:
                pred = self.gesture.gesture_to_pred(ges)

            # ✅ กติกา:
            # - ต้อง typing_finished ก่อน
            # - ต้องไม่อยู่ใน cooldown
            # - ต้องเป็น "pred ใหม่" (เปลี่ยนท่าหรือเพิ่งยกขึ้น)
            # - ต้องยังไม่ตอบข้อนี้
            if (
                state.typing_finished
                and (not state.answered_this_question)
                and self.cooldown <= 0
                and pred is not None
                and pred != self.prev_pred
            ):
                submit_answer(state, pred)
                self.cooldown = self.COOLDOWN_TIME

            # เก็บค่า pred ล่าสุดไว้ตรวจ "เปลี่ยนท่า"
            self.prev_pred = pred
        else:
            # ถ้าไม่เห็นมือ/ไม่เจอ Right ให้ถือว่า “ปล่อยมือแล้ว”
            self.prev_pred = None
                

        self.btn_back_menu.update(self.screen.get_size(), .04, .94)
        self.btn_back_menu.draw(self.screen)

    def event_btn_backmenu(self, event):
        if self.btn_back_menu.handle_event(event):
            return "menu"
