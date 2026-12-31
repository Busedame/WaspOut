import pygame
from entity import Enemy, WindowEnemy

class Levels():
	def __init__(self, groups, sprites, enemy_count):
		self.current = 1
		self.groups = groups
		self.sprites = sprites
		self.enemy_count = enemy_count

	## LEVEL MANAGEMENT ###

	def check_if_level_finished(self):
		# Check if level 1 is finished
		if self.current == 1 and len(self.groups.enemies) == 0:
			return True
		
		# Check if level 2 is finished
		elif self.current == 2 and len(self.groups.enemies) == 0:
			for item in self.groups.lure_items:
				item.remove(self.groups.inventory)
				item.remove(self.groups.items)
				item.remove(self.groups.rendered)
			return True

		# If level is not finished -> return False
		return False

	def load_next_level(self):
		self.current += 1
		match self.current:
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
		# TBD!!
		# Spawns 20 new enemies
		pygame.mixer.set_num_channels(40) # Temp to keep sound playing - I think issue was running out of channels for level 3.

		for count in range(20):
			new_enemy = Enemy('Enemy', 175, 200, 1, 10)
			new_enemy.ladder = self.sprites.ladder
			self.groups.enemies.add(new_enemy)
			self.enemy_count += 1
		
		# Set timer to new level
		self.sprites.timer.start_new_level()
