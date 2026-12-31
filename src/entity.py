import pygame
from object_groups import ObjectGroups
from animation import Animation
from item import ItemInventory, ItemWindow, ItemCapturedWasp, ItemOpenable, ItemLure
import string
import random
from sound import Sound
import math
from utils import get_cursor_pos

# Player class
class Player(pygame.sprite.Sprite):

	# These are assigned in object_groups.py
	inventory: pygame.sprite.Group
	groups: ObjectGroups
	sprites: pygame.sprite.Group
	glass: pygame.sprite.Sprite
	paper: pygame.sprite.Sprite

	#
	# ///// PLAYER INIT //////
	#

	def __init__(self, char_type, x, y, speed, cooldown):
		# Initialize parent class
		super().__init__()
	
		# Animation
		self.animate_idle = Animation(char_type, 'Idle', 3, cooldown)
		self.animate_move = Animation(char_type, 'Move', 2, cooldown)
		self.animate_interact = Animation(char_type, 'Interact', 5, cooldown * 2)
		self.animate_climb = Animation(char_type, 'Climb', 2, cooldown)

		# Rectangle size and speed
		self.rect = self.animate_idle.img.get_rect()
		self.rect.center = (x, y)
		self.speed = speed
		self.pos = pygame.math.Vector2(self.rect.center) # Start position stored in a Vector2

		# y coordinates restrictions
		# Unless player is in ladder, it can ONLY move sideways if it is one of these two y values.
		self.min_y = 200 # Minimum player y coordinate
		self.max_y = 680 # Maximum player y coordinate

		# Moving directions
		self.moving_right = False
		self.moving_left = False
		self.moving_up = False
		self.moving_down = False
		self.x_direction = 1 # -1 for left, 1 for right
		self.y_direction = 1 # 1 for down, -1 for up
		self.flip = False

		# Speedup (moving faster)
		self.speedup = False

		# Interactions
		self.interaction = None
		self.enemy_captured = None

		# How many enemies are captured
		self.score = 0

		# Selected item from inventory
		self.selected_item = None

		# Captured wasp item
		self.captured_wasp_item = None

	#
	# ///// PLAYER RENDER //////
	#

	# Draw player animation on screen, depending on player movement
	def draw(self, screen, camera):
		# Blit entity on screen relative to camera position:

		#if self.interaction:
		#	screen.blit(self.animate_interact.img, (self.rect.x - camera.offset_x, self.rect.y - camera.offset_y))
		
		# Climb image
		if self.using_ladder():
			if self.moving_up or self.moving_down:
				self.animate_climb.update()
			screen.blit(self.animate_climb.img, (self.rect.x - camera.offset_x, self.rect.y - camera.offset_y))
	
		# Move image -> flips image depending on if it's moving left or right
		elif self.moving_right or self.moving_left:
			self.animate_move.update()
			screen.blit(pygame.transform.flip(self.animate_move.img, self.flip, False), (self.rect.x - camera.offset_x, self.rect.y - camera.offset_y))

		# Idle image
		else:
			self.animate_idle.update()
			screen.blit(self.animate_idle.img, (self.rect.x - camera.offset_x, self.rect.y - camera.offset_y))


	#
	# ///// PLAYER MOVEMENT //////
	#

	# Moves player rect depending on direction and speed
	def move(self, world_width, dt):
		dx = 0
		dy = 0

		if self.speedup:
			self.speed = 6
		else:
			self.speed = 3

		if self.rect.y == self.min_y or self.rect.y == self.max_y:
			if self.moving_left:
				dx = self.speed
				self.flip = False
				self.x_direction = -1

			if self.moving_right:
				dx = self.speed
				self.flip = True
				self.x_direction = 1

			# Updates player world position
			self.rect.x += dx * (60 * dt) * self.x_direction # Velocity

			# Blocks player from moving out of world
			if self.rect.y == self.min_y:
				self.rect.x = max(0, min(self.rect.x, world_width - 400 - self.rect.w)) # Hardcoded to cut off background on right side only upstairs
			else:
				self.rect.x = max(0, min(self.rect.x, world_width - self.rect.w))
		
		if self.check_ladder_collision():
			if self.moving_up:
				dy = self.speed
				self.y_direction = -1

			if self.moving_down:
				dy = self.speed
				self.y_direction = 1
			
			self.rect.y += dy * self.y_direction # Velocity
			self.rect.y = max(self.min_y, min(self.rect.y, self.max_y))

		self.pos = pygame.math.Vector2(self.rect.center) # Start position stored in a Vector2


	#
	# ///// COLLISIONS //////
	#

	# Checks if player is colliding with an enemy or an item
	def check_collision(self, camera):

		# Check if cursor is colliding with a UI inventory slot.
		if len(self.inventory) > 0:
			inventory_item = self.check_cursor_on_inventory_slot_collision()
			if inventory_item:
				return inventory_item

		# Check for window collision with mouse position
		item = self.check_mouse_collision(self.groups.items, camera)
	
		if item:
			# Available: Release captured enemy through window
			if isinstance(item, ItemWindow):
				if self.can_use_window(item, camera):
					self.selected_item.collision_with_enemy()
					return item
				elif self.selected_item is not None:
					self.selected_item.select_from_inventory()
			
			# If item is paper, then change cursor to "collision image", giving a glowing effect.
			# This should only work if enemy is currently captured with a glass on the floor.
			elif item.name == 'glass' and self.selected_item is not None:
				if self.selected_item.name == 'paper' and not self.item_exists_in_inventory('glass') and self.enemy_captured is not None:
					self.selected_item.collision_with_enemy()
					return self.enemy_captured
		
			# If no item collision, but an item is selected from inventory, make the cursor to default item cursor (removing glowing effect).
			else:
				if self.selected_item is not None:
					self.selected_item.select_from_inventory()

		# Check for enemy collision with cursor position
		enemy = self.check_mouse_collision(self.groups.enemies, camera)

		# If there is enemy collision with cursor position
		if enemy:

			# If an item is currently selected from inventory
			if self.selected_item is not None:

				# If item is glass, then change cursor to "collision image", giving a glowing effect.
				if self.selected_item.name == 'glass':
					self.selected_item.collision_with_enemy()
			
				return enemy

		# If no enemy collision, but an item is selected from inventory, make the cursor to default item cursor (removing glowing effect).
		else:
			if self.selected_item is not None:
				self.selected_item.select_from_inventory()

		# Check for item collision with player position (for picking up items).
		item = self.check_item_collision(self.groups.items)

		if item:

			if isinstance(item, ItemInventory):
				self.sprites.interact_box.action(self, 'pick up', item)
				return item
			elif isinstance(item, ItemOpenable):
				if item.openable:
					self.sprites.interact_box.action(self, 'openable', item)
					return item

		return None

	# Checks if the current selected item can use window.
	# Only works for captured wasp or a lure item (the latter only when an enemy is in range).
	def can_use_window(self, window, camera):
		if self.selected_item is None or not window.opened or not self.check_obj_in_range(window):
			return False

		cursor_pos = get_cursor_pos(camera)
		if not window.rect.collidepoint(cursor_pos):
			return False

		if self.selected_item.name == 'captured_wasp':
			return True
		if isinstance(self.selected_item, ItemLure):
			return any(enemy.is_target_in_range(cursor_pos, 150) for enemy in self.groups.enemies)
		return False

	def check_ladder_collision(self):

		ladder = self.sprites.ladder.hitbox
		
		# Going upstairs -> checks if middle of player rect intersects with ladder's hitbox.
		if ladder.collidepoint(self.rect.centerx, self.rect.centery):
			return True
		
		# Going downstairs -> checks if bottom of player rect intersects with ladder's hitbox.
		elif ladder.collidepoint(self.rect.centerx, self.rect.bottom):
			return True

		return False

	# Checks if player is colliding with an item
	# Returns the smallest rectangle item, if any
	def check_item_collision(self, items):
		collisions = pygame.sprite.spritecollide(self, items, False)
		if not collisions:
			return None
		
		smallest_item = collisions[0]
		for item in collisions:
			if isinstance(item, ItemLure):
				if not item.visible:
					continue
			if item.rect.w * item.rect.h < smallest_item.rect.w * smallest_item.rect.h:
				smallest_item = item

		return smallest_item
	
	# Checks if player is colliding with an enemy
	# If multiple, returns first one
	#def check_enemy_collision(self, enemies):
	#	enemy = pygame.sprite.spritecollide(self, enemies, False)
	#	if not enemy:
	#		return None
	#	return enemy[0]

	# Checks if enemy is in range of player (150 pixels close to each other)
	def check_obj_in_range(self, obj):
		distance = pygame.math.Vector2(self.rect.center).distance_to(obj.rect.center)
		if distance <= 150:
			return True
		return False
	
	# Checks if mouse cursor collides with enemy AND enemy is in range of player
	def check_mouse_collision(self, objs, camera):
		pos = pygame.mouse.get_pos()
		pos_x = pos[0] + camera.offset_x
		pos_y = pos[1] + camera.offset_y
		for obj in objs:
			if obj.rect.collidepoint((pos_x, pos_y)) and self.check_obj_in_range(obj):
				return obj
		return None
	
	def check_cursor_on_inventory_slot_collision(self):

		mouse_pos = pygame.mouse.get_pos() # Current cursor position
		inventory_ui = self.sprites.inventory # The UIInventory object
		slot_w, slot_h = inventory_ui.rect.size # Width and height of each inventory slot

		# Get rect of each inventory slot as they are currently displayed on screen
		for slot_number, inventory_item in enumerate(self.inventory):
			slot_rect = pygame.Rect(
			inventory_ui.rect.x - slot_number * slot_w,
			inventory_ui.rect.y,
			slot_w,
			slot_h,
    	)
			# If cursor hits that inventory slot rect -> return corresponding item
			if slot_rect.collidepoint(mouse_pos):
				return inventory_item

		# No collision found
		return None


	#
	# ///// PLAYER INTERACTIONS //////
	#	

	def handle_interaction(self, target, camera):
		
		# For handling the luring items (pizza and soda)
		self.handle_lure_items(camera)

		# If timer has run out and enemy is captured.
		if self.sprites.timer.counter == 0:
			self.handle_time_is_up(camera)

		# Select an item from inventory
		if isinstance(self.interaction, int):
			for item in self.inventory:
				if item.index == self.interaction and isinstance(item, ItemInventory):
					item.select_from_inventory()
					self.selected_item = item
					break

		# Deselect an item from inventory
		if self.interaction == 'deselect':
			if self.selected_item == None:
				return
			self.selected_item.deselect_from_inventory()
			self.selected_item = None

		# If player is using ladder it can't do any actions below - so return early
		if self.using_ladder():
			return

		# If an item is selected and user left clicks on something valid 
		if self.interaction == 'click':
			if self.selected_item and target is not None:
				
				# If user clicks on an enemy
				if isinstance(target, Enemy):

					# If selected item is a glass, then capture enemy with glass.
					if self.selected_item.name == 'glass':
						target.action('capture_with_glass', self.groups, self)
						self.glass.action('capture', self.groups)
						self.enemy_captured = target
						self.selected_item.deselect_from_inventory()
						self.selected_item = None
					
					# If selected item is a paper and enemy is already captured with glass -> created a captured_wasp_item.
					elif self.selected_item.name == 'paper' and self.enemy_captured is not None:
						self.selected_item.action('capture', self.groups)
						self.captured_wasp_item = ItemCapturedWasp('captured_wasp', self.glass.rect.centerx, self.glass.rect.centery, 1, self)
						self.pick_up_enemy()
						self.selected_item.deselect_from_inventory()
						self.selected_item = None
						self.glass.rotate()
					
					return

				# If target is a window
				elif isinstance(target, ItemWindow):
					# If no mouse actions can be done with window, return early
					if not self.can_use_window(target, camera):
						return

					# If target is a window and selected item is a captured_wasp_item -> release the enemy.
					if self.selected_item.name == 'captured_wasp':
						self.enemy_captured.action('release_through_window', self.groups, self)
						self.release_enemy()
						return
					
					# If target is a window and selected item is a lure item.
					# Set all enemies in range to move to where the cursor was clicked.
					# Also remove the used lure item from game.
					elif isinstance(self.selected_item, ItemLure):
						released_any = False
						cursor_pos = get_cursor_pos(camera)
						for enemy in self.groups.enemies:
							if enemy.is_target_in_range(cursor_pos, 150):
								enemy.window_lure_target_pos = cursor_pos
								enemy.move_out_of_window = True
								released_any = True

						if released_any:
							self.inventory.remove(self.selected_item)
							self.selected_item.deselect_from_inventory()
							self.selected_item = None

						return

			# If an inventory slot is clicked with cursor -> select this item
			if isinstance(target, ItemInventory):
				if target.picked_up:
					self.selected_item = target
					self.selected_item.select_from_inventory()
					return
							

		# If 'e' is pressed -> Open/close window or fridge, or pick up an item
		elif self.interaction == 'interact':

			# Window or fridge
			if isinstance(target, ItemOpenable):
				if target.openable:
					target.action(self.groups)

			# Pick up item
			elif isinstance(target, ItemInventory):
				target.action('pick up', self.groups)
		
				# If item is a glass -> enemy gets a speedup and can move again (cause this means there is no paper).
				if target.name == 'glass' and self.enemy_captured is not None:
					self.enemy_captured.action('release_from_glass', self.groups, self)
					self.enemy_captured = None
				
				# If item is a captured_wasp -> make sure this boolean is changed so enemy isn't rendered anymore.
				elif target.name == 'captured_wasp':
					self.enemy_captured.in_inventory = True

			else:
				return

		# If 'r' is pressed -> drop an item from inventory
		elif self.interaction == 'inventory':

			for item in self.inventory:

				if isinstance(item, ItemInventory):

					# If it is a lure item or a captured wasp item -> cant be dropped (for simplicity)
					if isinstance(item, ItemLure) or item.name == 'captured_wasp':
						return
					
					# Deselect the dropped item if it was the current selected one
					if item == self.selected_item:
						self.selected_item.deselect_from_inventory()
						self.selected_item = None
					
					# Drop the item
					item.action('drop', self.groups)

					return
		
		return
	
	# For handling the luring items (pizza and soda)
	def handle_lure_items(self, camera):

		# If item selected is a luring item
		if isinstance(self.selected_item, ItemLure):
			cursor_pos = get_cursor_pos(camera)

			for enemy in self.groups.enemies:

				# If luring item and player is close enough to enemy -> enemy follows item
				if enemy.is_path_valid(self, cursor_pos):
					enemy.move_random = False
					enemy.move_follow = True
				
				# Out of range -> enemy should move random
				else:
					enemy.move_follow = False
					enemy.move_random = True
		
		# If item selected is NOT a luring item -> enemy should move random
		else:
			for enemy in self.groups.enemies:
				enemy.move_random = True
				enemy.move_follow = False

	# When timer is up and enemy is captured -> make sure it still attacks player regardless.
	def handle_time_is_up(self, camera):
		if self.enemy_captured:
			# If enemy is currently inside a glass WITHOUT paper
			if self.glass.rotated:
				self.enemy_captured.action('release_from_glass', self.groups, self)
				self.enemy_captured = None
		
			# If enemy is currently inside a glass WITH paper
			elif self.captured_wasp_item:

				# If captured_enemy is in inventory
				if self.enemy_captured.in_inventory:
					self.enemy_captured.can_move = True
					self.enemy_captured.in_inventory = False
					self.enemy_captured.pos = self.sprites.inventory.get_item_pos_on_screen(self.captured_wasp_item, camera)
					self.inventory.remove(self.captured_wasp_item)
			
				# If captured enemy is NOT in inventory
				else:
					self.glass.rotate()
					self.groups.rendered.add(self.glass)
					self.groups.items.add(self.glass)
					self.groups.items.remove(self.captured_wasp_item)
					self.groups.rendered.remove(self.captured_wasp_item)
					self.enemy_captured.can_move = True
				self.captured_wasp_item = None
		
		if self.selected_item:
			self.selected_item.deselect_from_inventory()
			self.selected_item = None


	#
	# ///// HELPER FUNCTIONS //////
	#

	def pick_up_enemy(self):
		self.groups.rendered.remove(self.glass, self.paper)
		self.groups.items.remove(self.glass, self.paper)
		self.groups.items.add(self.captured_wasp_item)
		self.groups.rendered.add(self.captured_wasp_item)
	
	def release_enemy(self):
		self.inventory.remove(self.captured_wasp_item)
		self.captured_wasp_item.deselect_from_inventory()
		self.selected_item = None
		self.captured_wasp_item = None
		self.enemy_captured = None
		#self.inventory.add(self.glass, self.paper)


	# Checks if name exists in inventory, return boolean
	def item_exists_in_inventory(self, name: string):
		for sprite in self.inventory:
			if sprite.name == name:
				return True

		return False
	
	def using_ladder(self):
		if self.rect.y == self.min_y or self.rect.y == self.max_y:
			return False
		return True
	
	def get_item_from_inventory(self, name: string):
		for sprite in self.inventory:
			if sprite.name == name:
				return sprite
		return None

	# Checks if target is in range of player (150 pixels close to each other)
	def is_target_in_range(self, target_pos, max_distance_ladder, max_distance):
		distance = pygame.math.Vector2(self.pos).distance_to(target_pos)
		if self.using_ladder():
			if distance <= max_distance_ladder:
				return True
			else:
				return False
		if distance <= max_distance:
			return True
		return False


