import pygame
from debug import debug
from game import Game

# Window width and height
window_width = 640
window_height = 480

# Window init and settings
screen = pygame.display.set_mode((window_width, window_height), vsync=1)
pygame.display.set_caption('Wasp out!')
result = None

# This loop is running as long as game is not quit.
# Upon restart (for now, only when time runs out), a new game object is created and everything is initialized from beginning.
while True:
	# Creates new game object
	game = Game(window_width, window_height, screen, result)
	result = game.run()

	if result != "restart" and result != "go_to_menu":
		break

# Quits pygame module
pygame.quit()