import os
from dataclasses import dataclass

import numpy as np
import pygame


@dataclass(frozen=True)
class Segment:
	start: int
	end: int


def _segments(mask: np.ndarray) -> list[Segment]:
	"""Return contiguous True segments as (start, end) inclusive."""
	segments: list[Segment] = []
	start: int | None = None

	for i, value in enumerate(mask.tolist()):
		if value and start is None:
			start = i
		elif (not value) and start is not None:
			segments.append(Segment(start, i - 1))
			start = None

	if start is not None:
		segments.append(Segment(start, len(mask) - 1))

	return segments


def load_sprite_sheet(path: str) -> pygame.Surface:
	if not os.path.exists(path):
		raise FileNotFoundError(f"Sprite sheet not found: {path}")
	sheet = pygame.image.load(path)
	# convert_alpha() requires an active video mode; fall back gracefully for headless usage.
	try:
		if pygame.display.get_init() and pygame.display.get_surface() is not None:
			sheet = sheet.convert_alpha()
	except pygame.error:
		pass
	return sheet


def auto_slice_by_transparency(sheet: pygame.Surface) -> tuple[list[pygame.Surface], list[pygame.Rect]]:
	"""Auto-slice frames by detecting fully transparent separator rows/cols.

	Works best when frames are laid out in a grid with transparent gaps between them.
	"""
	alpha = pygame.surfarray.array_alpha(sheet)  # (w, h)
	alpha_hw = alpha.T  # (h, w)
	nonempty_rows = (alpha_hw > 0).any(axis=1)
	nonempty_cols = (alpha_hw > 0).any(axis=0)

	row_bands = _segments(nonempty_rows)
	col_bands = _segments(nonempty_cols)

	frames: list[pygame.Surface] = []
	rects: list[pygame.Rect] = []
	for row in row_bands:
		for col in col_bands:
			# Filter out intersections that are actually empty (possible with irregular sheets).
			if not (alpha_hw[row.start : row.end + 1, col.start : col.end + 1] > 0).any():
				continue

			rect = pygame.Rect(col.start, row.start, col.end - col.start + 1, row.end - row.start + 1)
			frames.append(sheet.subsurface(rect).copy())
			rects.append(rect)

	return frames, rects


def _fit_scale(src_w: int, src_h: int, max_w: int, max_h: int) -> float:
	if src_w <= 0 or src_h <= 0:
		return 1.0
	return min(max_w / src_w, max_h / src_h)


