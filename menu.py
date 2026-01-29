from UI import Text, Button

class Menu:
    def __init__(self, screen):
        self.screen = screen
        self.text = Text()
        w, h = screen.get_size()
        self.btn_go_trueorfalse = Button("assets/images/icons/arrow_circle_right.png" , 1)
        self.time = 0
        self.set_time = 0
        self.s = 0
        self.go_scene = False
        self.number = 0
        self.name_scene = "menu"

    def run(self, dt):
        self.time += dt
        self.set_time += dt
        if self.set_time > 0.1:
            self.set_time = 0
            self.s = self.time

        self.text.draw(self.screen, "MENU", (0.5, 0.36), 200, color="red", center=True)
        self.text.draw(self.screen, str(self.s)[:5], (0.5, 0.58), 160, color="red", center=True)


        self.btn_go_trueorfalse.update(self.screen.get_size(), .5, .76)
        self.btn_go_trueorfalse.draw(self.screen)
    def event_btn_trueorfalse(self, event):
        if self.btn_go_trueorfalse.handle_event(event):
            return "true_or_false"
    