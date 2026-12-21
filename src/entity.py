import pygame
from object_groups import ObjectGroups
from animation import Animation
from item import ItemInventory, ItemWindow, ItemCapturedWasp
import string
import random
from sound import Sound
import math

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
			self.speed = 5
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

		# Check for enemy collision with cursor position
		enemy = self.check_mouse_collision(self.groups.enemies, camera)

		# If there is enemy collision with cursor position
		if enemy:

			# If an item is currently selected from inventory
			if self.selected_item is not None:

				# If item is glass, then change cursor to "collision image", giving a glowing effect.
				if self.selected_item.name == 'glass':
					self.selected_item.collision_with_enemy()

				# If item is paper, then change cursor to "collision image", giving a glowing effect.
				# This should only work if enemy is currently captured with a glass on the floor.
				elif self.selected_item.name == 'paper':
					if not self.item_exists_in_inventory('glass') and self.enemy_captured is not None:
						self.selected_item.collision_with_enemy()
			
				return enemy

		# If no enemy collision, but an item is selected from inventory, make the cursor to default item cursor (removing glowing effect).
		else:
			if self.selected_item is not None:
				self.selected_item.select_from_inventory()

		# Check for window collision with mouse position
		item = self.check_mouse_collision(self.groups.items, camera)
	
		if item:
			if isinstance(item, ItemWindow):
				if self.selected_item is not None:
					if self.selected_item.name == 'captured_wasp' and item.opened:
						self.selected_item.collision_with_enemy()
						return item
			else:
				if self.selected_item is not None:
					self.selected_item.select_from_inventory()	

		# Check for item collision with player position (for picking up items).
		item = self.check_item_collision(self.groups.items)

		if item:

			if isinstance(item, ItemInventory):
				self.sprites.interact_box.action(self, 'pick up', item)
				return item
			elif isinstance(item, ItemWindow):
				self.sprites.interact_box.action(self, 'window', item)
				return item

		return None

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


	#
	# ///// PLAYER INTERACTIONS //////
	#	

	def handle_interaction(self, target):
		
		if self.using_ladder():
			return

		# Select an item from inventory
		if isinstance(self.interaction, int):
			for item in self.inventory:
				if item.index == self.interaction and isinstance(item, ItemInventory):
					item.select_from_inventory()
					self.selected_item = item
					break

		if self.interaction == 'deselect':
			if self.selected_item == None:
				return
			self.selected_item.deselect_from_inventory()
			self.selected_item = None
		
		elif self.interaction == 'click':
			if isinstance(target, Enemy):

				if self.selected_item:
					if self.selected_item.name == 'glass':
						target.action('capture_with_glass', self.groups, self)
						self.glass.action('capture', self.groups)
						self.enemy_captured = target
						self.selected_item.deselect_from_inventory()
						self.selected_item = None
					
					elif self.selected_item.name == 'paper' and self.enemy_captured is not None:
						self.selected_item.action('capture', self.groups)
						self.captured_wasp_item = ItemCapturedWasp('captured_wasp', self.glass.rect.centerx, self.glass.rect.centery, 1, self)
						self.pick_up_enemy()
						self.selected_item.deselect_from_inventory()
						self.selected_item = None
						self.glass.rotate()
					
			elif isinstance(target, ItemWindow):
				if self.selected_item:
					if self.selected_item.name == 'captured_wasp' and target.opened:
						self.enemy_captured.action('release_through_window', self.groups, self)
						self.release_enemy()
						return
						


		# interact == pick up, capture, open/close window
		elif self.interaction == 'interact':

			if isinstance(target, ItemWindow):
				target.action(self.groups)

			elif isinstance(target, ItemInventory):
				target.action('pick up', self.groups)
				if target.name == 'glass' and self.enemy_captured is not None:
					self.enemy_captured.action('release_from_glass', self.groups, self)
					self.enemy_captured = None
				elif target.name == 'captured_wasp':
					self.enemy_captured.in_inventory = True


			#elif isinstance(target, Enemy):
			#	if not self.item_exists_in_inventory('glass') \
			#	or not self.item_exists_in_inventory('paper'):
			#		print('OUCH!')
			#		return

			#	target.action('capture', self.groups, self)
			#	self.get_item_from_inventory('glass').action('capture', self.groups)
			#	self.enemy_captured = True

			else:
				return

		# inventory == drop, release, close
		elif self.interaction == 'inventory':
			
			if isinstance(target, ItemWindow) and target.opened:
				for sprite in self.inventory:

					if isinstance(sprite, Enemy):
						sprite.action('release', self)
						self.enemy_captured = None
						return

			for sprite in self.inventory:

				if isinstance(sprite, ItemInventory):
					if not self.enemy_captured:
						sprite.action('drop', self.groups)
						return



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
		self.inventory.add(self.glass, self.paper)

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

	# Checks if cursor is in range of player (150 pixels close to each other)
	def is_cursor_in_range(self, cursor_pos):
		distance = pygame.math.Vector2(self.pos).distance_to(cursor_pos)
		if self.using_ladder():
			if distance <= 50:
				return True
			else:
				return False
		if distance <= 100:
			return True
		return False