def pixel_art_blur(surface: pygame.Surface, block_size: int = 8, blur: bool = False) -> pygame.Surface:
	"""Turn a surface into a pixel-art style image.

	Technique:
	- Downscale to a tiny resolution (optionally with smoothscale for blur)
	- Upscale back with nearest-neighbor (scale) to keep hard pixel edges
	"""
	if block_size <= 1:
		return surface

	w, h = surface.get_size()
	if w <= 1 or h <= 1:
		return surface

	small_w = max(1, w // block_size)
	small_h = max(1, h // block_size)

	if blur:
		small = pygame.transform.smoothscale(surface, (small_w, small_h))
	else:
		small = pygame.transform.scale(surface, (small_w, small_h))

	return pygame.transform.scale(small, (w, h))


def pixel_art_to_target_height(surface: pygame.Surface, target_height: int = 96, blur: bool = False) -> pygame.Surface:
	"""Pixelate by downscaling to a fixed target height, then upscaling with nearest-neighbor."""
	if target_height <= 1:
		return surface

	w, h = surface.get_size()
	if w <= 1 or h <= 1:
		return surface

	# If target height is >= current height, no pixelation is needed.
	if target_height >= h:
		return surface

	scale = target_height / h
	small_w = max(1, int(w * scale))
	small_h = max(1, int(h * scale))

	if blur:
		small = pygame.transform.smoothscale(surface, (small_w, small_h))
	else:
		small = pygame.transform.scale(surface, (small_w, small_h))

	return pygame.transform.scale(small, (w, h))


def pixel_perfect_fit(surface: pygame.Surface, max_w: int, max_h: int) -> tuple[pygame.Surface, str]:
	"""Pixel-perfect fit using integer downscale/upscale (nearest-neighbor only).

	- If the sprite is smaller than the target, it upscales by an integer factor.
	- If the sprite is larger, it first downscales by an integer divisor, then upscales.
	"""
	w, h = surface.get_size()
	if w <= 0 or h <= 0 or max_w <= 0 or max_h <= 0:
		return surface, "pp: n/a"

	# If already fits, just do integer upscale.
	if w <= max_w and h <= max_h:
		scale_up = max(1, min(max_w // w, max_h // h))
		if scale_up == 1:
			return surface, "pp: 1x"
		scaled = pygame.transform.scale(surface, (w * scale_up, h * scale_up))
		return scaled, f"pp: {scale_up}x"

	# Too large: integer downscale divisor, then integer upscale.
	div_w = (w + max_w - 1) // max_w
	div_h = (h + max_h - 1) // max_h
	divisor = max(1, div_w, div_h)
	base_w = max(1, w // divisor)
	base_h = max(1, h // divisor)
	base = pygame.transform.scale(surface, (base_w, base_h))

	scale_up = max(1, min(max_w // base_w, max_h // base_h))
	scaled = pygame.transform.scale(base, (base_w * scale_up, base_h * scale_up))
	return scaled, f"pp: /{divisor} then {scale_up}x"


def main() -> None:
	pygame.init()
	pygame.display.set_caption("Sprite Sheet Animation Demo")
	clock = pygame.time.Clock()

	base_dir = os.path.dirname(os.path.abspath(__file__))
	sheet_path = os.path.join(base_dir, "sprite_sheet_example.png")

	window_w, window_h = 1000, 600
	screen = pygame.display.set_mode((window_w, window_h))
	font = pygame.font.SysFont(None, 22)

	def reload_assets() -> tuple[pygame.Surface, list[pygame.Surface], list[pygame.Rect]]:
		sheet_surface = load_sprite_sheet(sheet_path)
		frames_list, rects_list = auto_slice_by_transparency(sheet_surface)
		if not frames_list:
			raise RuntimeError(
				"Auto-slice found 0 frames. The sheet may not have transparent separators. "
				"Try a fixed grid slicing method instead."
			)
		return sheet_surface, frames_list, rects_list

	sheet, frames, frame_rects = reload_assets()

	idx = 0
	paused = False
	show_debug = True
	anim_fps = 12
	time_accum = 0.0
	# "No filter" like Unity Point filtering: use nearest-neighbor scaling (pygame.transform.scale).
	# Pixel effect is optional; blur is disabled by default.
	pixel_effect = True
	pixel_blur = False
	pixel_block_size = 10
	pixel_mode = "block"  # "block" | "target_height" | "perfect"
	pixel_target_height = 96

	running = True
	while running:
		dt = clock.tick(60) / 1000.0
		time_accum += dt

		for event in pygame.event.get():
			if event.type == pygame.QUIT:
				running = False
			elif event.type == pygame.KEYDOWN:
				if event.key in (pygame.K_ESCAPE, pygame.K_q):
					running = False
				elif event.key == pygame.K_SPACE:
					paused = not paused
					time_accum = 0.0
				elif event.key == pygame.K_d:
					show_debug = not show_debug
				elif event.key == pygame.K_r:
					sheet, frames, frame_rects = reload_assets()
					idx = 0
					time_accum = 0.0
				elif event.key == pygame.K_p:
					pixel_effect = not pixel_effect
				elif event.key == pygame.K_b:
					pixel_blur = not pixel_blur
				elif event.key == pygame.K_m:
					if pixel_mode == "block":
						pixel_mode = "target_height"
					elif pixel_mode == "target_height":
						pixel_mode = "perfect"
					else:
						pixel_mode = "block"
				elif event.key == pygame.K_LEFTBRACKET:
					if pixel_mode == "block":
						pixel_block_size = max(2, pixel_block_size - 1)
					else:
						pixel_target_height = max(16, pixel_target_height - 8)
				elif event.key == pygame.K_RIGHTBRACKET:
					if pixel_mode == "block":
						pixel_block_size = min(64, pixel_block_size + 1)
					else:
						pixel_target_height = min(400, pixel_target_height + 8)
				elif event.key == pygame.K_UP:
					anim_fps = min(60, anim_fps + 1)
				elif event.key == pygame.K_DOWN:
					anim_fps = max(1, anim_fps - 1)
				elif event.key == pygame.K_RIGHT and paused:
					idx = (idx + 1) % len(frames)
				elif event.key == pygame.K_LEFT and paused:
					idx = (idx - 1) % len(frames)

		if (not paused) and anim_fps > 0:
			frame_time = 1.0 / anim_fps
			while time_accum >= frame_time:
				time_accum -= frame_time
				idx = (idx + 1) % len(frames)

		screen.fill((18, 18, 22))

		# Left: animated sprite
		frame = frames[idx]
		left_area = pygame.Rect(20, 20, 460, 560)
		pygame.draw.rect(screen, (40, 40, 50), left_area, border_radius=10)

		scale = _fit_scale(frame.get_width(), frame.get_height(), left_area.width, left_area.height)
		display_size = (max(1, int(frame.get_width() * scale)), max(1, int(frame.get_height() * scale)))
		# Nearest-neighbor scaling (no smoothing)
		if pixel_mode == "perfect":
			frame_scaled, pp_info = pixel_perfect_fit(frame, left_area.width, left_area.height)
			pixel_info = pp_info
		else:
			frame_scaled = pygame.transform.scale(frame, display_size)
			if pixel_effect:
				if pixel_mode == "block":
					frame_scaled = pixel_art_blur(frame_scaled, block_size=pixel_block_size, blur=pixel_blur)
				else:
					frame_scaled = pixel_art_to_target_height(frame_scaled, target_height=pixel_target_height, blur=pixel_blur)
			pixel_info = f"mode: {pixel_mode}"
		frame_pos = frame_scaled.get_rect(center=left_area.center)
		screen.blit(frame_scaled, frame_pos)

		# Right: sprite sheet preview (debug)
		if show_debug:
			right_area = pygame.Rect(520, 20, 460, 560)
			pygame.draw.rect(screen, (40, 40, 50), right_area, border_radius=10)

			preview_scale = _fit_scale(
				sheet.get_width(),
				sheet.get_height(),
				right_area.width - 20,
				right_area.height - 60,
			)
			preview_size = (
				max(1, int(sheet.get_width() * preview_scale)),
				max(1, int(sheet.get_height() * preview_scale)),
			)
			sheet_scaled = pygame.transform.scale(sheet, preview_size)
			sheet_pos = sheet_scaled.get_rect(midtop=(right_area.centerx, right_area.top + 12))
			screen.blit(sheet_scaled, sheet_pos)

			# Highlight current frame rect on preview
			if 0 <= idx < len(frame_rects):
				src = frame_rects[idx]
				highlight = pygame.Rect(
					sheet_pos.left + int(src.x * preview_scale),
					sheet_pos.top + int(src.y * preview_scale),
					max(1, int(src.width * preview_scale)),
					max(1, int(src.height * preview_scale)),
				)
				pygame.draw.rect(screen, (255, 220, 90), highlight, 2)

			info_lines = [
				f"frames: {len(frames)}",
				f"anim fps: {anim_fps}",
				f"paused: {paused}",
				f"pixel: {pixel_effect} | blur: {pixel_blur} | {pixel_info} | block: {pixel_block_size} | th: {pixel_target_height}",
				"keys: SPACE pause | UP/DOWN fps | LEFT/RIGHT step (paused) | D debug | R reload | P pixel | M mode | B blur | [ ] adjust | ESC quit",
			]
			y = right_area.bottom - 44
			for line in info_lines:
				text = font.render(line, True, (220, 220, 230))
				screen.blit(text, (right_area.left + 12, y))
				y += 18
		else:
			info = (
				f"frames: {len(frames)} | anim fps: {anim_fps} | paused: {paused} | "
				f"pixel: {pixel_effect} blur: {pixel_blur} mode: {pixel_mode} block: {pixel_block_size} th: {pixel_target_height} | (D = debug)"
			)
			text = font.render(info, True, (220, 220, 230))
			screen.blit(text, (20, 10))

		pygame.display.flip()

	pygame.quit()


if __name__ == "__main__":
	main()
