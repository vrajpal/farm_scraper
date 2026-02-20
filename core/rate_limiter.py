"""
Rate limiter implementation using token bucket algorithm.
Ensures we don't overwhelm target sites and helps avoid bot detection.
"""
import time
import threading
from typing import Dict, Optional
from dataclasses import dataclass


@dataclass
class RateLimitConfig:
    """Configuration for rate limiting per domain."""
    requests_per_minute: int = 20  # Max requests per minute
    burst_size: int = 5            # Allow short bursts
    min_delay: float = 2.0         # Minimum delay between requests (seconds)
    max_delay: float = 5.0         # Maximum random delay (seconds)


class TokenBucket:
    """
    Token bucket rate limiter for a single domain.
    Thread-safe implementation.
    """
    
    def __init__(self, config: RateLimitConfig):
        self.config = config
        self.tokens = config.burst_size
        self.last_update = time.time()
        self.lock = threading.Lock()
        
    def _add_tokens(self):
        """Add tokens based on time elapsed."""
        now = time.time()
        elapsed = now - self.last_update
        # Add tokens: requests_per_minute / 60 * elapsed seconds
        tokens_to_add = (self.config.requests_per_minute / 60) * elapsed
        self.tokens = min(self.config.burst_size, self.tokens + tokens_to_add)
        self.last_update = now
    
    def acquire(self) -> float:
        """
        Attempt to acquire a token. Blocks until token is available.
        Returns the wait time.
        """
        with self.lock:
            self._add_tokens()
            
            if self.tokens >= 1:
                self.tokens -= 1
                return 0.0
            
            # Calculate wait time needed for 1 token
            tokens_needed = 1 - self.tokens
            wait_time = tokens_needed / (self.config.requests_per_minute / 60)
            
        # Wait outside the lock
        time.sleep(wait_time)
        
        with self.lock:
            self._add_tokens()
            self.tokens -= 1
            
        return wait_time


class RateLimiter:
    """
    Manages rate limits for multiple domains.
    Creates and caches token buckets per domain.
    """
    
    def __init__(self, default_config: Optional[RateLimitConfig] = None):
        self.default_config = default_config or RateLimitConfig()
        self.buckets: Dict[str, TokenBucket] = {}
        self.domain_configs: Dict[str, RateLimitConfig] = {}
        self.lock = threading.Lock()
    
    def set_domain_config(self, domain: str, config: RateLimitConfig):
        """Set custom rate limit configuration for a specific domain."""
        with self.lock:
            self.domain_configs[domain] = config
            # Reset bucket if it exists
            if domain in self.buckets:
                del self.buckets[domain]
    
    def _get_bucket(self, domain: str) -> TokenBucket:
        """Get or create token bucket for domain."""
        with self.lock:
            if domain not in self.buckets:
                config = self.domain_configs.get(domain, self.default_config)
                self.buckets[domain] = TokenBucket(config)
            return self.buckets[domain]
    
    def wait(self, domain: str) -> float:
        """
        Wait for rate limit on the given domain.
        Returns the wait time.
        """
        bucket = self._get_bucket(domain)
        return bucket.acquire()
    
    def get_delay(self, domain: str) -> float:
        """
        Get recommended delay for domain without consuming a token.
        Useful for adding human-like delays between actions.
        """
        config = self.domain_configs.get(domain, self.default_config)
        import random
        return random.uniform(config.min_delay, config.max_delay)
