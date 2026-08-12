"""
Plotting module to render publication-grade benchmark visualization charts.
"""

import os
import json
import matplotlib.pyplot as plt
import numpy as np

def create_charts(json_path="results/results.json", output_dir="assets"):
    if not os.path.exists(json_path):
        print(f"[!] Results JSON not found at {json_path}. Skipping plot creation.")
        return

    os.makedirs(output_dir, exist_ok=True)
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    db_names = list(data.keys())
    colors = ["#2563EB", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6"]

    # 1. Ingest Throughput Plot
    plt.figure(figsize=(9, 5))
    nodes_qps = [data[db]["ingest"]["nodes_per_sec"] for db in db_names]
    edges_qps = [data[db]["ingest"]["edges_per_sec"] for db in db_names]

    x = np.arange(len(db_names))
    width = 0.35

    plt.bar(x - width/2, nodes_qps, width, label='Nodes/sec', color='#3B82F6')
    plt.bar(x + width/2, edges_qps, width, label='Edges/sec', color='#10B981')

    plt.xlabel('Database Platform', fontweight='bold')
    plt.ylabel('Throughput (Ops / sec)', fontweight='bold')
    plt.title('Data Ingestion Throughput Parity (10k Nodes, 100k Edges)', fontsize=12, fontweight='bold')
    plt.xticks(x, db_names)
    plt.legend()
    plt.grid(axis='y', linestyle='--', alpha=0.5)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "ingest_throughput.png"), dpi=300)
    plt.close()

    # 2. Graph Traversal Latency (p50 and p95)
    plt.figure(figsize=(10, 5))
    hops = ["1-hop", "2-hop", "3-hop"]
    x_h = np.arange(len(hops))
    w_h = 0.15

    for idx, db in enumerate(db_names):
        p95_vals = [
            data[db]["traversal"]["1-hop"]["p95_ms"],
            data[db]["traversal"]["2-hop"]["p95_ms"],
            data[db]["traversal"]["3-hop"]["p95_ms"]
        ]
        plt.bar(x_h + (idx - len(db_names)/2)*w_h, p95_vals, w_h, label=db, color=colors[idx % len(colors)])

    plt.xlabel('Traversal Depth', fontweight='bold')
    plt.ylabel('p95 Latency (ms)', fontweight='bold')
    plt.title('Multi-Hop Traversal Latency (p95)', fontsize=12, fontweight='bold')
    plt.xticks(x_h, hops)
    plt.legend()
    plt.grid(axis='y', linestyle='--', alpha=0.5)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "traversal_latency.png"), dpi=300)
    plt.close()

    # 3. Concurrency Sweep Plot (1, 10, 40 clients)
    plt.figure(figsize=(9, 5))
    concurrency_keys = [1, 10, 40]

    for idx, db in enumerate(db_names):
        if "mixed_concurrency" in data[db]:
            qps_vals = [data[db]["mixed_concurrency"][str(c)]["qps"] for c in concurrency_keys if str(c) in data[db]["mixed_concurrency"]]
            plt.plot(concurrency_keys[:len(qps_vals)], qps_vals, marker='o', linewidth=2.5, label=db, color=colors[idx % len(colors)])

    plt.xlabel('Concurrent Client Workers', fontweight='bold')
    plt.ylabel('Sustained Throughput (QPS)', fontweight='bold')
    plt.title('Mixed Read/Write Concurrency Scaling (80% Read / 20% Write)', fontsize=12, fontweight='bold')
    plt.xticks(concurrency_keys)
    plt.legend()
    plt.grid(True, linestyle='--', alpha=0.5)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "concurrency_throughput.png"), dpi=300)
    plt.close()

    print(f"[OK] Verification charts exported successfully to '{output_dir}/'")

if __name__ == "__main__":
    create_charts()
