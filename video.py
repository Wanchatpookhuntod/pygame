import cv2
import pygame
import numpy as np

class Video:
    def __init__(self, screen):
        
        self.screen = screen
        self.width = 160
        self.height = 120
        self.cap = None
        
    def open_camera(self):
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
    def run(self):
        ret, frame = self.cap.read()
        if not ret:
            return None
        frame = cv2.resize(frame, (self.width, self.height), interpolation=cv2.INTER_AREA)
        return frame
    
    def frame_to_pygame(self, frame, pos:tuple):
        if frame is None:
            return
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb = np.rot90(rgb)  # ให้แกนตรงกับ pygame.surfarray
        cam_suffae = pygame.surfarray.make_surface(rgb)
        self.screen.blit(cam_suffae, pos)

    def close_camera(self):
        if self.cap != None:
            self.cap.release()

class VideoPixel:
    def __init__(self):
        self.width = 320
        self.height = 240
        self.cap = None
        
    def open_camera(self):
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,self.width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)

    def run(self):
        ret, frame = self.cap.read()
        if not ret:
            return None
        frame = cv2.resize(frame, (self.width, self.height), interpolation=cv2.INTER_AREA)
        return frame
    
    def frame_to_pygame(self, frame):
        if frame is None:
            return
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb = np.rot90(rgb)  # ให้แกนตรงกับ pygame.surfarray

        si = 7.5
        rgb = cv2.resize(rgb, (int(si *4), int(si * 6)),  interpolation=cv2.INTER_AREA)
        cam_suffae = pygame.surfarray.make_surface(rgb)
        return cam_suffae
    
    def close_camera(self):
        if self.cap != None:
            self.cap.release()
