import csv, random

random.seed(1)
with open("drops.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "x", "y", "load", "start", "end"])
    w.writerow([0, 0, 0, 0, 0, 480])  # depot
    for i in range(1, 16):
        start = random.choice([0, 60, 120, 180, 240])
        w.writerow([i, random.randint(-10, 10), random.randint(-10, 10),
                    random.randint(50, 200), start, start + 180])
        