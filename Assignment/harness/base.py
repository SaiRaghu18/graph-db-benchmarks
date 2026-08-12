"""
Abstract Base Class for Database Adapters in Graph Database Benchmark Suite.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Tuple

class BaseGraphAdapter(ABC):
    def __init__(self, name: str, db_type: str, config: dict):
        self.name = name
        self.db_type = db_type
        self.config = config

    @abstractmethod
    def connect(self) -> bool:
        """Establish connection to database."""
        pass

    @abstractmethod
    def close(self):
        """Close connection."""
        pass

    @abstractmethod
    def clear_database(self):
        """Wipe all nodes and edges to prepare for clean load."""
        pass

    @abstractmethod
    def setup_indexes(self):
        """Create indexes on User(id), User(city), User(age)."""
        pass

    @abstractmethod
    def load_nodes(self, nodes: List[Dict[str, Any]], batch_size: int = 1000) -> float:
        """Load nodes batch-wise. Returns total wall-clock time in seconds."""
        pass

    @abstractmethod
    def load_edges(self, edges: List[Dict[str, Any]], batch_size: int = 2000) -> float:
        """Load edges batch-wise. Returns total wall-clock time in seconds."""
        pass

    @abstractmethod
    def query_1hop(self, node_id: str) -> List[Any]:
        """Fetch 1-hop outgoing neighbours of node_id."""
        pass

    @abstractmethod
    def query_2hop(self, node_id: str) -> List[Any]:
        """Fetch 2-hop outgoing neighbours of node_id."""
        pass

    @abstractmethod
    def query_3hop(self, node_id: str) -> List[Any]:
        """Fetch 3-hop outgoing neighbours of node_id."""
        pass

    @abstractmethod
    def query_point_lookup(self, node_id: str) -> Dict[str, Any]:
        """Point lookup by primary key 'id'."""
        pass

    @abstractmethod
    def query_indexed_lookup(self, city: str, min_age: int) -> List[Dict[str, Any]]:
        """Filtered lookup by indexed property city and age."""
        pass

    @abstractmethod
    def query_aggregation(self) -> List[Dict[str, Any]]:
        """Group-by count of users per city."""
        pass

    @abstractmethod
    def write_single_edge(self, src_id: str, tgt_id: str):
        """Write single relationship (for mixed concurrency workload)."""
        pass

    @abstractmethod
    def get_footprint(self) -> Dict[str, Any]:
        """Return observable footprint, memory, disk usage, or specs."""
        pass
