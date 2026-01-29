from __future__ import annotations

from dataclasses import dataclass
import random


def typewriter_step(text: str, index: float, speed: float, dt: float):
    """Advance a typewriter index by speed*dt and return (new_index, visible_text, finished)."""
    if index < len(text):
        index = min(len(text), index + speed * dt)
        finished = False
    else:
        finished = True
    return index, text[: int(index)], finished


def parse_question(raw: str):
    """Parse 'Thai (English)' -> (thai, english). If not in that format, english may be ''."""
    if "(" in raw and ")" in raw:
        left, right = raw.split("(", 1)
        th = left.strip()
        en = right.replace(")", "").strip()
        return th, en
    return raw.strip(), ""


@dataclass
class QuizState:
    quiz_list: list
    quiz_index: int = 0
    score: int = 0

    # config
    shuffle_questions: bool = False

    # typing
    char_index: float = 0.0
    displayed_th: str = ""
    typing_finished: bool = False

    en_char_index: float = 0.0
    displayed_en: str = ""
    en_typing_finished: bool = False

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

    # end condition
    wrong_count: int = 0
    max_wrong: int = 3

    # UI feedback (consumed by caller)
    pending_feedback: str = ""
    pending_feedback_kind: str = ""  # "correct" | "wrong" | "timeout" | ""

    game_over: bool = False

    def start(self):
        if self.shuffle_questions and self.quiz_list:
            random.shuffle(self.quiz_list)
        self.quiz_index = 0
        self.score = 0
        self.wrong_count = 0
        self.pending_feedback = ""
        self.pending_feedback_kind = ""
        self.game_over = False
        self.reset_for_question()

    def pop_feedback(self):
        """Return (text, kind) once, then clear."""
        text = self.pending_feedback
        kind = self.pending_feedback_kind
        self.pending_feedback = ""
        self.pending_feedback_kind = ""
        return text, kind

    def load_current_question(self):
        item = self.quiz_list[self.quiz_index]
        raw_q = item.get("คำถาม", "")
        self.question_th, self.question_en = parse_question(raw_q)
        self.answer_text = item.get("คำตอบ", "")
        self.answer_fact = item.get("เฉลย", False)

    def reset_for_question(self):
        self.char_index = 0.0
        self.displayed_th = ""
        self.typing_finished = False

        self.en_char_index = 0.0
        self.displayed_en = ""
        self.en_typing_finished = False

        self.wait_timer = 0.0
        self.answer_pred = None
        self.answered_this_question = False
        self.load_current_question()

        # ถ้าไม่มีอังกฤษ ให้ถือว่าอังกฤษพิมพ์จบแล้ว
        if not self.question_en:
            self.en_typing_finished = True

    def go_next_question(self):
        if self.quiz_index < len(self.quiz_list) - 1:
            self.quiz_index += 1
            self.reset_for_question()
        else:
            self.game_over = True

    def submit_answer(self, pred: bool):
        # ให้ตอบได้ครั้งเดียวต่อข้อ
        if self.game_over or self.answered_this_question:
            return
        self.answer_pred = pred
        self.answered_this_question = True
        if self.answer_pred == self.answer_fact:
            self.score += 1
            self.pending_feedback = "ถูก"
            self.pending_feedback_kind = "correct"
        else:
            self.wrong_count += 1
            self.pending_feedback = "ผิด"
            self.pending_feedback_kind = "wrong"

        if self.wrong_count >= self.max_wrong:
            self.game_over = True
            return

        self.go_next_question()

    def update_typing_and_timer(
        self,
        dt: float,
        type_speed: float,
        wait_duration: float,
        english_first: bool = False,
        thai_typewriter: bool = True,
    ):
        if self.game_over:
            return

        if english_first:
            # typing (EN) ก่อน
            if not self.en_typing_finished:
                self.en_char_index, self.displayed_en, self.en_typing_finished = typewriter_step(
                    self.question_en, self.en_char_index, type_speed, dt
                )

            # typing (TH) หลังจาก EN เสร็จ
            if self.en_typing_finished and (not self.typing_finished):
                if thai_typewriter:
                    self.char_index, self.displayed_th, self.typing_finished = typewriter_step(
                        self.question_th, self.char_index, type_speed, dt
                    )
                else:
                    self.char_index = float(len(self.question_th))
                    self.displayed_th = self.question_th
                    self.typing_finished = True
        else:
            # typing (TH) ก่อน
            if not self.typing_finished:
                if thai_typewriter:
                    self.char_index, self.displayed_th, self.typing_finished = typewriter_step(
                        self.question_th, self.char_index, type_speed, dt
                    )
                else:
                    self.char_index = float(len(self.question_th))
                    self.displayed_th = self.question_th
                    self.typing_finished = True

            # typing (EN) หลังจาก TH เสร็จ
            if self.typing_finished and (not self.en_typing_finished):
                self.en_char_index, self.displayed_en, self.en_typing_finished = typewriter_step(
                    self.question_en, self.en_char_index, type_speed, dt
                )

        # auto-next หลังพิมพ์เสร็จครบเวลา (ถ้ายังไม่ตอบ)
        if self.typing_finished and self.en_typing_finished:
            self.wait_timer += dt
            if self.wait_timer >= wait_duration:
                # ถ้าไม่ตอบภายในเวลา -> นับเป็นตอบผิด และส่ง feedback
                if not self.answered_this_question:
                    self.wrong_count += 1
                    self.pending_feedback = "หมดเวลา"
                    self.pending_feedback_kind = "timeout"

                    if self.wrong_count >= self.max_wrong:
                        self.game_over = True
                        return

                self.go_next_question()
