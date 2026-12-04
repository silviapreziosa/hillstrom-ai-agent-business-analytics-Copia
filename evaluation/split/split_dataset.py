import csv
import random
import hashlib
from pathlib import Path
from collections import defaultdict

root = Path.home() / "hillstrom-agent-v2"
source = Path.home() / "my-analysis/data/raw/hillstorm_no_indices.csv"
seed = 20261123
rng = random.Random(seed)

with source.open(newline="") as f:
    reader = csv.DictReader(f)
    columns = reader.fieldnames
    rows = list(reader)

groups = defaultdict(list)
for row in rows:
    groups[row["segment"]].append(row)

development = []
holdout = []

for segment in sorted(groups):
    group = groups[segment]
    rng.shuffle(group)
    n_holdout = round(len(group) * 0.20)
    holdout.extend(group[:n_holdout])
    development.extend(group[n_holdout:])

rng.shuffle(development)
rng.shuffle(holdout)

for name, data in [
    ("development", development),
    ("holdout", holdout),
]:
    destination = root / name / "data/raw/hillstorm_no_indices.csv"
    with destination.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(data)
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    print(f"{name}: {len(data)} rows | SHA-256: {digest}")

assert len(rows) == len(development) + len(holdout)
print(f"Original: {len(rows)} rows")
print("Split completed. Original dataset unchanged.")
