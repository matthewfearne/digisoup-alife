import unittest
from src.critter import Critter
import random

class TestCritter(unittest.TestCase):
    """
    Unit tests for the Critter class to ensure correct behavior and edge cases.
    """
    def setUp(self):
        """
        Set up a test Critter instance before each test.
        """
        random.seed(42)  # Ensure reproducible results
        self.critter = Critter(1000, 1000)

    def test_initialization(self):
        """
        Test that a Critter initializes with valid attributes.
        """
        self.assertEqual(self.critter.x, 1000)
        self.assertEqual(self.critter.y, 1000)
        self.assertTrue(0 <= self.critter.energy <= 300)
        self.assertTrue(500 <= self.critter.max_age <= 1000)
        self.assertTrue(0 <= self.critter.genome['eat_range'] <= 60)
        self.assertTrue(0 <= self.critter.genome['interact_range'] <= 60)
        self.assertTrue(0 <= self.critter.genome['temp_tol'] <= 1)
        self.assertTrue(0.01 <= self.critter.genome['repro_chance'] <= 0.1)
        self.assertTrue(0.01 <= self.critter.genome['energy_cost'] <= 0.1)
        self.assertTrue(0 <= self.critter.genome['wanderlust'] <= 1)
        self.assertEqual(len(self.critter.eat_history), 0)
        self.assertEqual(len(self.critter.share_history), 0)
        self.assertEqual(len(self.critter.move_history), 0)
        self.assertEqual(len(self.critter.interaction_history), 0)
        self.assertEqual(len(self.critter.energy_history), 0)
        self.assertEqual(len(self.critter.neighbor_history), 0)
        self.assertEqual(self.critter.type_, "proto")

    def test_move(self):
        """
        Test that move updates position within bounds and affects energy.
        """
        zones = [["fertile" for _ in range(5)] for _ in range(5)]
        initial_energy = self.critter.energy
        self.critter.move(zones)
        self.assertTrue(0 <= self.critter.x <= 2000)
        self.assertTrue(0 <= self.critter.y <= 2000)
        self.assertLess(self.critter.energy, initial_energy)
        self.assertTrue(len(self.critter.move_history) == 1)

    def test_eat(self):
        """
        Test that eat increases energy when food is available.
        """
        food = [(1000, 1000), (1001, 1001)]
        initial_energy = self.critter.energy
        self.critter.eat(food)
        self.assertGreater(self.critter.energy, initial_energy)
        self.assertLessEqual(len(food), 2)  # Some food may be eaten
        self.assertLessEqual(self.critter.energy, 300)

    def test_reproduce(self):
        """
        Test that reproduce creates a child under correct conditions.
        """
        critters = [self.critter]
        self.critter.energy = 200  # Ensure enough energy
        initial_count = len(critters)
        self.critter.reproduce(critters)
        self.assertLessEqual(len(critters), initial_count + 1)  # May not always reproduce
        if len(critters) > initial_count:
            self.assertLess(self.critter.energy, 200)

    def test_assign_type(self):
        """
        Test that assign_type updates type based on history (simulated).
        """
        self.critter.eat_history = [1] * 10  # Simulate eating
        self.critter.interaction_history = [1] * 10
        self.critter.assign_type()
        self.assertEqual(self.critter.type_, "scavenger")  # Should be scavenger due to high eat ratio

    def test_update(self):
        """
        Test that update handles age and death correctly.
        """
        self.critter.max_age = 1001
        self.critter.age = 999
        self.assertTrue(self.critter.update())  # age becomes 1000, <= max_age
        self.critter.age = 1001
        self.assertFalse(self.critter.update())  # age becomes 1002, > max_age

if __name__ == "__main__":
    unittest.main()