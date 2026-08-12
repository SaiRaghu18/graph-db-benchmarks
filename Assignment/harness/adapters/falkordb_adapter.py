"""
Adapter for FalkorDB / RedisGraph (Redis-backed Graph Engine)
"""

import time
from typing import Dict, List, Any
from harness.base import BaseGraphAdapter

try:
    from falkordb import FalkorDB
except ImportError:
    FalkorDB = None

class FalkorDBAdapter(BaseGraphAdapter):
    def __init__(self, config: dict):
        super().__init__(name="FalkorDB", db_type="Cypher (Redis-backed)", config=config)
        self.host = config.get("FALKORDB_HOST", "localhost")
        self.port = int(config.get("FALKORDB_PORT", 6379))
        self.password = config.get("FALKORDB_PASSWORD", None)
        self.db = None
        self.graph = None

    def connect(self) -> bool:
        if FalkorDB is None:
            print("[!] FalkorDB library not installed. Skipping.")
            return False
        try:
            self.db = FalkorDB(host=self.host, port=self.port, password=self.password, socket_timeout=3.0)
            self.graph = self.db.select_graph("social_benchmark")
            return True
        except Exception as e:
            print(f"[!] FalkorDB connection failed: {e}")
            return False

    def close(self):
        pass

    def clear_database(self):
        try:
            self.graph.delete()
        except Exception:
            pass
        self.graph = self.db.select_graph("social_benchmark")

    def setup_indexes(self):
        queries = [
            "CREATE INDEX FOR (u:User) ON (u.id)",
            "CREATE INDEX FOR (u:User) ON (u.city)",
            "CREATE INDEX FOR (u:User) ON (u.age)"
        ]
        for q in queries:
            try:
                self.graph.query(q)
            except Exception:
                pass

    def load_nodes(self, nodes: List[Dict[str, Any]], batch_size: int = 500) -> float:
        t0 = time.perf_counter()
        for i in range(0, len(nodes), batch_size):
            batch = nodes[i:i + batch_size]
            query = "UNWIND $batch AS row CREATE (u:User {id: row.id, name: row.name, age: row.age, city: row.city, score: row.score})"
            self.graph.query(query, {"batch": batch})
        t1 = time.perf_counter()
        return t1 - t0

    def load_edges(self, edges: List[Dict[str, Any]], batch_size: int = 1000) -> float:
        t0 = time.perf_counter()
        for i in range(0, len(edges), batch_size):
            batch = edges[i:i + batch_size]
            query = """
            UNWIND $batch AS row
            MATCH (a:User {id: row.source_id})
            MATCH (b:User {id: row.target_id})
            CREATE (a)-[:FOLLOWS {weight: row.weight, since_year: row.since_year}]->(b)
            """
            self.graph.query(query, {"batch": batch})
        t1 = time.perf_counter()
        return t1 - t0

    def query_1hop(self, node_id: str) -> List[Any]:
        query = "MATCH (u:User {id: $id})-[:FOLLOWS]->(m:User) RETURN m.id"
        res = self.graph.query(query, {"id": node_id})
        return [r[0] for r in res.result_set]

    def query_2hop(self, node_id: str) -> List[Any]:
        query = "MATCH (u:User {id: $id})-[:FOLLOWS*2]->(m:User) RETURN DISTINCT m.id"
        res = self.graph.query(query, {"id": node_id})
        return [r[0] for r in res.result_set]

    def query_3hop(self, node_id: str) -> List[Any]:
        query = "MATCH (u:User {id: $id})-[:FOLLOWS*3]->(m:User) RETURN DISTINCT m.id"
        res = self.graph.query(query, {"id": node_id})
        return [r[0] for r in res.result_set]

    def query_point_lookup(self, node_id: str) -> Dict[str, Any]:
        query = "MATCH (u:User {id: $id}) RETURN u.id, u.name, u.city, u.age"
        res = self.graph.query(query, {"id": node_id})
        if res.result_set:
            r = res.result_set[0]
            return {"id": r[0], "name": r[1], "city": r[2], "age": r[3]}
        return {}

    def query_indexed_lookup(self, city: str, min_age: int) -> List[Dict[str, Any]]:
        query = "MATCH (u:User) WHERE u.city = $city AND u.age >= $min_age RETURN u.id, u.name"
        res = self.graph.query(query, {"city": city, "min_age": min_age})
        return [{"id": r[0], "name": r[1]} for r in res.result_set]

    def query_aggregation(self) -> List[Dict[str, Any]]:
        query = "MATCH (u:User) RETURN u.city, count(u) as count ORDER BY count DESC"
        res = self.graph.query(query)
        return [{"city": r[0], "count": r[1]} for r in res.result_set]

    def write_single_edge(self, src_id: str, tgt_id: str):
        query = "MATCH (a:User {id: $src}) MATCH (b:User {id: $tgt}) CREATE (a)-[:FOLLOWS {weight: 1.0, since_year: 2026}]->(b)"
        self.graph.query(query, {"src": src_id, "tgt": tgt_id})

    def get_footprint(self) -> Dict[str, Any]:
        return {
            "tier": "FalkorDB Open Source / Docker",
            "vcpu": "0.5 vCPU",
            "memory": "256 MB RAM limit",
            "storage": "Redis RAM / RDB snapshot",
            "observable_metrics": "Redis memory maxmemory=256mb"
        }
