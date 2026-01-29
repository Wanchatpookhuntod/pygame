import sys
import pygame
import manage_json as db
from UI import Text


def run_score_system(screen: pygame.Surface | None, current_game_score: int, *, fps: int = 60):
    """เปิดหน้าจอบันทึกคะแนน (login/register) แล้วบันทึก score ลง json.

    - ถ้า screen ถูกส่งเข้ามา จะใช้หน้าต่างเดิม
    - ถ้า screen เป็น None จะสร้างหน้าต่างใหม่
    """
    pygame.init()

    WIDTH, HEIGHT = 1280, 720
    # NOTE: pygame จะอัปเดตขนาดหน้าจอจริงก็ต่อเมื่อเรียก pygame.display.set_mode()
    # ดังนั้นหน้าจอที่ถูกส่งเข้ามา (จาก scene) ก็ต้องรองรับ VIDEORESIZE ด้วยเช่นกัน
    if screen is None:
        screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
        pygame.display.set_caption("Kids Learning - Login System")

    clock = pygame.time.Clock()

    text_tool = Text(W=1280, H=720)

    scene = "NAME"  # NAME, SUCCESS, HIGHSCORE
    return_scene = "NAME"
    user_name = ""
    error_msg = ""

    result_action: str | None = None

    hs_scroll_index = 0  # scroll in rows (0 = top)

    def compute_high_scores():
        rows = db.load_game_scores() or []
        parsed = []
        for r in rows:
            name = str(r.get("name", "")).strip()
            if not name:
                continue
            try:
                score = int(r.get("score", 0))
            except Exception:
                score = 0
            parsed.append((name, score))

        # sort: score desc, name asc
        parsed.sort(key=lambda x: (-x[1], x[0]))
        return parsed

    running = True
    while running:
        WIDTH, HEIGHT = screen.get_size()
        ratio = min(WIDTH / 1280, HEIGHT / 720)
        screen.fill((30, 30, 30))

        # High score button (available on every scene)
        hs_btn_w = max(220, int(320 * ratio))
        hs_btn_h = max(36, int(56 * ratio))
        hs_btn = pygame.Rect(0, 0, hs_btn_w, hs_btn_h)
        hs_btn.center = (int(WIDTH * 0.5), int(HEIGHT * 0.75))

        # Restart button (on score SUCCESS + on HIGHSCORE)
        if scene in ("SUCCESS", "HIGHSCORE"):
            restart_btn_w = max(220, int(320 * ratio))
            restart_btn_h = max(40, int(62 * ratio))
            restart_btn = pygame.Rect(0, 0, restart_btn_w, restart_btn_h)
            # y = 0.7 if scene == "HIGHSCORE" else 0.68
            restart_btn.center = (int(WIDTH * 0.5), int(HEIGHT * .86))
        else:
            restart_btn = pygame.Rect(0, 0, 0, 0)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit

            if event.type == pygame.VIDEORESIZE:
                screen = pygame.display.set_mode((event.w, event.h), pygame.RESIZABLE)

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if hs_btn.collidepoint(event.pos):
                    return_scene = scene
                    scene = "HIGHSCORE"
                    hs_scroll_index = 0

                if scene in ("SUCCESS", "HIGHSCORE") and restart_btn.collidepoint(event.pos):
                    result_action = "restart"
                    running = False

            # Mouse wheel (pygame2)
            if event.type == pygame.MOUSEWHEEL and scene == "HIGHSCORE":
                # event.y: +1 up, -1 down
                hs_scroll_index -= int(event.y) * 3

            # Mouse wheel (legacy buttons 4/5)
            if event.type == pygame.MOUSEBUTTONDOWN and scene == "HIGHSCORE":
                if event.button == 4:
                    hs_scroll_index -= 3
                elif event.button == 5:
                    hs_scroll_index += 3

            if event.type == pygame.KEYDOWN:
                error_msg = ""  # ล้างข้อความผิดพลาดเมื่อพิมพ์ใหม่

                if event.key == pygame.K_ESCAPE:
                    if scene == "HIGHSCORE":
                        scene = return_scene or "NAME"
                    else:
                        scene, user_name = "NAME", ""

                if event.key == pygame.K_RETURN:
                    if scene == "HIGHSCORE":
                        scene = return_scene or "NAME"
                        continue

                    if scene == "NAME" and user_name.strip():
                        # ไม่ต้องใช้รหัสผ่าน: มี user แล้วก็อัปเดต, ไม่มี user ก็สร้างใหม่ (password ว่าง)
                        user_data = db.get_user(user_name)
                        if user_data:
                            db.update_score(user_name, int(current_game_score))
                        else:
                            db.save_new_user(user_name, "", int(current_game_score))
                        db.append_game_score(user_name, int(current_game_score))
                        scene = "SUCCESS"

                    elif scene == "SUCCESS":
                        running = False

                elif event.key == pygame.K_BACKSPACE:
                    if scene == "NAME":
                        user_name = user_name[:-1]
                else:
                    if event.unicode and event.unicode.isprintable():
                        if scene == "NAME":
                            user_name += event.unicode

        titles = {
            "NAME": "ใส่ชื่อผู้ใช้งาน",
            "SUCCESS": "บันทึกคะแนนเรียบร้อยแล้ว!",
            "HIGHSCORE": "HIGH SCORE",
        }

        # Title
        text_tool.draw(screen, titles[scene], (0.5, 0.36), 50, color="white", center=True)

        if error_msg:
            text_tool.draw(screen, error_msg, (0.5, 0.32), 30, color=(255, 100, 100), center=True)

        if scene == "HIGHSCORE":
            # panel
            panel_w = max(520, int(800 * ratio))
            panel_h = max(260, int(360 * ratio))
            panel = pygame.Rect(0, 0, panel_w, panel_h)
            panel.center = (int(WIDTH * 0.5), int(HEIGHT * 0.50))
            pygame.draw.rect(screen, (20, 20, 20), panel, border_radius=max(8, int(16 * ratio)))
            pygame.draw.rect(screen, (255, 255, 255), panel, 2, border_radius=max(8, int(16 * ratio)))

            pad_x = max(12, int(24 * ratio))
            pad_y = max(10, int(18 * ratio))
            header_h = max(26, int(34 * ratio))
            row_h = max(22, int(30 * ratio))

            col_rank_x = panel.left + pad_x
            col_name_x = panel.left + pad_x + int(panel.w * 0.22)
            col_score_x = panel.right - pad_x

            header_y = panel.top + pad_y
            rows_y0 = header_y + header_h

            # rows viewport (clip)
            rows_view = pygame.Rect(panel.left + 2, rows_y0, panel.w - 4, panel.bottom - pad_y - rows_y0)

            rows = compute_high_scores()
            if not rows:
                text_tool.draw(screen, "ยังไม่มีคะแนน", (0.5, 0.50), 30, color="gray", center=True)
            else:
                # column headers (aligned)
                text_tool.draw(screen, "Rank", (col_rank_x / WIDTH, header_y / HEIGHT), 26, color=(185, 200, 195), align="left")
                text_tool.draw(screen, "Name", (col_name_x / WIDTH, header_y / HEIGHT), 26, color=(185, 200, 195), align="left")
                text_tool.draw(screen, "Score", (col_score_x / WIDTH, header_y / HEIGHT), 26, color=(185, 200, 195), align="right")

                max_rows = max(1, int(rows_view.h / row_h))
                max_scroll = max(0, len(rows) - max_rows)
                hs_scroll_index = max(0, min(int(hs_scroll_index), int(max_scroll)))

                # clip drawing to viewport
                prev_clip = screen.get_clip()
                screen.set_clip(rows_view)

                visible = rows[hs_scroll_index : hs_scroll_index + max_rows]
                for local_i, (name, score) in enumerate(visible, start=0):
                    global_rank = hs_scroll_index + local_i + 1
                    y = rows_y0 + local_i * row_h

                    # alternating row background (use global rank for consistent striping)
                    row_bg = pygame.Rect(panel.left + 2, y - int(2 * ratio), panel.w - 4, row_h)
                    if global_rank % 2 == 0:
                        pygame.draw.rect(screen, (28, 28, 28), row_bg)

                    text_tool.draw(screen, f"{global_rank}.", (col_rank_x / WIDTH, y / HEIGHT), 26, color="white", align="left")
                    text_tool.draw(screen, f"{name}", (col_name_x / WIDTH, y / HEIGHT), 26, color="white", align="left")
                    text_tool.draw(screen, f"{score}", (col_score_x / WIDTH, y / HEIGHT), 26, color="white", align="right")

                screen.set_clip(prev_clip)

            # restart button
            pygame.draw.rect(screen, (60, 60, 60), restart_btn, border_radius=max(8, int(14 * ratio)))
            pygame.draw.rect(screen, (255, 255, 255), restart_btn, 2, border_radius=max(8, int(14 * ratio)))
            text_tool.draw(screen, "เล่นใหม่", (restart_btn.centerx / WIDTH, restart_btn.centery / HEIGHT), 32, color="white", center=True)

            # text_tool.draw(screen, "เลื่อนด้วย scroll เมาส์ | ENTER/ESC เพื่อกลับ", (0.5, 0.66), 28, color=(150, 150, 150), center=True)

        elif scene != "SUCCESS":
            box_w = max(260, int(500 * ratio))
            box_h = max(40, int(80 * ratio))
            box_cx = int(WIDTH * 0.5)
            box_cy = int(HEIGHT * 0.48)
            input_box = pygame.Rect(0, 0, box_w, box_h)
            input_box.center = (box_cx, box_cy)
            pygame.draw.rect(screen, (255, 255, 255), input_box, 2, border_radius=max(6, int(15 * ratio)))

            display_text = user_name

            # Input value (left aligned inside the box)
            text_tool.draw(
                screen,
                display_text,
                ((input_box.x + int(20 * ratio)) / WIDTH, (input_box.y + int(10 * ratio)) / HEIGHT),
                60,
                color=(0, 255, 100),
                center=False,
            )

            text_tool.draw(screen, "กด ENTER เพื่อตกลง | ESC เพื่อล้างชื่อ", (0.5, 0.58), 30, color=(150, 150, 150), center=True)
        else:
            # SUCCESS
            pygame.draw.rect(screen, (60, 60, 60), restart_btn, border_radius=max(8, int(14 * ratio)))
            pygame.draw.rect(screen, (255, 255, 255), restart_btn, 2, border_radius=max(8, int(14 * ratio)))
            text_tool.draw(screen, "เล่นใหม่", (restart_btn.centerx / WIDTH, restart_btn.centery / HEIGHT), 32, color="white", center=True)

            text_tool.draw(screen, "กด ENTER เพื่อกลับ", (0.5, 0.58), 30, color=(150, 150, 150), center=True)

        # draw high score button (skip on HIGHSCORE to reduce clutter)
        if scene != "HIGHSCORE":
            pygame.draw.rect(screen, (60, 60, 60), hs_btn, border_radius=max(8, int(14 * ratio)))
            pygame.draw.rect(screen, (255, 255, 255), hs_btn, 2, border_radius=max(8, int(14 * ratio)))
            text_tool.draw(screen, "ดู High Score", (hs_btn.centerx / WIDTH, hs_btn.centery / HEIGHT), 30, color="white", center=True)

        pygame.display.flip()
        clock.tick(fps)

    return screen, result_action


if __name__ == "__main__":
    run_score_system(None, 100)
    pygame.quit()
    sys.exit()