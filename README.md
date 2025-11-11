# Redis E-Commerce Demo Project

A comprehensive Python demonstration of Redis in a real-world e-commerce application.

## Features Demonstrated

This project showcases various Redis use cases:

1. **Product Caching** - Cache-aside pattern for product data
2. **Session Management** - User session storage with expiration
3. **Shopping Cart** - Persistent cart using Redis Hashes
4. **Rate Limiting** - API rate limiting using Sorted Sets
5. **Real-time Analytics** - Product view tracking and leaderboards
6. **Inventory Management** - Atomic inventory operations

## Prerequisites

- Python 3.7+
- Redis server running (local or remote)

## Installation

1. Install Redis (if not already installed):

   **Using Docker:**
   ```bash
   docker run -d -p 6379:6379 --name redis redis
   ```

   **Using Homebrew (macOS):**
   ```bash
   brew install redis
   brew services start redis
   ```

   **Using apt (Ubuntu/Debian):**
   ```bash
   sudo apt-get install redis-server
   sudo systemctl start redis-server
   ```

2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

Run the demonstration:
```bash
python redis_ecommerce_demo.py
```

## Redis Data Structures Used

- **Strings**: Product cache, session data
- **Hashes**: Shopping cart items
- **Sorted Sets**: Rate limiting logs, popular products leaderboard
- **Counters**: Product view counts, inventory levels

## Architecture Highlights

### Cache-Aside Pattern
```
Request → Check Redis Cache
    ↓ (miss)
Fetch from Database → Store in Cache → Return
    ↓ (hit)
Return from Cache
```

### Rate Limiting (Sliding Window)
- Uses Sorted Set with timestamps as scores
- Removes entries outside time window
- Counts entries to check against limit

### Session Management
- Sessions stored with TTL (30 minutes)
- Automatic expiration
- User-to-session mapping for quick lookup

## Code Structure

- `RedisECommerceApp`: Main application class
- Methods organized by feature:
  - Product caching
  - Session management
  - Shopping cart
  - Rate limiting
  - Analytics
  - Inventory management

## Extending the Demo

You can extend this demo by adding:

- **Pub/Sub**: Real-time notifications
- **Streams**: Event logging
- **Geospatial**: Location-based product search
- **Lua Scripts**: Complex atomic operations
- **Transactions**: Multi-key operations

## Performance Notes

- All operations are atomic
- Cache reduces database load
- Sub-millisecond response times
- Horizontal scaling with Redis Cluster

## Production Considerations

For production use, consider:

- Connection pooling
- Error handling and retries
- Monitoring and alerting
- Backup strategies
- Security (authentication, SSL)
- High availability (Sentinel/Cluster)

## Learn More

See `redis_notes.md` for comprehensive Redis documentation including:
- Architecture details
- Data structures
- Persistence options
- Replication and clustering
- Best practices
