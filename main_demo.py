import pygame
import sys
from gestur_reg_game import Gesture, video_capture
from video import Video, Gesture



pygame.init()
screen = pygame.display.set_mode((800, 600))


class StartScene:
    def __init__(self, screen):
        self.screen = screen
        self.run_scene = False

    def run(self):
        self.run_scene = True
        self.screen.fill((0, 0, 255))
        font = pygame.font.SysFont(None, 36)
        text = font.render("PRESS ANY KEY TO START ...", True, (255, 255, 255))
        self.screen.blit(text, ((300 // 2) - (text.get_width() // 2), 300))

# class Video:
#     def __init__(self, screen):
#         self.screen = screen
#         self.v = None
#         self.running = False

#     def start(self):
#         if not self.running:
#             self.v = video_capture()
#             self.running = True
#             print("open camera")

#     def run(self):
#         if not self.running:
#             return
#         frame = self.v.read()
#         cam_surface = self.v.frame_to_pygame_surface(frame)
#         self.screen.blit(cam_surface, (20, 20))

#     def stop(self):
#         if self.running:
#             self.v.release()
#             self.running = False
#             print("close camera")

v = Video(screen)
startscene = StartScene(screen)
gusture = Gesture()


start = True
current_scene = "menu"
prev_scene = None

while start:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            start = False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_1:
                current_scene = "video"
            if event.key == pygame.K_UP:
                current_scene = "menu"

    # ตรวจว่า scene เปลี่ยนหรือไม่
    if current_scene != prev_scene:
        if prev_scene == "video":
            v.close_camera()
        if current_scene == "video":
            v.open_camera()

        prev_scene = current_scene

    # วาด scene
    screen.fill((0, 0, 0))

    if current_scene == "video":
        frame = v.run()
        v.frame_to_pygame(frame, (20,20))
        print(gusture.recognit(frame))
        
    elif current_scene == "menu":
        startscene.run()
        

    pygame.display.flip()


sys.exit()
pygame.quit()