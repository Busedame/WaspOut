import pygame

# Every group in the world and their initial members are here.
class ObjectGroups:
	def __init__(self, sprites, entities):
		# Intro
		self.intro = pygame.sprite.Group(
			sprites.bg_upstairs,
			sprites.bg_downstairs,
			sprites.ladder,
			sprites.kitchen_picture,
			sprites.fridge,
			sprites.kettle,
			sprites.flower,
			sprites.oven,
			sprites.plates,
			sprites.kitchen_counter1,
			sprites.kitchen_counter2,
			sprites.kitchen_counter3,
			sprites.sink,
			sprites.window,
			sprites.paper,
			sprites.logo,
			sprites.press_space
		)

		# Outro
		self.outro = pygame.sprite.Group(sprites.bg_upstairs, sprites.fridge, sprites.logo)

		# Characters
		self.player = pygame.sprite.GroupSingle(entities.player)
		self.enemies = pygame.sprite.Group(entities.enemy)

		# All items in game
		self.items = pygame.sprite.Group(sprites.window, sprites.paper, sprites.ladder, sprites.glass, sprites.fridge, sprites.soda, sprites.pizza)

		# Items currently carried
		self.inventory = pygame.sprite.Group()

		# Props
		self.props = pygame.sprite.Group(sprites.kitchen_picture, sprites.oven, sprites.kitchen_counter1, sprites.kitchen_counter2, sprites.kitchen_counter3, sprites.sink, sprites.plates, sprites.kettle, sprites.flower, sprites.bed)

		# UI
		self.UI = pygame.sprite.Group(sprites.interact_box, sprites.inventory, sprites.score, sprites.timer, sprites.window_timer)

		# Objects belonging to each floor
		self.upstairs = pygame.sprite.Group(
			sprites.bg_upstairs,
			sprites.fridge,
			sprites.oven,
			sprites.window,
			sprites.paper,
			entities.enemy,
			entities.player
		)
		self.downstairs = pygame.sprite.Group(
			sprites.bg_downstairs,
			sprites.ladder
		)

		# All objects currently rendered (can be bg_upstairs, items, props)
		self.rendered = pygame.sprite.Group(
			sprites.bg_upstairs,
			sprites.bg_downstairs,
			sprites.ladder,
			sprites.kitchen_picture,
			sprites.kettle,
			sprites.oven,
			sprites.plates,
			sprites.kitchen_counter1,
			sprites.kitchen_counter2,
			sprites.kitchen_counter3,
			sprites.fridge,
			sprites.sink,
			sprites.flower,
			sprites.window,
			sprites.bed,
			sprites.sofa,
			sprites.bookshelf,
			sprites.monstera,
			sprites.livingroom_picture,
			sprites.toilet,
			sprites.palm_tree,
			sprites.mirror,
			sprites.bathroom_sink,
			sprites.shower,
			sprites.dresser,
			sprites.bedroom_picture,
			self.items
		)

		self.lure_items = pygame.sprite.Group(sprites.soda, sprites.pizza)

		# Assign properties to player
		entities.player.inventory = self.inventory
		entities.player.groups = self
		entities.player.sprites = sprites
		entities.player.glass = sprites.glass
		entities.player.paper = sprites.paper

		# Assign properties to enemy
		entities.enemy.ladder = sprites.ladder

		# Assign inventory group to inventory 
		sprites.inventory.inventory = self.inventory


	# A custom draw method to make sure camera movement works.
	# Calls each sprite's individual draw method.
	def draw(self, screen, camera, group):
		for sprite in group:
			sprite.draw(screen, camera)
