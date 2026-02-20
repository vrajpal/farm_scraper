"""
Storage abstraction with JSON Lines implementation.
Easy to swap for PostgreSQL later.
"""
import json
import os
from abc import ABC, abstractmethod
from typing import List, Iterator
from pathlib import Path
from datetime import datetime
from models.product import Product


class StorageInterface(ABC):
    """
    Abstract interface for product storage.
    Implement this to add PostgreSQL, MongoDB, etc.
    """
    
    @abstractmethod
    def save(self, product: Product):
        """Save a single product."""
        pass
    
    @abstractmethod
    def save_many(self, products: List[Product]):
        """Save multiple products efficiently."""
        pass
    
    @abstractmethod
    def get_all(self) -> Iterator[Product]:
        """Retrieve all products as an iterator."""
        pass
    
    @abstractmethod
    def close(self):
        """Clean up resources."""
        pass


class JSONStorage(StorageInterface):
    """
    JSON Lines storage implementation.
    Each product is stored as a single JSON line for easy appending.
    
    Benefits:
    - Append-only: fast writes, no need to read entire file
    - Line-oriented: easy to process with Unix tools
    - Easy migration: can stream to database later
    """
    
    def __init__(self, filepath: str):
        self.filepath = Path(filepath)
        self._ensure_directory()
    
    def _ensure_directory(self):
        """Create directory if it doesn't exist."""
        self.filepath.parent.mkdir(parents=True, exist_ok=True)
    
    def save(self, product: Product):
        """Append a single product to the JSONL file."""
        with open(self.filepath, 'a', encoding='utf-8') as f:
            json_line = json.dumps(product.to_dict(), ensure_ascii=False)
            f.write(json_line + '\n')
    
    def save_many(self, products: List[Product]):
        """Append multiple products efficiently."""
        if not products:
            return
        
        lines = []
        for product in products:
            lines.append(json.dumps(product.to_dict(), ensure_ascii=False))
        
        with open(self.filepath, 'a', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
    
    def get_all(self) -> Iterator[Product]:
        """Read all products from the file."""
        if not self.filepath.exists():
            return
        
        with open(self.filepath, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        data = json.loads(line)
                        yield Product(**data)
                    except (json.JSONDecodeError, Exception) as e:
                        print(f"Warning: Skipping malformed line: {e}")
    
    def get_count(self) -> int:
        """Count total products in file."""
        if not self.filepath.exists():
            return 0
        
        count = 0
        with open(self.filepath, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    count += 1
        return count
    
    def close(self):
        """No resources to clean up for file storage."""
        pass


class PostgresStorage(StorageInterface):
    """
    PostgreSQL storage implementation (placeholder for future).
    
    Table schema would include:
    - id (SERIAL PRIMARY KEY)
    - name (VARCHAR)
    - sku (VARCHAR, UNIQUE)
    - url (TEXT)
    - original_price (DECIMAL)
    - current_price (DECIMAL)
    - available_sizes (JSONB)
    - fabric_composition (TEXT)
    - care_instructions (JSONB)
    - scraped_at (TIMESTAMP)
    - source_site (VARCHAR)
    """
    
    def __init__(self, connection_string: str):
        # Placeholder - would use psycopg2 or asyncpg
        self.connection_string = connection_string
        raise NotImplementedError("PostgreSQL storage not yet implemented")
    
    def save(self, product: Product):
        pass
    
    def save_many(self, products: List[Product]):
        pass
    
    def get_all(self) -> Iterator[Product]:
        pass
    
    def close(self):
        pass