# Enemy class
class Enemy(pygame.sprite.Sprite):
	enemy_count = 0 # For naming enemies: Enemy_1, Enemy_2 etc.
	ladder: pygame.sprite.Sprite

	#
	# ///// ENEMY INIT //////
	#

	def __init__(self, char_type, x, y, speed, cooldown):

		# Initialize parent class
		super().__init__()
	
		# Enemy count
		Enemy.enemy_count += 1
	
		# Animation
		self.animate_idle = Animation(char_type, 'Idle', 3, cooldown)
		self.animate_move = Animation(char_type, 'Move', 3, cooldown)

		# Image
		self.image = self.animate_move.img

		# Rectangle size and speed
		self.rect = self.animate_move.img.get_rect()
		self.speed = speed

		# Move boundaries
		self.min_y_upstairs = 200
		self.max_y_upstairs = 350

		self.min_y_downstairs = 480 + (self.rect.h / 2)
		self.max_y_downstairs = 790
		self.min_x = int(self.rect.w / 2)
		self.max_x_upstairs = int(1520 - (self.rect.w / 2)) # World size upstairs == 1520
		self.max_x_downstairs = int(1920 - (self.rect.w / 2)) # World size downstairs == 1920

		# Possible spawn locations
		self.enemy_x_locations = range(self.min_x, self.max_x_upstairs) # Hardset to fit into CURRENT WORLD DIMENSIONS.
		self.enemy_y_locations = range(self.min_y_upstairs, self.max_y_upstairs) # Hardset to fit into CURRENT WORLD DIMENSIONS.
		
		# Initial spawn location
		self.rect.center = (random.choice(self.enemy_x_locations), random.choice(self.enemy_y_locations)) # Spawn point

		# Enemy name -> increments by 1 per enemy
		self.name = f"{char_type}_{Enemy.enemy_count}"

		# Boolean indicating if enemy has been captured
		self.captured = False

		# Load and play idle sound file
		self.idle_sound = Sound('wasp.wav').sound
		self.idle_sound.play(-1)
		self.idle_sound.set_volume(0)

		# Load additional sound files
		self.captured_sound = Sound('wasp_caught.wav').sound
		self.released_sound = Sound('wasp_release.wav').sound

		# Start position and velocity
		self.pos = pygame.math.Vector2(self.rect.center) # Start position stored in a Vector2
		self.velocity = pygame.math.Vector2(self.speed, 0).rotate(random.uniform(0, 360)) # Speed and direction (direction initialized to random angle)

		# Enemy state
		self.can_move = True
		self.in_inventory = False

		# Enemy movement state
		self.move_random = True
		self.move_attack = False
		self.move_follow = False
		self.move_out_of_window = False
		self.finished_move_attack = False
		self.finished_move_out_of_window = False

		# Offset for when enemy is lured or attacking.
		# To make the target with a bit more variation, to avoid several enemies just stacking on top of each other.
		self.lure_offset = pygame.math.Vector2(random.randrange(25), random.randrange(25)) # Random values between 0 and 24.
		self.attack_offset = pygame.Vector2(random.random(), random.random()) # Random floats up to (but not including) 1.

		# For getting lured out of window.
		self.window_lure_target_pos = (0, 0)

	#
	# ///// ENEMY RENDER //////
	#

	def draw(self, screen, camera):
		# Enemy is only rendered if not in inventory.
		if not self.in_inventory:
			self.animate_move.update()
			screen.blit(self.animate_move.img, (self.rect.x - camera.offset_x, self.rect.y - camera.offset_y))

	#
	# ///// ENEMY ACTIONS //////
	#

	# Moving algorithm to move wasp semi-random.
	def move(self, player, camera):
		if self.can_move:
	
			# When time runs out, enemies will attack player and game restarts
			if self.move_attack:
				self.speed = 7
				self.follow(player, camera)
			
			elif self.move_out_of_window:
				self.speed = 4
				self.follow(player, camera)

			# Enemy follows cursor (if close enough)
			elif self.move_follow:
				self.follow(player, camera)

			# Move normal (random)
			else:
				if self.get_floor(self.pos) == 'upstairs':
					self.move_upstairs()
				else:
					self.move_downstairs()
		self.adjust_sound_volume(player)
		
	
	def move_upstairs(self):

		# Rotate the move direction by a random value between -10 and 10 degrees.
		self.velocity.rotate_ip(random.uniform(-10, 10))
		self.pos += self.velocity

		# Keep wasp inside world by changing direction at the edges.
		if self.pos.x < self.min_x or self.pos.x > self.max_x_upstairs:
			self.velocity.x *= -1
			self.pos.x = max(self.min_x, min(self.max_x_upstairs, self.pos.x))

		if self.pos.y < self.min_y_upstairs or self.pos.y > self.max_y_upstairs:
			self.velocity.y *= -1
			self.pos.y = max(self.min_y_upstairs, min(self.max_y_upstairs, self.pos.y))

		self.rect.center = (round(self.pos.x), round(self.pos.y))

	# Moving algorithm to move wasp semi-random.
	def move_downstairs(self):

		# Rotate the move direction by a random value between -10 and 10 degrees.
		self.velocity.rotate_ip(random.uniform(-10, 10))
		self.pos += self.velocity

		# Keep wasp inside world by changing direction at the edges.
		if self.pos.x < self.min_x or self.pos.x > self.max_x_downstairs:
			self.velocity.x *= -1
			self.pos.x = max(self.min_x, min(self.max_x_downstairs, self.pos.x))

		if self.pos.y < self.min_y_downstairs or self.pos.y > self.max_y_downstairs:
			self.velocity.y *= -1
			self.pos.y = max(self.min_y_downstairs, min(self.max_y_downstairs, self.pos.y))

		self.rect.center = (round(self.pos.x), round(self.pos.y))


	def recalculate_velocity(self):
		self.speed += 1
		self.velocity = pygame.math.Vector2(self.speed, 0).rotate(random.uniform(0, 360)) # Speed and direction (direction initialized to random angle)

	def find_normalized_distance(self, player):
		max_distance_x = 600.0
		max_distance_y = 600.0

		# abs() gives the difference between the two points but seen as the distance from 0.
		distance_x = abs(self.rect.centerx - player.rect.centerx)
		distance_y = abs(self.rect.centery - player.rect.centery)

		# Using Pythagoras to get the correct distance, since both x and y axis must be considered.
		# Normalize by dividing by max distance: e.g. 300 / 600 = 0.5.
		normalized_distance = math.sqrt(
			(distance_x / max_distance_x) ** 2 +
			(distance_y / max_distance_y) ** 2
		)

		return normalized_distance
	
	def is_target_in_range(self, target_pos, max_distance):
		distance = pygame.math.Vector2(self.pos).distance_to(target_pos)
		if distance <= max_distance:
			return True
		return False

	def is_path_valid(self, player, target_position):
		
		# If enemy is attacking or enemy is moving out of window, everything is allowed
		if self.move_attack or self.move_out_of_window:
			return True

		#if self.move_follow:
		max_distance = 150
		max_distance_ladder = 100

		# Is target within x-axis bounds
		if target_position.x > self.min_x and target_position.x < self.max_x_downstairs:
			# Is target within y-axis bounds
			if target_position.y > 0 and target_position.y < 960:
				# Is target close enough to player and enemy
				if player.is_target_in_range(target_position, max_distance_ladder, max_distance) \
				and self.is_target_in_range(target_position, max_distance):
					return True
				else:
					return False
			else:
				return False

		return False
	
	def get_floor(self, position):
		if position.y < 480:
			return 'upstairs'
		else:
			return 'downstairs'

	def find_path(self, player, target_position):
		# Need player to check if target is enough to player.
		if not self.is_path_valid(player, target_position):
			return None
		
		self_floor = self.get_floor(self.pos)
		target_floor = self.get_floor(target_position)
		
		if self_floor == target_floor:
			if self_floor == 'upstairs':
				return 'upstairs'
			else:
				return 'downstairs'
		
		return 'ladder'
	
	def follow_on_same_floor(self, target_position, floor):

		# Determine direction to target
		direction = target_position - self.pos
		distance = direction.length()
		
		if distance > self.speed:
			self.velocity = direction.normalize() * self.speed
			self.pos += self.velocity
		else:
			self.pos = target_position

		# Keep wasp inside world by changing direction at the edges (except when attacking)
		if not self.move_attack:
			if floor == 'upstairs':
				if self.pos.x < self.min_x or self.pos.x > self.max_x_upstairs:
					self.velocity.x *= -1
					self.pos.x = max(self.min_x, min(self.max_x_upstairs, self.pos.x))
			else:
				if self.pos.x < self.min_x or self.pos.x > self.max_x_downstairs:
					self.velocity.x *= -1
					self.pos.x = max(self.min_x, min(self.max_x_downstairs, self.pos.x))

		self.rect.center = (round(self.pos.x), round(self.pos.y))

	def follow_on_other_floor(self, target_position):

		# If enemy is not at ladder center, keep own y coordinate (don't move up or down, only sideways).
		if abs(self.pos.x - self.ladder.rect.centerx) > self.speed:
			waypoint = pygame.math.Vector2(self.ladder.rect.centerx, self.pos.y)

		# If enemy is at ladder center, use target y coordinate to set direction (will move down until enemy reaches target floor).
		else:
			self.pos.x = self.ladder.rect.centerx
			waypoint = pygame.math.Vector2(self.ladder.rect.centerx, target_position.y)

		# Set direction and get distance
		direction = waypoint - self.pos
		distance = direction.length()

		# Sets the new position based on velocity.
		if distance > self.speed:
			self.velocity = direction.normalize() * self.speed
			self.pos += self.velocity
		# Snaps the enemy to waypoint (to avoid float number issues, since speed is a whole number).
		else:
			self.pos = waypoint
		
		self.rect.center = (round(self.pos.x), round(self.pos.y))
	
	def follow(self, player, camera):

		# Offsets added to ensure not all enemies cluster at one spot
		if self.move_attack: # If in attack mode
			target_position = pygame.Vector2(player.rect.left + self.attack_offset.x * player.rect.width, player.rect.top + self.attack_offset.y * player.rect.height)
		elif self.move_out_of_window:
			target_position = self.window_lure_target_pos
		else: # If in follow mode
			target_position = get_cursor_pos(camera) + self.lure_offset

		path = self.find_path(player, target_position)
		
		if not path:
			return

		if path == 'upstairs' or path == 'downstairs':
			self.follow_on_same_floor(target_position, path)
		if path == 'ladder':
			self.follow_on_other_floor(target_position)
		
		if self.move_out_of_window:
			if self.pos == self.window_lure_target_pos:
				self.action('release_through_window', player.groups, player)
		if self.move_attack:
			if self.pos == target_position:
				self.finished_move_attack = True


	# Adjusts the volume of wasp idle sound, depending on how close it is to player.
	def adjust_sound_volume(self, player):
		if self.captured and self.in_inventory:
			return

		normalized_distance = self.find_normalized_distance(player)
	
		# If player is upstairs and close enough to wasp -> play sound at correct volume.
		if player.rect.y != player.max_y and normalized_distance <= 1.0 \
		or player.rect.y == player.max_y and normalized_distance <= 1.0 and self.rect.centery > 480:
			volume = 1.0 - normalized_distance
			self.idle_sound.set_volume(volume)
			self.captured_sound.set_volume(volume)
		else:
			self.idle_sound.set_volume(0.0)
			self.captured_sound.set_volume(0.0)
	
	# Calls correct action
	def action(self, action_type, groups, player):
		if action_type == 'capture_with_glass':
			self.capture_with_glass(groups, player)
		
		elif action_type == 'release_from_glass':
			self.release_from_glass(groups)

		elif action_type == 'release_through_window':
			self.release_through_window(player)

	# Handles when enemy is captured
	def capture_with_glass(self, groups, player):

		# Debug print
		print(f'player captured {self.name}')

		# Update enemy state
		self.captured = True
		self.can_move = False
		self.pos.x = player.rect.centerx + 5
		self.pos.y = player.rect.bottom + 2
		self.rect.midbottom = (self.pos.x, self.pos.y)
		
		# Add to inventory
		#groups.inventory.add(self)

		# Remove from groups
		#groups.rendered.remove(self)
		#groups.enemies.remove(self) # Needs to change at some point =)

		# Temp sound
		self.idle_sound.stop()
		self.captured_sound.play(-1)
	
	def release_from_glass(self, groups):
		self.captured = False
		self.can_move = True
		self.recalculate_velocity()

		self.captured_sound.stop()
		self.idle_sound.play(-1)

	# Handles when enemy is released through window
	def release_through_window(self, player):

		# Debug print
		print(f'player released {self.name}')

		# Remove from inventory
		#player.groups.inventory.remove(self)

		self.in_inventory = False

		# Respawn
		#self.rect.center = (random.choice(self.enemy_x_locations), random.choice(self.enemy_y_locations))
		#self.pos = pygame.math.Vector2(self.rect.center)

		# Update enemy state
		self.captured = False
		#self.can_move = True

		# This I removed changed to "remove" now when trying to add level 2
		player.groups.enemies.remove(self)

		# Change sound
		self.idle_sound.stop()
		self.captured_sound.stop()
		#self.idle_sound.play(-1)
		self.released_sound.play(0)

		# Add to player score
		player.score += 1

# A special class that has a specific spawn location
class WindowEnemy(Enemy):
	def __init__(self, char_type, x, y, speed, cooldown):

		# Initialize parent class
		super().__init__(char_type, x, y, speed, cooldown)
		self.rect.center = (x, y)
		self.pos = pygame.math.Vector2(self.rect.center)
