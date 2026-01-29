import sys

import pygame

from intro_game import IntroGame
from scene import Scene


BASE_W, BASE_H = 1280, 720
KEY_FULLSCREEN = pygame.K_f


def main():
    pygame.init()

    screen = pygame.display.set_mode((BASE_W, BASE_H), pygame.RESIZABLE)
    pygame.display.set_caption("International Language Day")
    clock = pygame.time.Clock()

    fullscreen = False
    running = True

    state = "intro"  # "intro" | "game"
    intro = IntroGame(screen)
    scene = None

    while running:
        dt = clock.tick(60) / 1000.0

        # keep current screen reference (scene may replace display surface during score save)
        if state == "game" and scene is not None:
            screen = scene.screen
        else:
            intro.screen = screen

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break
            if event.type == pygame.VIDEORESIZE and (not fullscreen):
                screen = pygame.display.set_mode((event.w, event.h), pygame.RESIZABLE)
                continue
            if event.type == pygame.KEYDOWN and event.key == KEY_FULLSCREEN:
                fullscreen = not fullscreen
                screen = (
                    pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                    if fullscreen
                    else pygame.display.set_mode((BASE_W, BASE_H), pygame.RESIZABLE)
                )
                continue

            if state == "intro":
                if intro.handle_event(event):
                    scene = Scene(screen)
                    scene.begin_countdown()
                    state = "game"
            elif state == "game" and scene is not None:
                scene.handle_event(event)

        # -------- Update/Draw --------
        if state == "intro":
            intro.run(dt)
        else:
            scene.draw_background(screen)
            scene.console()
            scene.gesture_manager(dt)
            scene.update_quiz(dt)
            scene.monitor_hand_pose(screen)
            scene.draw_quiz()

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
