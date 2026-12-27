import pygame
from objects import Sprites, Entities
from object_groups import ObjectGroups
from camera import Camera
from debug import debug
from item import ItemLadder
from entity import Enemy, WindowEnemy
from menu import Menu

DEBUG = False

class Game():
	def __init__(self, window_width, window_height, screen, result):
		# Window width and height
		self.window_width = window_width
		self.window_height = window_height

		# Window init and settings
		self.screen = screen
		pygame.display.set_caption('Wasp out!')

		# Fade in effect
		self.fade_surface = pygame.Surface(self.screen.get_size()) # Make a surface that covers the whole screen
		self.fade_surface.fill((0, 0, 0)) # Fill surface with all black
		self.fade_alpha = 255 # Initialize to max value

		# Initialize world
		self.entities = Entities(self.window_width, self.window_height)
		self.sprites = Sprites(self.window_width, self.window_height, self.entities.player)

		# Initialize groups
		self.groups = ObjectGroups(self.sprites, self.entities)

		# Reassign player separate variable for easier accessibility
		self.player = self.entities.player

		# Initialize camera
		self.camera = Camera(0, 0, self.window_width, self.window_height, self.player)

		# Collision
		self.collision = None # item, enemy or None

		# Initialize menu
		self.menu = Menu()

		# Loop booleans
		if result != "restart":
			self.intro = True
		else:
			self.intro = False
		self.running = True

		# Fading in/out
		self.fading_in = True # Initialized to true, will be set to false when fading is done
		self.fading_out = False # Not used yet, but to fade out when game is finished

		# Framerate calculation
		self.dt = 0
		self.clock = pygame.time.Clock()

		# Keep track of which level game is currently on
		self.level = 1

		# Enemy count -> just for testing
		self.enemy_count = 1

	def run(self):
		# Temp
		self.cursor = pygame.cursors.Cursor((0, 0), self.entities.enemy.image)
		pygame.mouse.set_cursor(self.cursor)

		self.intro_loop()

		# Temp
		pygame.mouse.set_cursor(pygame.cursors.Cursor())

		if not self.running:
			return "quit"

		return self.main_loop()

	# Temp game intro loop
	def intro_loop(self):
		key_pressed = False
	
		while self.intro:

			self.screen.fill((177, 96, 2))

			# Draw all intro images
			self.menu.draw(self.screen)

			# Render all intro images
			pygame.display.flip()

			for event in pygame.event.get():
				if event.type == pygame.QUIT:
					self.intro = False
					self.running = False
				
				elif event.type == pygame.MOUSEBUTTONDOWN:
					if event.button == 1:
						key_pressed = True

				action = self.menu.handle_menu(key_pressed)
				if action == "start":
					self.intro = False
				elif action == "quit":
					self.intro = False
					self.running = False

				key_pressed = False

			# Caps the runtime speed to not kill CPU
			self.clock.tick(60)



	# Game main loop
	def main_loop(self):

		while self.running:

			# Update current positions/actions and render state
			self.update()
			self.render()

			# Check for events
			if not self.fading_in:
				for event in pygame.event.get():

					if event.type == pygame.QUIT:
						self.running = False

					if event.type == self.sprites.timer.event:
						self.sprites.timer.update()
				
					if self.level > 1:
						if event.type == self.sprites.window_timer.event and self.sprites.window.opened:
							self.sprites.window_timer.update()
						if not self.sprites.window.opened:
							self.sprites.window_timer.reset_timer()

					# Player actions
					if event.type == pygame.KEYDOWN:

						## INTERACTIONS ##

						# Picking up item, capturing enemy or opening/closing window
						if event.key == pygame.K_e:
							self.player.interaction = 'interact'
						# Dropping item or releasing enemy
						elif event.key == pygame.K_r:
							self.player.interaction = 'inventory'
					
						## INVENTORY ##
						elif event.key == pygame.K_1:
							self.player.interaction = 1
						elif event.key == pygame.K_2:
							self.player.interaction = 2
						elif event.key == pygame.K_3:
							self.player.interaction = 3
						elif event.key == pygame.K_4:
							self.player.interaction = 4

						## MOVEMENT ##
				
						# Moving right
						elif event.key == pygame.K_d or event.key == pygame.K_RIGHT:
							self.player.moving_right = True
						# Moving left
						elif event.key == pygame.K_a or event.key == pygame.K_LEFT:
							self.player.moving_left = True
						# Moving up
						elif event.key == pygame.K_w or event.key == pygame.K_UP:
							self.player.moving_up = True
						# Moving down
						elif event.key == pygame.K_s or event.key == pygame.K_DOWN:
							self.player.moving_down = True
						if event.key == pygame.K_SPACE or event.key == pygame.K_LSHIFT:
							self.player.speedup = True
						# Exit game
						if event.key == pygame.K_ESCAPE:
							self.restart()
							return "go_to_menu"

					### MOUSE BUTTONS ###
					elif event.type == pygame.MOUSEBUTTONDOWN:
						if event.button == 1:
							self.player.interaction = 'click'
						if event.button == 3:
							self.player.interaction = 'deselect'

					### KEY RELEASES ###
					elif event.type == pygame.KEYUP:
						if event.key == pygame.K_d or event.key == pygame.K_RIGHT:
							self.player.moving_right = False
						if event.key == pygame.K_a or event.key == pygame.K_LEFT:
							self.player.moving_left = False
						if event.key == pygame.K_w or event.key == pygame.K_UP:
							self.player.moving_up = False
						if event.key == pygame.K_s or event.key == pygame.K_DOWN:
							self.player.moving_down = False
						if event.key == pygame.K_SPACE or event.key == pygame.K_LSHIFT:
							self.player.speedup = False

				if self.sprites.timer.counter == 0:
					if self.all_wasps_attack() == "restart":
						return "restart"

				if DEBUG:
					debug(self.entities, self.sprites, self.camera)
					print(self.sprites.inventory.print_items())
			
			# Get delta time
			self.dt = self.clock.tick(60) / 1000


		return "quit"

	# Game update current state
	def update(self):
		# If window timer has reached 0, spawn window enemies, and reset the timer.
		if self.sprites.window_timer.counter == 0:
			self.spawn_window_enemies()
			self.sprites.window_timer.reset_timer()

		# Update collision -> 'item', 'enemy' or None
		self.collision = self.player.check_collision(self.camera)

		# Move the player
		if self.player.moving_down or self.player.moving_up \
			or self.player.moving_right or self.player.moving_left:
			self.player.move(self.window_width * 3, self.dt)

		# Handle player interaction
		self.player.handle_interaction(self.collision, self.camera)

		# Returns true if current level has finished, and loads new level
		if self.check_if_level_finished():
			self.load_next_level()

		# Move the camera
		self.camera.move()

		# Move the enemy and synchronize sound
		for enemy in self.groups.enemies:
			enemy.move(self.player, self.camera)

	# Game render current state
	def render(self):

		# Draw background, items and props
		self.groups.draw(self.screen, self.camera, self.groups.rendered)

		# Draw the player
		self.player.draw(self.screen, self.camera)

		# Draw the enemies
		for enemy in self.groups.enemies:
			enemy.draw(self.screen, self.camera)

		# Draw the score
		self.sprites.score.draw(self.screen)

		# Draw the timer
		self.sprites.timer.draw(self.screen)

		# Draw interact_box if any
		if self.collision:
			self.sprites.interact_box.draw(self.screen, self.camera)

		# Draw inventory
		self.sprites.inventory.draw(self.screen)
		
		# Fade in (only at start)
		if self.fading_in:
			self.fade_in()

		# Render all images
		pygame.display.flip()

		# Reset player interaction if there was any
		if self.player.interaction:
			self.player.interaction = None
	
	## FADING IN/OUT ###

	def fade_in(self):
		# Fading in
		if self.fade_alpha > 0:
			self.fade_surface.set_alpha(self.fade_alpha)
			self.screen.blit(self.fade_surface, (0, 0))
			self.fade_alpha = max(0, self.fade_alpha - 5)
		
		# Done fading in
		else:
			self.fading_in = False

			# Start level timer first when fade in is finished
			pygame.time.set_timer(self.sprites.timer.event, 1000)
	
	def fade_out(self):
		# Fading out
		if self.fade_alpha < 255:
			self.fade_surface.set_alpha(self.fade_alpha)
			self.screen.blit(self.fade_surface, (0, 0))
			self.fade_alpha = min(255, self.fade_alpha + 5)
		
		# Done fading out
		else:
			self.fading_out = False
	
	## LEVEL MANAGEMENT ###

	def check_if_level_finished(self):
		# Check if level 1 is finished
		if self.level == 1 and len(self.groups.enemies) == 0:
			return True
		
		# Check if level 2 is finished
		elif self.level == 2 and len(self.groups.enemies) == 0:
			for item in self.groups.lure_items:
				item.remove(self.groups.inventory)
				item.remove(self.groups.items)
				item.remove(self.groups.rendered)
			return True
		
		# If level is not finished -> return False
		return False

	def load_next_level(self):
		self.level += 1
		match self.level:
			case 2:
				self.load_level_2()
			case 3:
				self.load_level_3()
	
	def load_level_2(self):

		# Spawns 5 new enemies
		for count in range(5):
			new_enemy = Enemy('Enemy', 175, 200, 1, 10)
			new_enemy.ladder = self.sprites.ladder
			self.groups.enemies.add(new_enemy)
			self.enemy_count += 1

		# Enables fridge item openable to true	
		self.sprites.fridge.openable = True

		# Set timer to new level
		self.sprites.timer.start_new_level()
	
	def load_level_3(self):
		# Spawns 20 new enemies
		for count in range(20):
			new_enemy = Enemy('Enemy', 175, 200, 1, 10)
			new_enemy.ladder = self.sprites.ladder
			self.groups.enemies.add(new_enemy)
			self.enemy_count += 1
		
		# Set timer to new level
		self.sprites.timer.start_new_level()
	
	def all_wasps_attack(self):
		if self.sprites.window.opened:
			self.sprites.window.close_item()
		for enemy in self.groups.enemies:
			enemy.move_random = False
			enemy.move_attack = True
		if self.groups.enemies and all(enemy.finished_move_attack for enemy in self.groups.enemies):
			self.restart()
			return "restart"

	def spawn_window_enemies(self):
		for count in range(2):
			new_enemy = WindowEnemy('Enemy', self.sprites.window.rect.centerx, self.sprites.window.rect.centery, 1, 10)
			new_enemy.ladder = self.sprites.ladder
			self.groups.enemies.add(new_enemy)
			self.enemy_count += 1

	def restart(self):
		# Reset cursor
		pygame.mouse.set_cursor(pygame.cursors.Cursor())
		
		# Stop all playing sounds
		pygame.mixer.stop()

		return True