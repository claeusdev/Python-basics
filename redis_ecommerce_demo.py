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
from typing import Optional, Dict, List
from datetime import timedelta
from functools import wraps


class RedisECommerceApp:
    """E-commerce application using Redis for various features"""
    
    def __init__(self, host='localhost', port=6379, db=0):
        """Initialize Redis connection"""
        self.redis_client = redis.Redis(
            host=host,
            port=port,
            db=db,
            decode_responses=True  # Automatically decode responses to strings
        )
        self.redis_client.ping()  # Test connection
        print("✓ Connected to Redis successfully")
    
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
        Decrement inventory atomically
        Returns True if successful, False if insufficient stock
        """
        inventory_key = f"inventory:{product_id}"
        
        # Use Redis DECRBY for atomic operation
        current_stock = self.redis_client.get(inventory_key)
        
        if current_stock is None:
            # Initialize from product data
            product = self.get_product_from_db(product_id)
            initial_stock = product.get("stock", 0)
            self.redis_client.set(inventory_key, initial_stock)
            current_stock = initial_stock
        
        current_stock = int(current_stock)
        
        if current_stock >= quantity:
            self.redis_client.decrby(inventory_key, quantity)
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
    
    # ==================== UTILITY METHODS ====================
    
    def clear_all_data(self):
        """Clear all application data (for testing)"""
        # Get all keys with our prefixes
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
        
        for pattern in patterns:
            keys = self.redis_client.keys(pattern)
            if keys:
                self.redis_client.delete(*keys)
        
        print("✓ Cleared all application data")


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
    
    # Decrement inventory
    app.decrement_inventory("prod_001", 5)
    print(f"Inventory after decrement: {app.get_inventory('prod_001')}")
    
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
    print("  ✓ Inventory management (Atomic operations)")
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
