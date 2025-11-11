"""
Redis E-Commerce Application Demo

This project demonstrates Redis usage in a real-world e-commerce application:
- Product caching
- Session management
- Shopping cart
- Rate limiting
- Real-time analytics
- Popular products leaderboard
"""

import redis
import json
import time
import uuid
import threading
from typing import Optional, Dict, List, Callable
from datetime import timedelta
from functools import wraps
from contextlib import contextmanager


class RedisECommerceApp:
    """E-commerce application using Redis for various features"""
    
    def __init__(self, host='localhost', port=6379, db=0, use_pool=True):
        """
        Initialize Redis connection
        
        Args:
            host: Redis host
            port: Redis port
            db: Redis database number
            use_pool: Whether to use connection pooling (recommended)
        """
        if use_pool:
            # Use connection pooling for better performance
            self.pool = redis.ConnectionPool(
                host=host,
                port=port,
                db=db,
                decode_responses=True,
                max_connections=50,
                retry_on_timeout=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
            self.redis_client = redis.Redis(connection_pool=self.pool)
        else:
            self.redis_client = redis.Redis(
                host=host,
                port=port,
                db=db,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
        
        # Test connection with retry
        try:
            self.redis_client.ping()
            print("✓ Connected to Redis successfully")
        except redis.ConnectionError as e:
            print(f"✗ Failed to connect to Redis: {e}")
            raise
    
    # ==================== PRODUCT CACHING ====================
    
    def cache_product(self, product_id: str, product_data: Dict, ttl: int = 3600):
        """
        Cache product information
        TTL: Time to live in seconds (default 1 hour)
        """
        key = f"product:{product_id}"
        self.redis_client.setex(
            key,
            ttl,
            json.dumps(product_data)
        )
        print(f"✓ Cached product {product_id}")
    
    def get_product(self, product_id: str) -> Optional[Dict]:
        """Retrieve product from cache or return None if not found"""
        key = f"product:{product_id}"
        cached = self.redis_client.get(key)
        
        if cached:
            print(f"✓ Cache HIT for product {product_id}")
            return json.loads(cached)
        else:
            print(f"✗ Cache MISS for product {product_id}")
            return None
    
    def get_product_from_db(self, product_id: str) -> Dict:
        """
        Simulate database fetch
        In real application, this would query your database
        """
        # Simulate database delay
        time.sleep(0.1)
        
        # Mock product data
        products_db = {
            "prod_001": {
                "id": "prod_001",
                "name": "Laptop Pro 15",
                "price": 1299.99,
                "category": "Electronics",
                "stock": 50,
                "description": "High-performance laptop"
            },
            "prod_002": {
                "id": "prod_002",
                "name": "Wireless Mouse",
                "price": 29.99,
                "category": "Accessories",
                "stock": 200,
                "description": "Ergonomic wireless mouse"
            },
            "prod_003": {
                "id": "prod_003",
                "name": "Mechanical Keyboard",
                "price": 149.99,
                "category": "Accessories",
                "stock": 75,
                "description": "RGB mechanical keyboard"
            }
        }
        
        return products_db.get(product_id, {
            "id": product_id,
            "name": "Unknown Product",
            "price": 0.0,
            "category": "Unknown",
            "stock": 0,
            "description": "Product not found"
        })
    
    def get_product_with_cache(self, product_id: str) -> Dict:
        """
        Get product with cache-aside pattern
        Check cache first, if miss, fetch from DB and cache
        """
        # Try cache first
        product = self.get_product(product_id)
        
        if product is None:
            # Cache miss - fetch from database
            product = self.get_product_from_db(product_id)
            # Cache for future requests
            self.cache_product(product_id, product)
        
        return product
    
    # ==================== SESSION MANAGEMENT ====================
    
    def create_session(self, user_id: str) -> str:
        """Create a new session for a user"""
        session_id = str(uuid.uuid4())
        session_key = f"session:{session_id}"
        
        session_data = {
            "user_id": user_id,
            "created_at": time.time(),
            "last_activity": time.time()
        }
        
        # Store session with 30 minute expiration
        self.redis_client.setex(
            session_key,
            1800,  # 30 minutes
            json.dumps(session_data)
        )
        
        # Also store user_id -> session_id mapping
        self.redis_client.setex(
            f"user_session:{user_id}",
            1800,
            session_id
        )
        
        print(f"✓ Created session {session_id} for user {user_id}")
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """Retrieve session data"""
        session_key = f"session:{session_id}"
        session_data = self.redis_client.get(session_key)
        
        if session_data:
            session = json.loads(session_data)
            # Update last activity
            session["last_activity"] = time.time()
            self.redis_client.setex(
                session_key,
                1800,
                json.dumps(session)
            )
            return session
        return None
    
    def invalidate_session(self, session_id: str):
        """Delete a session"""
        session_key = f"session:{session_id}"
        session_data = self.redis_client.get(session_key)
        
        if session_data:
            session = json.loads(session_data)
            user_id = session.get("user_id")
            
            # Delete session
            self.redis_client.delete(session_key)
            
            # Delete user mapping
            if user_id:
                self.redis_client.delete(f"user_session:{user_id}")
            
            print(f"✓ Invalidated session {session_id}")
    
    # ==================== SHOPPING CART ====================
    
    def add_to_cart(self, session_id: str, product_id: str, quantity: int = 1):
        """Add item to shopping cart (using Redis Hash)"""
        cart_key = f"cart:{session_id}"
        
        # Get current quantity
        current_qty = self.redis_client.hget(cart_key, product_id)
        new_qty = int(current_qty or 0) + quantity
        
        # Update cart
        self.redis_client.hset(cart_key, product_id, new_qty)
        
        # Set expiration on cart (7 days)
        self.redis_client.expire(cart_key, 604800)
        
        print(f"✓ Added {quantity}x {product_id} to cart (total: {new_qty})")
    
    def get_cart(self, session_id: str) -> Dict[str, int]:
        """Get all items in cart"""
        cart_key = f"cart:{session_id}"
        cart_items = self.redis_client.hgetall(cart_key)
        
        # Convert string values to integers
        return {product_id: int(qty) for product_id, qty in cart_items.items()}
    
    def remove_from_cart(self, session_id: str, product_id: str):
        """Remove item from cart"""
        cart_key = f"cart:{session_id}"
        self.redis_client.hdel(cart_key, product_id)
        print(f"✓ Removed {product_id} from cart")
    
    def clear_cart(self, session_id: str):
        """Clear entire cart"""
        cart_key = f"cart:{session_id}"
        self.redis_client.delete(cart_key)
        print(f"✓ Cleared cart for session {session_id}")
    
    # ==================== RATE LIMITING ====================
    
    def check_rate_limit(self, identifier: str, max_requests: int = 10, window: int = 60) -> bool:
        """
        Rate limiting using sliding window log
        Returns True if request is allowed, False if rate limited
        """
        key = f"ratelimit:{identifier}"
        now = time.time()
        
        # Remove old entries outside the window
        self.redis_client.zremrangebyscore(key, 0, now - window)
        
        # Count current requests in window
        current_count = self.redis_client.zcard(key)
        
        if current_count < max_requests:
            # Add current request
            self.redis_client.zadd(key, {str(now): now})
            self.redis_client.expire(key, window)
            return True
        else:
            return False
    
    def rate_limit_decorator(self, max_requests: int = 10, window: int = 60):
        """Decorator for rate limiting functions"""
        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                # Use first argument or function name as identifier
                identifier = str(args[0]) if args else func.__name__
                
                if self.check_rate_limit(identifier, max_requests, window):
                    return func(*args, **kwargs)
                else:
                    raise Exception(f"Rate limit exceeded for {identifier}")
            return wrapper
        return decorator
    
    # ==================== REAL-TIME ANALYTICS ====================
    
    def track_product_view(self, product_id: str):
        """Track product view count"""
        view_key = f"views:{product_id}"
        self.redis_client.incr(view_key)
        
        # Add to daily views sorted set (for leaderboard)
        today = time.strftime("%Y-%m-%d")
        daily_key = f"daily_views:{today}"
        self.redis_client.zincrby(daily_key, 1, product_id)
        
        # Expire daily key after 7 days
        self.redis_client.expire(daily_key, 604800)
    
    def get_product_views(self, product_id: str) -> int:
        """Get total view count for a product"""
        view_key = f"views:{product_id}"
        return int(self.redis_client.get(view_key) or 0)
    
    def get_popular_products(self, limit: int = 10) -> List[tuple]:
        """Get most popular products today (using Sorted Set)"""
        today = time.strftime("%Y-%m-%d")
        daily_key = f"daily_views:{today}"
        
        # Get top products by score (view count)
        popular = self.redis_client.zrevrange(
            daily_key,
            0,
            limit - 1,
            withscores=True
        )
        
        return [(product_id, int(score)) for product_id, score in popular]
    
    # ==================== INVENTORY MANAGEMENT ====================
    
    def decrement_inventory(self, product_id: str, quantity: int = 1) -> bool:
        """
        Decrement inventory atomically using Lua script
        This ensures atomicity even with concurrent requests
        
        Returns True if successful, False if insufficient stock
        """
        inventory_key = f"inventory:{product_id}"
        
        # Lua script for atomic check-and-decrement
        lua_script = """
        local current = redis.call('GET', KEYS[1])
        if current == false then
            -- Initialize from ARGV if not exists
            current = tonumber(ARGV[2])
            redis.call('SET', KEYS[1], current)
        end
        current = tonumber(current)
        local qty = tonumber(ARGV[1])
        if current >= qty then
            redis.call('DECRBY', KEYS[1], qty)
            return 1
        else
            return 0
        end
        """
        
        # Get initial stock if needed
        current_stock = self.redis_client.get(inventory_key)
        if current_stock is None:
            product = self.get_product_from_db(product_id)
            initial_stock = product.get("stock", 0)
        else:
            initial_stock = int(current_stock)
        
        # Execute Lua script atomically
        script = self.redis_client.register_script(lua_script)
        result = script(keys=[inventory_key], args=[quantity, initial_stock])
        
        if result == 1:
            print(f"✓ Decremented inventory for {product_id} by {quantity}")
            return True
        else:
            print(f"✗ Insufficient stock for {product_id}")
            return False
    
    def get_inventory(self, product_id: str) -> int:
        """Get current inventory level"""
        inventory_key = f"inventory:{product_id}"
        stock = self.redis_client.get(inventory_key)
        
        if stock is None:
            # Initialize from product data
            product = self.get_product_from_db(product_id)
            initial_stock = product.get("stock", 0)
            self.redis_client.set(inventory_key, initial_stock)
            return initial_stock
        
        return int(stock)
    
    # ==================== PIPELINING ====================
    
    @contextmanager
    def pipeline(self):
        """Context manager for Redis pipelining"""
        pipe = self.redis_client.pipeline()
        try:
            yield pipe
            pipe.execute()
        except Exception as e:
            pipe.reset()
            raise e
    
    def batch_update_products(self, products: Dict[str, Dict]):
        """
        Batch update multiple products using pipelining
        More efficient than individual SET operations
        """
        with self.pipeline() as pipe:
            for product_id, product_data in products.items():
                key = f"product:{product_id}"
                pipe.setex(key, 3600, json.dumps(product_data))
        print(f"✓ Batch updated {len(products)} products")
    
    # ==================== TRANSACTIONS ====================
    
    def update_cart_with_transaction(self, session_id: str, updates: Dict[str, int]):
        """
        Update cart using Redis transaction (MULTI/EXEC)
        Ensures all updates happen atomically or not at all
        """
        cart_key = f"cart:{session_id}"
        
        pipe = self.redis_client.pipeline()
        try:
            pipe.multi()
            for product_id, quantity in updates.items():
                if quantity > 0:
                    pipe.hset(cart_key, product_id, quantity)
                else:
                    pipe.hdel(cart_key, product_id)
            pipe.expire(cart_key, 604800)
            pipe.execute()
            print(f"✓ Updated cart transactionally")
        except Exception as e:
            pipe.reset()
            print(f"✗ Transaction failed: {e}")
            raise
    
    # ==================== PUB/SUB ====================
    
    def publish_event(self, channel: str, event_data: Dict):
        """Publish an event to a channel"""
        message = json.dumps(event_data)
        subscribers = self.redis_client.publish(channel, message)
        print(f"✓ Published event to {channel} ({subscribers} subscribers)")
        return subscribers
    
    def subscribe_to_events(self, channels: List[str], callback: Callable):
        """
        Subscribe to channels and process messages with callback
        
        Args:
            channels: List of channel names to subscribe to
            callback: Function to call with (channel, message) for each message
        """
        pubsub = self.redis_client.pubsub()
        pubsub.subscribe(*channels)
        
        def listener():
            try:
                for message in pubsub.listen():
                    if message['type'] == 'message':
                        try:
                            data = json.loads(message['data'])
                            callback(message['channel'], data)
                        except json.JSONDecodeError:
                            callback(message['channel'], message['data'])
            except Exception as e:
                print(f"✗ Subscription error: {e}")
            finally:
                pubsub.close()
        
        thread = threading.Thread(target=listener, daemon=True)
        thread.start()
        print(f"✓ Subscribed to channels: {', '.join(channels)}")
        return pubsub
    
    # ==================== CACHE WARMING ====================
    
    def warm_cache(self, product_ids: List[str]):
        """
        Pre-load products into cache (cache warming)
        Useful after server restart or cache flush
        """
        print(f"\nWarming cache for {len(product_ids)} products...")
        
        with self.pipeline() as pipe:
            for product_id in product_ids:
                product = self.get_product_from_db(product_id)
                key = f"product:{product_id}"
                pipe.setex(key, 3600, json.dumps(product))
        
        print("✓ Cache warming complete")
    
    # ==================== CACHE INVALIDATION ====================
    
    def invalidate_product_cache(self, product_id: str):
        """Invalidate cached product"""
        key = f"product:{product_id}"
        self.redis_client.delete(key)
        print(f"✓ Invalidated cache for {product_id}")
    
    def invalidate_category_cache(self, category: str):
        """Invalidate all products in a category"""
        # Note: In production, maintain a category index
        # For demo, we'll use a pattern match (not recommended for large datasets)
        pattern = f"product:*"
        keys = []
        for key in self.redis_client.scan_iter(match=pattern):
            product_data = self.redis_client.get(key)
            if product_data:
                product = json.loads(product_data)
                if product.get('category') == category:
                    keys.append(key)
        
        if keys:
            self.redis_client.delete(*keys)
            print(f"✓ Invalidated {len(keys)} products in category {category}")
    
    # ==================== ANALYTICS ENHANCEMENTS ====================
    
    def get_cart_value(self, session_id: str) -> float:
        """Calculate total cart value"""
        cart = self.get_cart(session_id)
        total = 0.0
        
        # Use pipelining for batch product lookups
        with self.pipeline() as pipe:
            for product_id in cart.keys():
                pipe.get(f"product:{product_id}")
            products = pipe.execute()
        
        for product_json, quantity in zip(products, cart.values()):
            if product_json:
                product = json.loads(product_json)
                total += product.get('price', 0) * quantity
        
        return total
    
    def get_user_activity_summary(self, user_id: str) -> Dict:
        """Get summary of user activity"""
        session_key = f"user_session:{user_id}"
        session_id = self.redis_client.get(session_key)
        
        if not session_id:
            return {"error": "No active session"}
        
        session = self.get_session(session_id)
        cart = self.get_cart(session_id)
        cart_value = self.get_cart_value(session_id)
        
        return {
            "user_id": user_id,
            "session_id": session_id,
            "session_created": session.get("created_at") if session else None,
            "cart_items": len(cart),
            "cart_value": cart_value,
            "cart_contents": cart
        }
    
    # ==================== UTILITY METHODS ====================
    
    def clear_all_data(self):
        """Clear all application data (for testing)"""
        # Use SCAN instead of KEYS for better performance
        patterns = [
            "product:*",
            "session:*",
            "cart:*",
            "ratelimit:*",
            "views:*",
            "daily_views:*",
            "inventory:*",
            "user_session:*"
        ]
        
        total_deleted = 0
        for pattern in patterns:
            keys = list(self.redis_client.scan_iter(match=pattern))
            if keys:
                # Delete in batches to avoid blocking
                batch_size = 100
                for i in range(0, len(keys), batch_size):
                    batch = keys[i:i + batch_size]
                    self.redis_client.delete(*batch)
                    total_deleted += len(batch)
        
        print(f"✓ Cleared {total_deleted} keys")
    
    def get_stats(self) -> Dict:
        """Get Redis statistics"""
        info = self.redis_client.info()
        return {
            "connected_clients": info.get("connected_clients", 0),
            "used_memory_human": info.get("used_memory_human", "0B"),
            "used_memory_peak_human": info.get("used_memory_peak_human", "0B"),
            "total_commands_processed": info.get("total_commands_processed", 0),
            "keyspace_hits": info.get("keyspace_hits", 0),
            "keyspace_misses": info.get("keyspace_misses", 0),
            "hit_rate": (
                info.get("keyspace_hits", 0) / 
                (info.get("keyspace_hits", 0) + info.get("keyspace_misses", 1))
            ) * 100
        }


def demo_application():
    """Demonstrate Redis usage in e-commerce application"""
    
    print("\n" + "="*60)
    print("REDIS E-COMMERCE APPLICATION DEMO")
    print("="*60 + "\n")
    
    # Initialize application
    app = RedisECommerceApp()
    
    # ========== 1. PRODUCT CACHING DEMO ==========
    print("\n[1] PRODUCT CACHING DEMONSTRATION")
    print("-" * 60)
    
    product_id = "prod_001"
    
    # First request - cache miss, fetch from DB
    print("\nFirst request (cache miss):")
    product1 = app.get_product_with_cache(product_id)
    print(f"Product: {product1['name']} - ${product1['price']}")
    
    # Second request - cache hit
    print("\nSecond request (cache hit):")
    product2 = app.get_product_with_cache(product_id)
    print(f"Product: {product2['name']} - ${product2['price']}")
    
    # ========== 2. SESSION MANAGEMENT DEMO ==========
    print("\n\n[2] SESSION MANAGEMENT DEMONSTRATION")
    print("-" * 60)
    
    user_id = "user_123"
    session_id = app.create_session(user_id)
    
    # Retrieve session
    session = app.get_session(session_id)
    print(f"\nSession data: {session}")
    
    # ========== 3. SHOPPING CART DEMO ==========
    print("\n\n[3] SHOPPING CART DEMONSTRATION")
    print("-" * 60)
    
    app.add_to_cart(session_id, "prod_001", 2)
    app.add_to_cart(session_id, "prod_002", 1)
    app.add_to_cart(session_id, "prod_003", 3)
    
    cart = app.get_cart(session_id)
    print(f"\nCart contents: {cart}")
    
    # ========== 4. RATE LIMITING DEMO ==========
    print("\n\n[4] RATE LIMITING DEMONSTRATION")
    print("-" * 60)
    
    api_key = "api_user_123"
    
    print(f"\nTesting rate limit (max 5 requests per 60 seconds):")
    for i in range(7):
        allowed = app.check_rate_limit(api_key, max_requests=5, window=60)
        status = "✓ ALLOWED" if allowed else "✗ RATE LIMITED"
        print(f"Request {i+1}: {status}")
    
    # ========== 5. ANALYTICS DEMO ==========
    print("\n\n[5] REAL-TIME ANALYTICS DEMONSTRATION")
    print("-" * 60)
    
    # Simulate product views
    print("\nSimulating product views...")
    for _ in range(15):
        app.track_product_view("prod_001")
    for _ in range(8):
        app.track_product_view("prod_002")
    for _ in range(12):
        app.track_product_view("prod_003")
    
    print(f"\nTotal views:")
    print(f"  prod_001: {app.get_product_views('prod_001')}")
    print(f"  prod_002: {app.get_product_views('prod_002')}")
    print(f"  prod_003: {app.get_product_views('prod_003')}")
    
    # Get popular products
    popular = app.get_popular_products(limit=5)
    print(f"\nPopular products today:")
    for product_id, views in popular:
        print(f"  {product_id}: {views} views")
    
    # ========== 6. INVENTORY MANAGEMENT DEMO ==========
    print("\n\n[6] INVENTORY MANAGEMENT DEMONSTRATION")
    print("-" * 60)
    
    # Initialize inventory
    app.get_inventory("prod_001")
    
    print(f"\nInitial inventory for prod_001: {app.get_inventory('prod_001')}")
    
    # Decrement inventory (using Lua script for atomicity)
    app.decrement_inventory("prod_001", 5)
    print(f"Inventory after decrement: {app.get_inventory('prod_001')}")
    
    # ========== 7. PIPELINING DEMO ==========
    print("\n\n[7] PIPELINING DEMONSTRATION")
    print("-" * 60)
    
    # Batch update products using pipelining
    batch_products = {
        "prod_004": {"id": "prod_004", "name": "Monitor 27\"", "price": 299.99, "category": "Electronics", "stock": 30},
        "prod_005": {"id": "prod_005", "name": "Webcam HD", "price": 79.99, "category": "Accessories", "stock": 100}
    }
    app.batch_update_products(batch_products)
    
    # ========== 8. TRANSACTIONS DEMO ==========
    print("\n\n[8] TRANSACTIONS DEMONSTRATION")
    print("-" * 60)
    
    # Update cart using transaction
    cart_updates = {
        "prod_001": 1,  # Update quantity
        "prod_002": 0,  # Remove item
        "prod_004": 2   # Add new item
    }
    app.update_cart_with_transaction(session_id, cart_updates)
    print(f"Cart after transaction: {app.get_cart(session_id)}")
    
    # ========== 9. PUB/SUB DEMO ==========
    print("\n\n[9] PUB/SUB MESSAGING DEMONSTRATION")
    print("-" * 60)
    
    # Set up subscriber
    def event_handler(channel, data):
        print(f"  📢 Event received on {channel}: {data}")
    
    app.subscribe_to_events(["order:created", "product:updated"], event_handler)
    time.sleep(0.5)  # Give subscriber time to connect
    
    # Publish events
    app.publish_event("order:created", {
        "order_id": "order_123",
        "user_id": user_id,
        "total": 1299.99
    })
    
    app.publish_event("product:updated", {
        "product_id": "prod_001",
        "action": "price_change",
        "new_price": 1199.99
    })
    
    time.sleep(0.5)  # Allow messages to be received
    
    # ========== 10. CACHE WARMING DEMO ==========
    print("\n\n[10] CACHE WARMING DEMONSTRATION")
    print("-" * 60)
    
    # Warm cache with popular products
    popular_ids = ["prod_001", "prod_002", "prod_003"]
    app.warm_cache(popular_ids)
    
    # ========== 11. USER ACTIVITY SUMMARY ==========
    print("\n\n[11] USER ACTIVITY SUMMARY")
    print("-" * 60)
    
    summary = app.get_user_activity_summary(user_id)
    print(f"\nUser Activity:")
    print(f"  Session ID: {summary.get('session_id')}")
    print(f"  Cart Items: {summary.get('cart_items')}")
    print(f"  Cart Value: ${summary.get('cart_value', 0):.2f}")
    print(f"  Cart Contents: {summary.get('cart_contents')}")
    
    # ========== 12. STATISTICS ==========
    print("\n\n[12] REDIS STATISTICS")
    print("-" * 60)
    
    stats = app.get_stats()
    print(f"\nRedis Stats:")
    print(f"  Connected Clients: {stats['connected_clients']}")
    print(f"  Memory Used: {stats['used_memory_human']}")
    print(f"  Memory Peak: {stats['used_memory_peak_human']}")
    print(f"  Commands Processed: {stats['total_commands_processed']}")
    print(f"  Cache Hit Rate: {stats['hit_rate']:.2f}%")
    
    # ========== SUMMARY ==========
    print("\n\n" + "="*60)
    print("DEMONSTRATION COMPLETE")
    print("="*60)
    print("\nRedis features demonstrated:")
    print("  ✓ Product caching (Strings with TTL)")
    print("  ✓ Session management (Strings with expiration)")
    print("  ✓ Shopping cart (Hashes)")
    print("  ✓ Rate limiting (Sorted Sets)")
    print("  ✓ Real-time analytics (Counters & Sorted Sets)")
    print("  ✓ Inventory management (Lua scripts for atomicity)")
    print("  ✓ Pipelining (Batch operations)")
    print("  ✓ Transactions (MULTI/EXEC)")
    print("  ✓ Pub/Sub (Event messaging)")
    print("  ✓ Cache warming (Pre-loading)")
    print("  ✓ Connection pooling")
    print("\n")


if __name__ == "__main__":
    try:
        demo_application()
    except redis.ConnectionError:
        print("\n✗ Error: Could not connect to Redis!")
        print("  Please make sure Redis is running:")
        print("    docker run -d -p 6379:6379 redis")
        print("  or")
        print("    redis-server")
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
