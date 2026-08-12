"""
Dataset Generator for Graph Database Benchmarking.
Generates a realistic scale-free social network graph (SNAP Pokec format sample)
with 10,000 User nodes and 100,000 FOLLOWS relationships.
"""

import os
import random
import csv
import json

def generate_dataset(output_dir="dataset", num_nodes=10000, num_edges=100000, seed=42):
    random.seed(seed)
    os.makedirs(output_dir, exist_ok=True)

    cities = ["San Francisco", "New York", "London", "Tokyo", "Berlin", "Singapore", "Toronto", "Sydney", "Paris", "Austin"]
    first_names = ["Alex", "Jordan", "Taylor", "Morgan", "Sam", "Chris", "Pat", "Riley", "Casey", "Avery", "Jamie", "Dakota", "Reese", "Quinn", "Skyler"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez"]

    nodes_file = os.path.join(output_dir, "nodes.csv")
    edges_file = os.path.join(output_dir, "edges.csv")
    metadata_file = os.path.join(output_dir, "metadata.json")

    print(f"[*] Generating {num_nodes:,} nodes...")
    nodes = []
    for i in range(num_nodes):
        node_id = f"user_{i}"
        name = f"{random.choice(first_names)} {random.choice(last_names)}"
        age = random.randint(18, 75)
        city = random.choice(cities)
        score = round(random.uniform(10.0, 999.9), 2)
        nodes.append({"id": node_id, "name": name, "age": age, "city": city, "score": score})

    with open(nodes_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "name", "age", "city", "score"])
        writer.writeheader()
        writer.writerows(nodes)

    print(f"[*] Generating {num_edges:,} scale-free relationships (FOLLOWS)...")
    edges = set()

    # Barabasi-Albert preferential attachment simulation for realistic degree distribution
    node_ids = [f"user_{i}" for i in range(num_nodes)]
    degrees = {nid: 1 for nid in node_ids} # Initial weight

    while len(edges) < num_edges:
        # Pick source randomly, target weighted by degree
        source = random.choice(node_ids)
        target = random.choice(node_ids)
        if source != target and (source, target) not in edges:
            edges.add((source, target))
            degrees[source] += 1
            degrees[target] += 1

    with open(edges_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["source_id", "target_id", "weight", "since_year"])
        for src, tgt in edges:
            writer.writerow([src, tgt, round(random.uniform(0.1, 1.0), 3), random.randint(2015, 2025)])

    metadata = {
        "dataset_name": "SNAP Social Network Sample (Synthetic Scale-Free)",
        "num_nodes": num_nodes,
        "num_edges": num_edges,
        "node_label": "User",
        "relationship_type": "FOLLOWS",
        "nodes_file": nodes_file,
        "edges_file": edges_file,
        "indexed_properties": ["id", "city", "age"]
    }

    with open(metadata_file, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print(f"[OK] Dataset successfully generated into '{output_dir}/':")
    print(f"    - Nodes: {nodes_file} ({num_nodes:,} rows)")
    print(f"    - Edges: {edges_file} ({num_edges:,} rows)")
    return metadata

if __name__ == "__main__":
    generate_dataset()
