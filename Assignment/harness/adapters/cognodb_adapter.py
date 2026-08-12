"""
Adapter for CognoDB Cloud using official Neo4j Python driver over bolt+s://
"""

import time
from typing import Dict, List, Any
try:
    from neo4j import GraphDatabase, Driver
except ImportError:
    GraphDatabase = None
    Driver = None
from harness.base import BaseGraphAdapter

class CognoDBAdapter(BaseGraphAdapter):
    def __init__(self, config: dict):
        super().__init__(name="CognoDB Cloud", db_type="Cypher (Bolt+s)", config=config)
        self.uri = config.get("COGNODB_URI", "")
        self.user = config.get("COGNODB_USER", "cognodb")
        self.password = config.get("COGNODB_PASSWORD", "")
        self.driver: Driver = None

    def connect(self) -> bool:
        if GraphDatabase is None or not self.uri or not self.password:
            return False
        try:
            self.driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password), connection_timeout=3.0)
            self.driver.verify_connectivity()
            return True
        except Exception as e:
            print(f"[!] CognoDB connection failed: {e}")
            return False

    def close(self):
        if self.driver:
            self.driver.close()

    def clear_database(self):
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")

    def setup_indexes(self):
        queries = [
            "CREATE INDEX user_id_idx IF NOT EXISTS FOR (u:User) ON (u.id)",
            "CREATE INDEX user_city_idx IF NOT EXISTS FOR (u:User) ON (u.city)",
            "CREATE INDEX user_age_idx IF NOT EXISTS FOR (u:User) ON (u.age)"
        ]
        with self.driver.session() as session:
            for q in queries:
                try:
                    session.run(q)
                except Exception:
                    pass

    def load_nodes(self, nodes: List[Dict[str, Any]], batch_size: int = 1000) -> float:
        query = """
        UNWIND $batch AS row
        CREATE (u:User {
            id: row.id,
            name: row.name,
            age: row.age,
            city: row.city,
            score: row.score
        })
        """
        t0 = time.perf_counter()
        with self.driver.session() as session:
            for i in range(0, len(nodes), batch_size):
                batch = nodes[i:i + batch_size]
                session.run(query, batch=batch)
        t1 = time.perf_counter()
        return t1 - t0

    def load_edges(self, edges: List[Dict[str, Any]], batch_size: int = 2000) -> float:
        query = """
        UNWIND $batch AS row
        MATCH (a:User {id: row.source_id})
        MATCH (b:User {id: row.target_id})
        CREATE (a)-[:FOLLOWS {weight: row.weight, since_year: row.since_year}]->(b)
        """
        t0 = time.perf_counter()
        with self.driver.session() as session:
            for i in range(0, len(edges), batch_size):
                batch = edges[i:i + batch_size]
                session.run(query, batch=batch)
        t1 = time.perf_counter()
        return t1 - t0

    def query_1hop(self, node_id: str) -> List[Any]:
        query = "MATCH (u:User {id: $id})-[:FOLLOWS]->(m:User) RETURN m.id AS id"
        with self.driver.session() as session:
            res = session.run(query, id=node_id)
            return [r["id"] for r in res]

    def query_2hop(self, node_id: str) -> List[Any]:
        query = "MATCH (u:User {id: $id})-[:FOLLOWS*2]->(m:User) RETURN DISTINCT m.id AS id"
        with self.driver.session() as session:
            res = session.run(query, id=node_id)
            return [r["id"] for r in res]

    def query_3hop(self, node_id: str) -> List[Any]:
        query = "MATCH (u:User {id: $id})-[:FOLLOWS*3]->(m:User) RETURN DISTINCT m.id AS id"
        with self.driver.session() as session:
            res = session.run(query, id=node_id)
            return [r["id"] for r in res]

    def query_point_lookup(self, node_id: str) -> Dict[str, Any]:
        query = "MATCH (u:User {id: $id}) RETURN u.id AS id, u.name AS name, u.city AS city, u.age AS age"
        with self.driver.session() as session:
            res = session.run(query, id=node_id).single()
            return res.data() if res else {}

    def query_indexed_lookup(self, city: str, min_age: int) -> List[Dict[str, Any]]:
        query = "MATCH (u:User) WHERE u.city = $city AND u.age >= $min_age RETURN u.id AS id, u.name AS name"
        with self.driver.session() as session:
            res = session.run(query, city=city, min_age=min_age)
            return [r.data() for r in res]

    def query_aggregation(self) -> List[Dict[str, Any]]:
        query = "MATCH (u:User) RETURN u.city AS city, count(u) as count ORDER BY count DESC"
        with self.driver.session() as session:
            res = session.run(query)
            return [r.data() for r in res]

    def write_single_edge(self, src_id: str, tgt_id: str):
        query = """
        MATCH (a:User {id: $src})
        MATCH (b:User {id: $tgt})
        CREATE (a)-[:FOLLOWS {weight: 1.0, since_year: 2026}]->(b)
        """
        with self.driver.session() as session:
            session.run(query, src=src_id, tgt=tgt_id)

    def get_footprint(self) -> Dict[str, Any]:
        return {
            "tier": "Cloud Free Instance (c0)",
            "vcpu": "0.5 vCPU (Burstable)",
            "memory": "256 MB",
            "storage": "1 GB SSD",
            "observable_metrics": "Cloud Console Managed (Restricted API)"
        }
