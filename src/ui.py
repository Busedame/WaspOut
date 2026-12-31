import pygame
from sprite import Sprite
from entity import Enemy

class UI(Sprite):
	def __init__(self, background, x, y, scalar):
		super().__init__(f'img/UI/{background}.png', x, y, scalar)

		# Initialize font module
		pygame.font.init()

		# Text
		self.text_font = pygame.font.SysFont("Arial", 10)
		self.text = None

class UITextBox(Sprite):
	def __init__(self, textbox, x, y, scalar):
		super().__init__(f'img/UI/{textbox}.png', x, y, scalar)


class UIButton(Sprite):
	def __init__(self, button, x, y, scalar):
		super().__init__(f'img/UI/buttons/{button}.png', x, y, scalar)
		
		self.name = button
		self.hovered = False
		self.original_image = self.image
		self.collision_image = pygame.image.load(f'img/UI/buttons/{button}_collision.png').convert_alpha()

	def hover(self):
		self.image = self.collision_image
		self.hovered = True
	
	def no_hover(self):
		self.image = self.original_image
		self.hovered = False

	def check_collision(self, key_pressed):
		pos = pygame.mouse.get_pos()
		if self.rect.collidepoint(pos):
			self.hover()
			if key_pressed == True:
				self.no_hover()
				return True
		else:
			self.no_hover()
		return False

class UIInventory(UI):

	# Reference to inventory to keep track of what is in inventory
	inventory: pygame.sprite.Group

	def __init__(self, background, x, y, scalar):
		super().__init__(background, x, y, scalar)

	
	# For debugging purposes
	def print_items(self):
		print("ITEMS IN INVENTORY:")
		for item in self.inventory:
			print(item.name)

	# Draws inventory boxes depending on how many items are present
	# Also assigns correct index to each item
	def draw(self, screen):
		
		# Used to evenly distribute the inventory slots dynamically
		item_pos_x_offset = 0

		# Index the inventory items
		index = len(self.inventory)

		for item in self.inventory:
			
			# Create text based on index value
			self.text = self.text_font.render(f'{index}', True, (255, 255, 255))

			# Render inventory slot image, item image and index text.
			screen.blit(self.image, (self.rect.x - item_pos_x_offset, self.rect.y))
			screen.blit(item.image, (self.rect.x - item_pos_x_offset, self.rect.y))
			screen.blit(self.text, (self.rect.right - 6 - item_pos_x_offset, self.rect.bottom - 10))

			# Increase offset to place next slot correctly
			item_pos_x_offset += self.rect.w

			# Update index and also store in corresponding item
			item.index = index
			index -= 1

	# Returns the item's inventory slot position on the screen
	def get_item_pos_on_screen(self, item, camera):
		slots_to_left = len(self.inventory) - item.index
		pos = pygame.Vector2(self.rect.x - slots_to_left * self.rect.w, self.rect.y)
		pos.x += camera.offset_x
		pos.y += camera.offset_y
		return pos

class UIScore(UI):

	def __init__(self, background, x, y, scalar, player):

		super().__init__(background, x, y, scalar)
		# Initialize font module
		pygame.font.init()

		# Text
		self.text_font = pygame.font.SysFont("Arial", 20, True)
		self.text = None
		self.color = (238, 170, 0)

		self.player = player
	
	def draw(self, screen):
		#screen.blit(self.image, (self.rect.x, self.rect.y))
		self.text = self.text_font.render(f'Wasps removed: {self.player.score}', True, self.color)
		rect = self.text.get_rect(topleft=(10, 10))
		screen.blit(self.text, rect)

class UISmallTimer(UI):
	def __init__(self, background, x, y, scalar, duration, event_nbr):

		super().__init__(background, x, y, scalar)
		self.duration = duration
		self.counter = self.duration
		self.event = pygame.USEREVENT+event_nbr
		pygame.time.set_timer(self.event, 1000)

	def update(self):
		self.counter -= 1
		if self.counter == 0:
			pygame.time.set_timer(self.event, 0)
	
	def reset_timer(self):
		self.counter = self.duration
		pygame.time.set_timer(self.event, 1000)

class UITimer(UI):
	def __init__(self, background, x, y, scalar):

		super().__init__(background, x, y, scalar)
		# Initialize font module
		pygame.font.init()

		# Text
		self.font = pygame.font.SysFont("Arial", 40, True)
		self.lvls = [60, 61, 101, 21]
		self.lvl = 0
		self.counter = self.lvls[self.lvl]
		self.default_color = (238, 170, 0)
		self.color_danger = (255, 0, 0)
		self.color = self.default_color
		self.text = self.font.render(str(self.counter), True, self.color)

		# Event
		self.event = pygame.USEREVENT+1
		#pygame.time.set_timer(self.event, 1000)
	
	def update(self):
		self.counter -= 1
		if self.counter <= 5:
			self.color = self.color_danger
		self.text = self.font.render(str(self.counter), True, self.color)
		if self.counter == 0:
			pygame.time.set_timer(self.event, 0)
		
	def start_new_level(self):
		previous_lvl = self.counter
		self.lvl += 1
		self.counter = self.lvls[self.lvl] + previous_lvl
		self.color = self.default_color
		pygame.time.set_timer(self.event, 1000)
		self.update()
	
	def draw(self, screen):
		rect = self.text.get_rect(topright=(screen.get_width() - 10, 10))
		screen.blit(self.text, rect)

class UIInteractionBox(UI):
	def __init__(self, background, x, y, scalar):
		super().__init__(background, x, y, scalar)

	# Interaction box action
	def action(self, player, action_type, target):

		# Gap between player and box
		gap = 50

		self.rect.centerx = player.rect.centerx
		self.rect.y = player.rect.top - gap

		# For picking up an item
		if action_type == 'pick up':
			self.pick_up(player, target)
		# For opening/closing a window
		elif action_type == 'openable':
			self.window(player, target)

	# Interaction box -> handle pick up item.
	def pick_up(self, player, item):
		if not item.picked_up:
			self.text = self.text_font.render(f'pick up {item.name}: e', True, (255, 255, 255))
		else:
			self.text = None

	# Interaction box -> handle open or close window.
	def window(self, player, target):
		if not target.opened:
			self.text = self.text_font.render(f'open {target.name}: e', True, (255, 255, 255))
		else:
			self.text = self.text_font.render(f'close {target.name}: e', True, (255, 255, 255))

	# Super class (Sprite) instance draws the textbox
	# UI class (self) instance draws the text
	def draw(self, screen, camera):
		if self.text is not None:
			super().draw(screen, camera)
			text_rect = self.text.get_rect(center=self.rect.center)
			screen.blit(self.text, (text_rect.x - camera.offset_x, text_rect.y - camera.offset_y))
			self.text = None