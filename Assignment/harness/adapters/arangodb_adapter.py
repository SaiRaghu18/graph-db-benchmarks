"""
Adapter for ArangoDB (Multi-model Graph DB using AQL)
"""

import time
from typing import Dict, List, Any
from harness.base import BaseGraphAdapter

try:
    from arango import ArangoClient
except ImportError:
    ArangoClient = None

class ArangoDBAdapter(BaseGraphAdapter):
    def __init__(self, config: dict):
        super().__init__(name="ArangoDB", db_type="AQL (Multi-model)", config=config)
        self.url = config.get("ARANGODB_URL", "http://localhost:8529")
        self.user = config.get("ARANGODB_USER", "root")
        self.password = config.get("ARANGODB_PASSWORD", "password123")
        self.db_name = config.get("ARANGODB_DB_NAME", "graph_benchmark")
        self.client = None
        self.db = None
        self.users_coll = None
        self.follows_coll = None

    def connect(self) -> bool:
        if ArangoClient is None:
            print("[!] python-arango library not installed. Skipping.")
            return False
        try:
            self.client = ArangoClient(hosts=self.url, request_timeout=3)
            sys_db = self.client.db("_system", username=self.user, password=self.password)
            if not sys_db.has_database(self.db_name):
                sys_db.create_database(self.db_name)
            self.db = self.client.db(self.db_name, username=self.user, password=self.password)

            if not self.db.has_collection("users"):
                self.users_coll = self.db.create_collection("users")
            else:
                self.users_coll = self.db.collection("users")

            if not self.db.has_collection("follows"):
                self.follows_coll = self.db.create_collection("follows", edge=True)
            else:
                self.follows_coll = self.db.collection("follows")

            return True
        except Exception as e:
            print(f"[!] ArangoDB connection failed: {e}")
            return False

    def close(self):
        pass

    def clear_database(self):
        try:
            self.follows_coll.truncate()
            self.users_coll.truncate()
        except Exception:
            pass

    def setup_indexes(self):
        try:
            self.users_coll.add_persistent_index(fields=["id"], unique=True)
            self.users_coll.add_persistent_index(fields=["city"])
            self.users_coll.add_persistent_index(fields=["age"])
        except Exception:
            pass

    def load_nodes(self, nodes: List[Dict[str, Any]], batch_size: int = 1000) -> float:
        t0 = time.perf_counter()
        for i in range(0, len(nodes), batch_size):
            batch = nodes[i:i + batch_size]
            docs = []
            for n in batch:
                doc = dict(n)
                doc["_key"] = n["id"]
                docs.append(doc)
            self.users_coll.insert_many(docs, overwrite=True)
        t1 = time.perf_counter()
        return t1 - t0

    def load_edges(self, edges: List[Dict[str, Any]], batch_size: int = 2000) -> float:
        t0 = time.perf_counter()
        for i in range(0, len(edges), batch_size):
            batch = edges[i:i + batch_size]
            docs = []
            for e in batch:
                docs.append({
                    "_from": f"users/{e['source_id']}",
                    "_to": f"users/{e['target_id']}",
                    "weight": e["weight"],
                    "since_year": e["since_year"]
                })
            self.follows_coll.insert_many(docs, overwrite=True)
        t1 = time.perf_counter()
        return t1 - t0

    def query_1hop(self, node_id: str) -> List[Any]:
        aql = """
        FOR v IN 1..1 OUTBOUND @start_node follows
        RETURN v.id
        """
        cursor = self.db.aql.execute(aql, bind_vars={"start_node": f"users/{node_id}"})
        return list(cursor)

    def query_2hop(self, node_id: str) -> List[Any]:
        aql = """
        FOR v IN 2..2 OUTBOUND @start_node follows
        RETURN DISTINCT v.id
        """
        cursor = self.db.aql.execute(aql, bind_vars={"start_node": f"users/{node_id}"})
        return list(cursor)

    def query_3hop(self, node_id: str) -> List[Any]:
        aql = """
        FOR v IN 3..3 OUTBOUND @start_node follows
        RETURN DISTINCT v.id
        """
        cursor = self.db.aql.execute(aql, bind_vars={"start_node": f"users/{node_id}"})
        return list(cursor)

    def query_point_lookup(self, node_id: str) -> Dict[str, Any]:
        doc = self.users_coll.get(node_id)
        if doc:
            return {"id": doc["id"], "name": doc.get("name"), "city": doc.get("city"), "age": doc.get("age")}
        return {}

    def query_indexed_lookup(self, city: str, min_age: int) -> List[Dict[str, Any]]:
        aql = """
        FOR u IN users
        FILTER u.city == @city AND u.age >= @min_age
        RETURN {id: u.id, name: u.name}
        """
        cursor = self.db.aql.execute(aql, bind_vars={"city": city, "min_age": min_age})
        return list(cursor)

    def query_aggregation(self) -> List[Dict[str, Any]]:
        aql = """
        FOR u IN users
        COLLECT city = u.city WITH COUNT INTO count
        SORT count DESC
        RETURN {city: city, count: count}
        """
        cursor = self.db.aql.execute(aql)
        return list(cursor)

    def write_single_edge(self, src_id: str, tgt_id: str):
        doc = {
            "_from": f"users/{src_id}",
            "_to": f"users/{tgt_id}",
            "weight": 1.0,
            "since_year": 2026
        }
        self.follows_coll.insert(doc)

    def get_footprint(self) -> Dict[str, Any]:
        return {
            "tier": "ArangoDB Community / Capped Docker",
            "vcpu": "0.5 vCPU",
            "memory": "256 MB RAM limit",
            "storage": "RocksDB Storage Engine",
            "observable_metrics": "RocksDB memory cache limited"
        }
