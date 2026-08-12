"""
Executor module to orchestrate warmups, single-threaded queries, and multi-threaded concurrency sweeps.
"""

import time
import random
import concurrent.futures
from typing import Dict, List, Any, Callable
from harness.base import BaseGraphAdapter
from harness.metrics import MetricSummary

class BenchmarkExecutor:
    def __init__(self, adapter: BaseGraphAdapter, iterations: int = 100, warmup: int = 20):
        self.adapter = adapter
        self.iterations = iterations
        self.warmup = warmup

    def run_query_workload(self, query_fn: Callable[[str], Any], node_ids: List[str]) -> MetricSummary:
        """Run a query workload over random node sample with warmup."""
        # 1. Warmup
        warmup_sample = random.choices(node_ids, k=min(self.warmup, len(node_ids)))
        for nid in warmup_sample:
            try:
                query_fn(nid)
            except Exception:
                pass

        # 2. Measured run
        latencies = []
        sample = [random.choice(node_ids) for _ in range(self.iterations)]

        start_total = time.perf_counter()
        for nid in sample:
            t0 = time.perf_counter()
            try:
                query_fn(nid)
                t1 = time.perf_counter()
                latencies.append((t1 - t0) * 1000.0)
            except Exception as e:
                pass
        end_total = time.perf_counter()

        return MetricSummary(latencies, total_time_sec=(end_total - start_total), total_ops=len(latencies))

    def run_noarg_workload(self, query_fn: Callable[[], Any]) -> MetricSummary:
        """Run query with no arguments (e.g. aggregations)."""
        for _ in range(self.warmup):
            try:
                query_fn()
            except Exception:
                pass

        latencies = []
        start_total = time.perf_counter()
        for _ in range(self.iterations):
            t0 = time.perf_counter()
            try:
                query_fn()
                t1 = time.perf_counter()
                latencies.append((t1 - t0) * 1000.0)
            except Exception:
                pass
        end_total = time.perf_counter()

        return MetricSummary(latencies, total_time_sec=(end_total - start_total), total_ops=len(latencies))

    def run_filtered_workload(self, query_fn: Callable[[str, int], Any], cities: List[str]) -> MetricSummary:
        """Run filtered/indexed lookup workload."""
        for _ in range(self.warmup):
            try:
                query_fn(random.choice(cities), random.randint(20, 50))
            except Exception:
                pass

        latencies = []
        start_total = time.perf_counter()
        for _ in range(self.iterations):
            city = random.choice(cities)
            min_age = random.randint(20, 50)
            t0 = time.perf_counter()
            try:
                query_fn(city, min_age)
                t1 = time.perf_counter()
                latencies.append((t1 - t0) * 1000.0)
            except Exception:
                pass
        end_total = time.perf_counter()

        return MetricSummary(latencies, total_time_sec=(end_total - start_total), total_ops=len(latencies))

    def run_concurrent_mixed_workload(self, node_ids: List[str], concurrency_levels: List[int] = [1, 10, 40], duration_sec: int = 10) -> Dict[int, MetricSummary]:
        """
        Mixed read/write concurrent sweep (80% read 2-hop, 20% single edge write).
        Sustained QPS across concurrency levels.
        """
        results = {}

        for threads in concurrency_levels:
            stop_flag = False
            latencies = []
            ops_count = 0

            def worker_task(thread_id: int):
                nonlocal ops_count
                local_latencies = []
                while not stop_flag:
                    t0 = time.perf_counter()
                    try:
                        # 80% Read (2-hop), 20% Write
                        if random.random() < 0.8:
                            nid = random.choice(node_ids)
                            self.adapter.query_2hop(nid)
                        else:
                            src = random.choice(node_ids)
                            tgt = random.choice(node_ids)
                            self.adapter.write_single_edge(src, tgt)

                        t1 = time.perf_counter()
                        local_latencies.append((t1 - t0) * 1000.0)
                    except Exception:
                        pass
                return local_latencies

            t_start = time.perf_counter()
            with concurrent.futures.ThreadPoolExecutor(max_workers=threads) as executor:
                futures = [executor.submit(worker_task, i) for i in range(threads)]
                time.sleep(duration_sec)
                stop_flag = True

                for fut in concurrent.futures.as_completed(futures):
                    res = fut.result()
                    latencies.extend(res)
                    ops_count += len(res)
            t_end = time.perf_counter()

            results[threads] = MetricSummary(latencies, total_time_sec=(t_end - t_start), total_ops=ops_count)

        return results
