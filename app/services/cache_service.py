import json
from typing import Optional
import redis
from app.core.config import settings
from app.utils.logger import logger

class CacheService:
    """
    Redis-based caching service for score records and other frequently accessed data.
    """

    def __init__(self):
        self.enabled = False
        self.client = None
        try:
            self.client = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                decode_responses=True,
                socket_connect_timeout=2
            )
            # Test connection
            self.client.ping()
            self.enabled = True
            logger.info(f"Redis cache connected: {settings.REDIS_HOST}:{settings.REDIS_PORT}")
        except Exception as e:
            logger.warning(f"Redis unavailable, caching disabled: {str(e)}")
            self.client = None

    def get_score(self, entity_id: int) -> Optional[dict]:
        """
        Retrieve cached score record for an entity.
        """
        if not self.enabled:
            return None
        
        try:
            key = f"score:entity:{entity_id}"
            cached = self.client.get(key)
            if cached:
                logger.debug(f"Cache HIT for entity {entity_id}")
                return json.loads(cached)
            logger.debug(f"Cache MISS for entity {entity_id}")
            return None
        except Exception as e:
            logger.error(f"Cache retrieval error: {str(e)}")
            return None

    def set_score(self, entity_id: int, score_data: dict, ttl: Optional[int] = None) -> bool:
        """
        Cache a score record with optional TTL override.
        """
        if not self.enabled:
            return False
        
        try:
            key = f"score:entity:{entity_id}"
            ttl = ttl or settings.CACHE_TTL_SECONDS
            self.client.setex(key, ttl, json.dumps(score_data))
            logger.debug(f"Cached score for entity {entity_id} (TTL: {ttl}s)")
            return True
        except Exception as e:
            logger.error(f"Cache write error: {str(e)}")
            return False

    def invalidate_score(self, entity_id: int) -> bool:
        """
        Remove cached score for a specific entity.
        """
        if not self.enabled:
            return False
        
        try:
            key = f"score:entity:{entity_id}"
            deleted = self.client.delete(key)
            if deleted:
                logger.debug(f"Invalidated cache for entity {entity_id}")
            return bool(deleted)
        except Exception as e:
            logger.error(f"Cache invalidation error: {str(e)}")
            return False

    def invalidate_all_scores(self) -> bool:
        """
        Clear all cached scores (useful after rule updates).
        """
        if not self.enabled:
            return False
        
        try:
            pattern = "score:entity:*"
            keys = self.client.keys(pattern)
            if keys:
                deleted = self.client.delete(*keys)
                logger.info(f"Invalidated {deleted} cached scores")
                return True
            return False
        except Exception as e:
            logger.error(f"Bulk cache invalidation error: {str(e)}")
            return False

cache_service = CacheService()
