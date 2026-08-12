"""
Metrics and Statistical Analysis for Benchmark Suite.
Calculates p50, p95, p99 latencies, throughput (QPS), and data ingest rates.
"""

import numpy as np
from typing import List, Dict, Any

class MetricSummary:
    def __init__(self, latencies_ms: List[float], total_time_sec: float = 0.0, total_ops: int = 0):
        self.latencies_ms = latencies_ms
        self.total_time_sec = total_time_sec
        self.total_ops = total_ops or len(latencies_ms)

    def to_dict(self) -> Dict[str, Any]:
        if not self.latencies_ms:
            return {
                "count": 0,
                "p50_ms": 0.0,
                "p95_ms": 0.0,
                "p99_ms": 0.0,
                "mean_ms": 0.0,
                "std_ms": 0.0,
                "min_ms": 0.0,
                "max_ms": 0.0,
                "qps": 0.0
            }

        arr = np.array(self.latencies_ms)
        qps = (self.total_ops / self.total_time_sec) if self.total_time_sec > 0 else 0.0

        return {
            "count": len(arr),
            "p50_ms": round(float(np.percentile(arr, 50)), 3),
            "p95_ms": round(float(np.percentile(arr, 95)), 3),
            "p99_ms": round(float(np.percentile(arr, 99)), 3),
            "mean_ms": round(float(np.mean(arr)), 3),
            "std_ms": round(float(np.std(arr)), 3),
            "min_ms": round(float(np.min(arr)), 3),
            "max_ms": round(float(np.max(arr)), 3),
            "qps": round(qps, 2)
        }
