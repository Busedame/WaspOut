import pygame
from sprite import Sprite

class Item(Sprite):
	def __init__(self, item_name, x, y, scalar, player):
		super().__init__(f'img/Items/{item_name}.png', x, y, scalar)
		self.player = player # Player instance
		self.name = item_name # Name of item

class ItemLadder(Item):
	def __init__(self, item_name, x, y, scalar, player):
		super().__init__(item_name, x, y, scalar, player)

		# Hitbox: middle 50% of ladder width (to make the player more realistically moving in ladder).
		# pygame.Rect(left, top, width, height)
		self.hitbox = pygame.Rect(
			self.rect.centerx - self.rect.width // 2.5, # // means forced integer divison -> so no remainder
			self.rect.top,
			self.rect.width // 2,
			self.rect.height
		)

# Used for items that can be stored in inventory
class ItemInventory(Item):
	def __init__(self, item_name, x, y, scalar, player):
		super().__init__(item_name, x, y, scalar, player)

		# Boolean to check if item is currently picked up by player
		self.picked_up = False

		# Index in inventory (valid from 1).
		self.index = 0

		# Cursor image for this item
		self.cursor = pygame.cursors.Cursor((0, 0), self.image)

		self.rotated = False

		# Cursor image for collision
		collision_img = pygame.image.load(f'img/Items/{item_name}_collision.png').convert_alpha()
		self.collision_image = pygame.transform.scale(collision_img, (int(collision_img.get_width() * scalar), (int(collision_img.get_height() * scalar))))


	def select_from_inventory(self):
		# Set cursor image
		self.cursor = pygame.cursors.Cursor((0, 0), self.image)
		pygame.mouse.set_cursor(self.cursor)
	
	def collision_with_enemy(self):
		self.cursor = pygame.cursors.Cursor((0, 0), self.collision_image)
		pygame.mouse.set_cursor(self.cursor)
	
	def deselect_from_inventory(self):
		# Reset cursor image
		pygame.mouse.set_cursor(pygame.cursors.Cursor())

	# Determines which action to perform
	def action(self, action_type, groups):
		if action_type == 'pick up':
			self.pick_up(groups)

		elif action_type == 'drop':
			self.drop(groups)
		
		elif action_type == 'capture':
			self.capture(groups)
		
		elif action_type == 'release':
			self.release(groups)

	# Method to pick up item
	# Ensures that it visually disappears from world, and adds item to inventory
	def pick_up(self, groups):
		if self.rotated == True:
			self.rotate()
		self.picked_up = True
		groups.inventory.add(self)
		groups.rendered.remove(self)
		groups.items.remove(self)

		print(f'player picked up {self.name}')

	# Method to drop item
	# Ensures that it visually reappears in world at player's feet, and removes item from inventory
	def drop(self, groups):
		if self.rotated == True:
			self.rotate()
		self.picked_up = False
		self.rect.midbottom = (self.player.rect.centerx, self.player.rect.bottom)
		groups.inventory.remove(self)
		groups.rendered.add(self)
		groups.items.add(self)

		print(f'player dropped {self.name} from index {self.index}')
		self.index = 0

	def rotate(self):
		self.image = pygame.transform.rotate(self.image, 180)
		self.rotated = False

	
class ItemGlass(ItemInventory):
	def __init__(self, item_name, x, y, scalar, player):
		super().__init__(item_name, x, y, scalar, player)
	
	# This method assumes that glass is already hitting wasp's hitbox
	def capture(self, groups):
		self.picked_up = False
		self.rect.midbottom = (self.player.rect.centerx, self.player.rect.bottom)
		self.image = pygame.transform.rotate(self.image, 180)
		self.rotated = True
		groups.inventory.remove(self)
		groups.rendered.add(self)
		groups.items.add(self)


class ItemPaper(ItemInventory):
	def __init__(self, item_name, x, y, scalar, player):
		super().__init__(item_name, x, y, scalar, player)

	# Method to capture wasp using paper
	# This method assumes that wasp is already trapped with glass
	def capture(self, groups):
		self.picked_up = False
		groups.inventory.remove(self)

class ItemCapturedWasp(ItemInventory):
	def __init__(self, item_name, x, y, scalar, player):
		super().__init__(item_name, x, y, scalar, player)

class ItemLure(ItemInventory):
	def __init__(self, item_name, x, y, scalar, player):
		super().__init__(item_name, x, y, scalar, player)
		self.visible = False

	def draw(self, screen, camera):
		if self.visible:
			screen.blit(self.image, (self.rect.x - camera.offset_x, self.rect.y - camera.offset_y))

# Used for openable items.
# There are two different images (opened and closed state), and self.image will store
# one of them depending on state of item.
class ItemOpenable(Item):
	def __init__(self, item_name, x, y, scalar, player, openable):
		super().__init__(item_name, x, y, scalar, player)

		# Boolean to check if item is currently open
		self.opened = False

		# Closed item image (already initialized in self.image by parent class)
		self.closed_image = self.image
		self.closed_rect = self.rect
		self.closed_rect.center = self.rect.center

		# Opened item image (gets initialized here)
		img = pygame.image.load(f'img/Items/{item_name}_opened.png').convert_alpha()
		self.opened_image = pygame.transform.scale(img, (int(img.get_width() * scalar), (int(img.get_height() * scalar))))
		self.opened_rect = self.image.get_rect()
		self.opened_rect.center = (x, y)

		self.openable = openable
	
	# Determines which action to perform
	def action(self, groups):
		if self.openable:
			if not self.opened:
				self.open_item()
			else:
				self.close_item()

	# Method to open item
	# Changes image and item state
	def open_item(self):
		self.image = self.opened_image
		self.opened = True

		print(f'player opened {self.name}')

	# Method to close item
	# Changes image and item state
	def close_item(self):
		self.image = self.closed_image
		self.opened = False
	
		print(f'player closed {self.name}')

class ItemFridge(ItemOpenable):
	def __init__(self, item_name, x, y, scalar, player, pizza, soda):
		super().__init__(item_name, x, y, scalar, player, False)
		self.pizza = pizza
		self.soda = soda

	# Method to open item
	# Changes image and item state
	def open_item(self):
		self.image = self.opened_image
		self.opened = True

		self.pizza.visible = True
		self.soda.visible = True

		print(f'player opened {self.name}')

	# Method to close item
	# Changes image and item state
	def close_item(self):
		self.image = self.closed_image
		self.opened = False

		self.pizza.visible = False
		self.soda.visible = False
	
		print(f'player closed {self.name}')

# Used for window items.
# It inherits everything from ItemOpenable, but it is
# used from Player class to release wasps.
class ItemWindow(ItemOpenable):
	def __init__(self, item_name, x, y, scalar, player):
		super().__init__(item_name, x, y, scalar, player, True)