# Enemy class
class Enemy(pygame.sprite.Sprite):
	enemy_count = 0 # For naming enemies: Enemy_1, Enemy_2 etc.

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
		self.min_y_downstairs = 680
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

		self.can_move = True
		self.in_inventory = False
	
	#
	# ///// ENEMY RENDER //////
	#

	def draw(self, screen, camera):
		if not self.in_inventory:
			self.animate_move.update()
			screen.blit(self.animate_move.img, (self.rect.x - camera.offset_x, self.rect.y - camera.offset_y))

	#
	# ///// ENEMY ACTIONS //////
	#

	# Moving algorithm to move wasp semi-random.
	def move(self):

		# Rotate the move direction by a random value between -10 and 10 degrees.
		self.velocity.rotate_ip(random.uniform(-10, 10))
		self.pos += self.velocity

		print('Wasp location: ', self.pos)

		# Keep wasp inside world by changing direction at the edges.
		if self.pos.x < self.min_x or self.pos.x > self.max_x_upstairs:
			self.velocity.x *= -1
			self.pos.x = max(self.min_x, min(self.max_x_upstairs, self.pos.x))

		if self.pos.y < self.min_y_upstairs or self.pos.y > self.max_y_upstairs:
			self.velocity.y *= -1
			self.pos.y = max(self.min_y_upstairs, min(self.max_y_upstairs, self.pos.y))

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
	
	def is_cursor_in_range(self, cursor_pos):
		distance = pygame.math.Vector2(self.pos).distance_to(cursor_pos)
		if distance <= 100:
			return True
		return False

	def is_path_valid(self, player, target_position):
		# Is cursor within x-axis bounds
		if target_position.x > self.min_x and target_position.x < self.max_x_downstairs:
			# Is cursor within y-axis bounds
			if target_position.y > 0 and target_position.y < 960:
				# Is cursor close enough to player and enemy
				if player.is_cursor_in_range(target_position) and self.is_cursor_in_range(target_position):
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
		# Need player to check if cursor is close enough to player.
		if not self.is_path_valid(player, target_position):
			return None
		
		enemy_floor = self.get_floor(self.pos)
		cursor_floor = self.get_floor(target_position)
		
		if enemy_floor == cursor_floor:
			if enemy_floor == 'upstairs':
				return 'upstairs'
			else:
				return 'downstairs'
		
		return 'ladder'
	
	def move_on_one_floor(self, target_position, floor):

		# Determine direction to cursor
		direction = target_position - self.pos
		if direction.length_squared() > 0:
			direction = direction.normalize()

		# Calculate velocity and move enemy
		self.velocity = direction * self.speed
		self.pos += self.velocity

		# Keep wasp inside world by changing direction at the edges.
		if floor == 'upstairs':
			if self.pos.x < self.min_x or self.pos.x > self.max_x_upstairs:
				self.velocity.x *= -1
				self.pos.x = max(self.min_x, min(self.max_x_upstairs, self.pos.x))
		else:
			if self.pos.x < self.min_x or self.pos.x > self.max_x_downstairs:
				self.velocity.x *= -1
				self.pos.x = max(self.min_x, min(self.max_x_downstairs, self.pos.x))

		#if self.get_floor(self.pos) == 'upstairs':
		#	if self.pos.y < self.min_y_upstairs or self.pos.y > self.max_y_upstairs:
		#		self.velocity.y *= -1
		#		self.pos.y = max(self.min_y_upstairs, min(self.max_y_upstairs, self.pos.y))
		
		#else:
		#	if self.pos.y < self.min_y_downstairs or self.pos.y > self.max_y_downstairs:
		#		self.velocity.y *= -1
		#		self.pos.y = max(self.min_y_downstairs, min(self.max_y_downstairs, self.pos.y))

		self.rect.center = (round(self.pos.x), round(self.pos.y))

	def move_on_ladder(self, target_position, camera):

		# Determine direction to cursor
		direction = target_position - self.pos
		if direction.length_squared() > 0:
			direction = direction.normalize()

		# Calculate velocity and move enemy
		self.velocity = direction * self.speed
		self.pos += self.velocity

		# Keep wasp inside world by changing direction at the edges.
		if self.pos.x < self.min_x or self.pos.x > self.max_x_downstairs:
			self.pos.x = max(self.min_x, min(self.max_x_downstairs, self.pos.x))

		#if self.get_floor(self.pos) == 'upstairs':
		#	if self.pos.y < self.min_y_upstairs or self.pos.y > self.max_y_upstairs:
		#		self.velocity.y *= -1
		#		self.pos.y = max(self.min_y_upstairs, min(self.max_y_upstairs, self.pos.y))
		
		#else:
		#	if self.pos.y < self.min_y_downstairs or self.pos.y > self.max_y_downstairs:
		#		self.velocity.y *= -1
		#		self.pos.y = max(self.min_y_downstairs, min(self.max_y_downstairs, self.pos.y))

		self.rect.center = (round(self.pos.x), round(self.pos.y))

	
	def follow(self, player, camera):
		target_position = pygame.math.Vector2(pygame.mouse.get_pos())
		target_position.x += camera.offset_x
		target_position.y += camera.offset_y

		path = self.find_path(player, target_position)
		if not path:
			return
		if path == 'upstairs' or path == 'downstairs':
			self.move_on_one_floor(target_position, path)
		if path == 'ladder':
			self.move_on_ladder(target_position, camera)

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
	
	# Silly workaround to make the wasp animation stay in the foreground when capturing with paper.
	#def capture_with_paper(self, groups):
	#	groups.rendered.remove(self)
	#	groups.rendered.add(self)

	# Handles when enemy is released through window
	def release_through_window(self, player):

		# Debug print
		print(f'player released {self.name}')

		# Remove from inventory
		#player.groups.inventory.remove(self)

		self.in_inventory = False

		# Respawn
		self.rect.center = (random.choice(self.enemy_x_locations), random.choice(self.enemy_y_locations))
		self.pos = pygame.math.Vector2(self.rect.center)

		# Update enemy state
		self.captured = False
		self.can_move = True

		# Re-add to enemies group
		#player.groups.rendered.remove(self)
		player.groups.enemies.add(self)

		# Change sound
		self.captured_sound.stop()
		self.idle_sound.play(-1)
		self.released_sound.play(0)

		# Add to player score
		player.score += 1
