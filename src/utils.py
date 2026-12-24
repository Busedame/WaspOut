import pygame

def get_cursor_pos(camera):
	cursor_pos = pygame.math.Vector2(pygame.mouse.get_pos())
	cursor_pos.x += camera.offset_x
	cursor_pos.y += camera.offset_y
	return cursor_pos