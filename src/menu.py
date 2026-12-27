import pygame
from ui import UIButton, UITextBox

class Menu():
	def __init__(self):

		######################
		### SINGLE OBJECTS ###
		######################
		#self.press_space = Prop('press_space', 320, 330, 1)
		self.logo = UITextBox('logo', 180, 240, 1)
		self.button_start_game = UIButton('start_game', 460, 150, 1)
		self.button_how_to_play = UIButton('how_to_play', 460, 210, 1)
		self.button_credits = UIButton('credits', 460, 270, 1)
		self.button_exit_game = UIButton('exit_game', 460, 330, 1)
		self.button_back_to_main_menu = UIButton('back_to_main_menu', 320, 430, 1)
		self.how_to_play_header = UITextBox('how_to_play_header', 320, 50, 2)
		self.how_to_play = UITextBox('how_to_play', 320, 250, 1)
		self.credits_header = UITextBox('credits_header', 320, 50, 2)
		self.credits = UITextBox('credits', 320, 250, 1)

		###############
		### GROUPS ####
		###############

		# All menu buttons
		self.main_menu_buttons = pygame.sprite.Group(
			self.button_start_game,
			self.button_how_to_play,
			self.button_credits,
			self.button_exit_game
		)

		# Main menu
		self.main_menu = pygame.sprite.Group(
			self.logo,
			self.main_menu_buttons
		)

		# "How to play" view
		self.view_how_to_play = pygame.sprite.Group(
			self.how_to_play_header,
			self.how_to_play,
			self.button_back_to_main_menu
		)

		# "Credits" view
		self.view_credits = pygame.sprite.Group(
			self.credits_header,
			self.credits,
			self.button_back_to_main_menu
		)

		#####################
		### CURRENT VIEW ####
		#####################

		# The different views in menu
		self.current_view = "main"
	
	def handle_menu(self, key_pressed):
		if self.current_view == "main":
			return self.handle_main_menu(key_pressed)
		elif self.current_view == "how_to_play":
			return self.handle_how_to_play_menu(key_pressed)
		elif self.current_view == "credits":
			return self.handle_credits_menu(key_pressed)

	
	def handle_main_menu(self, key_pressed):
		for button in self.main_menu_buttons:
			if button.check_collision(key_pressed):
				if button.name == 'start_game':
					return "start"
				elif button.name == 'how_to_play':
					self.current_view = "how_to_play"
					return None
				elif button.name == "credits":
					self.current_view = "credits"
					return None
				elif button.name == 'exit_game':
					return "quit"
	
	def handle_how_to_play_menu(self, key_pressed):
		if self.button_back_to_main_menu.check_collision(key_pressed):
			self.current_view = "main"
			return None
	
	def handle_credits_menu(self, key_pressed):
		if self.button_back_to_main_menu.check_collision(key_pressed):
			self.current_view = "main"
			return None

	def draw(self, screen):
		if self.current_view == "main":
			group = self.main_menu
		elif self.current_view == "how_to_play":
			group = self.view_how_to_play
		elif self.current_view == "credits":
			group = self.view_credits

		for sprite in group:
			screen.blit(sprite.image, sprite.rect)
