import pygame

from UI import Text, Button, Image


class IntroGame:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.text = Text()

        # Background
        self.bg_image = pygame.image.load("assets/images/it.png").convert()
        self._bg_scaled = None
        self._bg_last_size = None

        # Reuse existing icon asset as a start button
        self.btn_start = Button("assets/images/icons/arrow_circle_right.png", scale=1.3)

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Return True when user presses Start."""
        return self.btn_start.handle_event(event)

    def run(self, dt: float):
        _ = dt
        # draw background (fit to window)
        size = self.screen.get_size()
        if self._bg_scaled is None or self._bg_last_size != size:
            self._bg_scaled = pygame.transform.scale(self.bg_image, size)
            self._bg_last_size = size
        self.screen.blit(self._bg_scaled, (0, 0))

        self.text.draw(self.screen, "International", (0.5, 0.26), 120, color="white", center=True, outline=5)
        self.text.draw(self.screen, "Language Day", (0.5, 0.38), 120, color="white", center=True, outline=5)
        self.text.draw(self.screen, "กดปุ่มเพื่อเริ่มเกม", (0.5, 0.52), 44, color="lightgreen", center=True, outline=2)

        self.btn_start.update(self.screen.get_size(), 0.5, 0.72)
        self.btn_start.draw(self.screen)
        self.text.draw(self.screen, "START", (0.5, 0.84), 54, color="yellow", center=True, outline=2)
