import pygame
import csv
import sys
from collections import defaultdict

# Window and panel settings
WINDOW_WIDTH, WINDOW_HEIGHT = 1000, 800
PANEL_WIDTH = 250
DISPLAY_WIDTH = WINDOW_WIDTH - PANEL_WIDTH

# Colors
BG_COLOR = (50, 50, 50)
FOOD_COLOR = (255, 255, 255)
PANEL_BG = (220, 220, 220)
TEXT_COLOR = (0, 0, 0)

CRITTER_COLORS = {
    "proto": (0, 0, 255),
    "pred-like": (255, 0, 0),
    "giver": (0, 255, 0),
    "taker": (255, 255, 0),
    "balancer": (0, 255, 255),
    "hoarder": (128, 0, 128),
    "parasite": (255, 165, 0),
    "nomad": (128, 128, 128),
    "socialite": (255, 192, 203),
    "scavenger": (139, 69, 19),
    "defender": (0, 128, 0),
    "explorer": (75, 0, 130)
}

CELL_RADIUS = 5
FOOD_RADIUS = 3

class DigiSoupVisualizer:
    def __init__(self, csv_file):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("DigiSoup CSV Visualizer")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Arial", 16)

        self.csv_file = csv_file
        self.data = self.load_csv()
        self.ud_index = 0
        self.paused = False
        self.speed = 60  # Frames per second

    def load_csv(self):
        """
        Load CSV data into a structured dict: UD -> critter positions, types, food positions.
        Expected CSV columns: UD,X,Y,Type,Energy
        """
        data = defaultdict(lambda: {"critters": [], "food": []})
        with open(self.csv_file, newline='') as f:
            reader = csv.DictReader(f)
            for row in reader:
                ud = int(row["UD"])
                if row.get("Type"):  # Critter
                    data[ud]["critters"].append({
                        "x": float(row["X"]),
                        "y": float(row["Y"]),
                        "type": row["Type"]
                    })
                else:  # Food
                    data[ud]["food"].append({
                        "x": float(row["X"]),
                        "y": float(row["Y"])
                    })
        return data

    def draw_panel(self, ud_data):
        # Draw left panel
        pygame.draw.rect(self.screen, PANEL_BG, (0, 0, PANEL_WIDTH, WINDOW_HEIGHT))
        y = 10
        total_critters = len(ud_data["critters"])
        total_food = len(ud_data["food"])
        self.screen.blit(self.font.render(f"UD: {self.ud_index}", True, TEXT_COLOR), (10, y))
        y += 30
        self.screen.blit(self.font.render(f"Total Critters: {total_critters}", True, TEXT_COLOR), (10, y))
        y += 20
        self.screen.blit(self.font.render(f"Total Food: {total_food}", True, TEXT_COLOR), (10, y))
        y += 30
        # Critter type counts
        type_counts = defaultdict(int)
        for c in ud_data["critters"]:
            type_counts[c["type"]] += 1
        self.screen.blit(self.font.render("Critter Types:", True, TEXT_COLOR), (10, y))
        y += 20
        for t, count in type_counts.items():
            self.screen.blit(self.font.render(f"{t}: {count}", True, TEXT_COLOR), (10, y))
            y += 20

    def draw_critters_food(self, ud_data):
        # Draw critters and food
        scale_x = (WINDOW_WIDTH - PANEL_WIDTH) / 2000
        scale_y = WINDOW_HEIGHT / 2000
        # Food
        for f in ud_data["food"]:
            fx, fy = f["x"] * scale_x + PANEL_WIDTH, f["y"] * scale_y
            pygame.draw.circle(self.screen, FOOD_COLOR, (int(fx), int(fy)), FOOD_RADIUS)
        # Critters
        for c in ud_data["critters"]:
            cx, cy = c["x"] * scale_x + PANEL_WIDTH, c["y"] * scale_y
            color = CRITTER_COLORS.get(c["type"], (255, 255, 255))
            pygame.draw.circle(self.screen, color, (int(cx), int(cy)), CELL_RADIUS)

    def run(self):
        running = True
        ud_keys = sorted(self.data.keys())
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        self.paused = not self.paused
                    elif event.key == pygame.K_RIGHT:
                        self.ud_index = min(self.ud_index + 1, len(ud_keys) - 1)
                    elif event.key == pygame.K_LEFT:
                        self.ud_index = max(self.ud_index - 1, 0)

            if not self.paused:
                if self.ud_index < len(ud_keys) - 1:
                    self.ud_index += 1

            self.screen.fill(BG_COLOR)
            current_ud = ud_keys[self.ud_index]
            ud_data = self.data[current_ud]

            self.draw_critters_food(ud_data)
            self.draw_panel(ud_data)

            pygame.display.flip()
            self.clock.tick(self.speed)

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    csv_path = "data/metrics_full.csv"  # Update with your CSV
    viz = DigiSoupVisualizer(csv_path)
    viz.run()
