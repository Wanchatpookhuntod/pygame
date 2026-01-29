import pygame
import sys
from UI import Text, Image

pygame.init()
screen = pygame.display.set_mode((1280, 720), pygame.RESIZABLE)
clock = pygame.time.Clock() # เพิ่ม clock เพื่อคุม FPS

# โหลดภาพพร้อมใช้ convert_alpha เพื่อประสิทธิภาพ
moninter  = pygame.image.load("assets/images/pose_hand.png").convert_alpha()

def sprite_sheet(sheet, frame_x, frame_y, width, height):
    rect = pygame.Rect(frame_x, frame_y, width, height)
    image = sheet.subsurface(rect).copy()
    return image


def sprite_sheet_base(sheet, frame_x, frame_y, width, height):
    rect = pygame.Rect(frame_x, frame_y, width, height)
    image = sheet.subsurface(rect)
    return image

# console_sheet = [0, 23, 230, 47]
# console = sprite_sheet(load_image_console, *console_sheet)

# hp3_sheet = [0, 14, 26, 6]
# hp3 = sprite_sheet(load_image_console, *hp3_sheet)

# hp2_sheet = [0, 7, 18, 6]
# hp2 = sprite_sheet(load_image_console, *hp2_sheet)

# hp1_sheet = [0, 0, 9, 6]
# hp1 = sprite_sheet(load_image_console, *hp1_sheet)


# # 3. วาดลงบน console (พิกัด Y ต้องไม่เกิน 47)
# # สมมติว่าอยากให้วางไว้แถวๆ ตรงกลางแนวตั้ง ลองใช้ Y = 20
# console.blit(hp1, (94, 30)) 
# console.blit(hp2, (94, 30)) 
# console.blit(hp3, (94, 30)) 

# btn_reset_sheet = [27, 0, 12, 12]
# btn_scene_sheet = [40, 0, 12, 12]
# btn_stop_sheet = [53, 0, 12, 12]
# btn_next_sheet = [66, 0, 12, 12]

# btn_reset = sprite_sheet(load_image_console, *btn_reset_sheet)
# btn_scene = sprite_sheet(load_image_console, *btn_scene_sheet)
# btn_stop = sprite_sheet(load_image_console, *btn_stop_sheet)
# btn_next = sprite_sheet(load_image_console, *btn_next_sheet)

# console.blit(btn_reset, (133, 25)) 
# console.blit(btn_scene, (155, 25)) 
# console.blit(btn_stop, (177, 25)) 
# console.blit(btn_next, (199, 25)) 

pose_vitory = 0, 0, 74, 74
pose_pointing_up = 75, 0, 74, 74


pose_thumb_up = 0, 74, 74, 74
pose_thumb_down = 76, 74, 74, 74
pose_iloveyou = 153, 74, 74, 74
pose_open_palm = 228, 74, 74, 74
pose_closed_fist = 304, 74, 74, 74

pose_stand = 318 , 18, 380 - 318, 74 - 18

vitory = sprite_sheet_base(load_image, *pose_vitory)
ILoveYou = sprite_sheet_base(load_image, *pose_iloveyou)
Pointing_Up = sprite_sheet_base(load_image, *pose_pointing_up)
Closed_fist = sprite_sheet_base(load_image, *pose_closed_fist)
stand = sprite_sheet_base(load_image, *pose_stand)

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    screen.fill((0, 0, 0))
    

    # วาด console ที่ประกอบเสร็จแล้วลงบนหน้าจอหลัก
    screen.blit(stand, (0, 0))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()