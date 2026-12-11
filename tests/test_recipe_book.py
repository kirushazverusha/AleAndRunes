import unittest

from ui.ui import get_recipe_supply
from game.towers.towers_setup import RECIPES
from game.towers.runes import get_recipe_cells
from game.waves.wave_manager import create_recipe_tower


class RecipeBookTests(unittest.TestCase):
    def test_composite_recipe_counts_and_builds_from_exact_ingredients(self):
        recipe = RECIPES['ragnarok']
        field = {}
        for i, item in enumerate(recipe['ingredients']):
            field[(i, 1)] = ({'type': 'recipe_tower', 'recipe': item[1]}
                             if item[0] == 'recipe' else
                             {'type': 'tower', 'rune': item[1], 'level': item[2]})
        required, counts, hand = get_recipe_supply(recipe, [], field)
        self.assertEqual(counts, required)
        self.assertTrue(all(count == 1 for count in required.values()))
        self.assertTrue(all(count == 0 for count in hand.values()))
        cells = get_recipe_cells('ragnarok', field)
        self.assertEqual(len(cells), 4)
        create_recipe_tower('ragnarok', cells, field, {}, selected_cell=cells[0])
        self.assertEqual(field[cells[0]]['recipe'], 'ragnarok')
        self.assertEqual(sum(data['type'] == 'wall' for data in field.values()), 3)

    def test_supply_ignores_wrong_levels(self):
        recipe = {"rune_types": ["Совело", "Совело", "Совело"], "rune_level": 1}
        hand = [{"type": "Совело", "level": 1}, {"type": "Совело", "level": 2}]
        field = {(1, 1): {"type": "tower", "rune": "Совело", "level": 2}}

        required, field_counts, hand_counts = get_recipe_supply(recipe, hand, field)

        self.assertEqual(required, {"Совело": 3})
        self.assertEqual(field_counts, {})
        self.assertEqual(hand_counts, {"Совело": 1})

    def test_supply_counts_each_required_type(self):
        recipe = {"rune_types": ["Уруз", "Иса", "Совело"], "rune_level": 1}
        hand = [{"type": "Иса", "level": 1}]
        field = {
            (1, 1): {"type": "tower", "rune": "Уруз", "level": 1},
            (2, 1): {"type": "tower", "rune": "Совело", "level": 1},
        }

        self.assertEqual(
            get_recipe_supply(recipe, hand, field),
            ({"Уруз": 1, "Иса": 1, "Совело": 1},
             {"Уруз": 1, "Совело": 1},
             {"Иса": 1}),
        )


if __name__ == "__main__":
    unittest.main()
