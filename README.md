# Redis E-Commerce Demo Project

A comprehensive Python demonstration of Redis in a real-world e-commerce application.

## Features Demonstrated

This project showcases various Redis use cases and advanced patterns:

### Core Features
1. **Product Caching** - Cache-aside pattern with TTL
2. **Session Management** - User session storage with automatic expiration
3. **Shopping Cart** - Persistent cart using Redis Hashes
4. **Rate Limiting** - Sliding window rate limiting using Sorted Sets
5. **Real-time Analytics** - Product view tracking and leaderboards
6. **Inventory Management** - Atomic inventory operations using Lua scripts

### Advanced Features
7. **Pipelining** - Batch operations for improved performance
8. **Transactions** - Atomic multi-key operations (MULTI/EXEC)
9. **Pub/Sub** - Event-driven messaging for real-time updates
10. **Cache Warming** - Pre-loading cache after restarts
11. **Connection Pooling** - Efficient connection management
12. **Statistics & Monitoring** - Performance metrics and cache hit rates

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

- **Strings**: Product cache, session data, counters
- **Hashes**: Shopping cart items, user profiles
- **Sorted Sets**: Rate limiting logs, popular products leaderboard
- **Pub/Sub**: Event messaging channels
- **Lua Scripts**: Atomic inventory operations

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

## Code Patterns Demonstrated

### 1. Cache-Aside Pattern
```python
# Check cache first
product = app.get_product(product_id)
if not product:
    # Cache miss - fetch from DB
    product = app.get_product_from_db(product_id)
    app.cache_product(product_id, product)
```

### 2. Connection Pooling
```python
# Automatic connection pooling
app = RedisECommerceApp(use_pool=True)
```

### 3. Pipelining
```python
# Batch operations
with app.pipeline() as pipe:
    pipe.set('key1', 'value1')
    pipe.set('key2', 'value2')
```

### 4. Lua Scripts for Atomicity
```python
# Atomic check-and-decrement
app.decrement_inventory(product_id, quantity)
```

### 5. Pub/Sub Event Handling
```python
# Subscribe to events
app.subscribe_to_events(['order:created'], event_handler)
# Publish events
app.publish_event('order:created', event_data)
```

## Extending the Demo

You can extend this demo by adding:

- **Redis Streams**: Persistent message queues with consumer groups
- **Geospatial**: Location-based product search (GEOADD, GEORADIUS)
- **Bitmaps**: User activity tracking (SETBIT, BITCOUNT)
- **HyperLogLog**: Unique visitor counting
- **Redis Modules**: RedisJSON, RedisSearch, RedisTimeSeries

## Performance Notes

- All operations are atomic
- Cache reduces database load
- Sub-millisecond response times
- Horizontal scaling with Redis Cluster

## Troubleshooting

### Connection Issues

**Problem**: `ConnectionError` when running the demo

**Solutions**:
1. Ensure Redis is running:
   ```bash
   redis-cli ping  # Should return PONG
   ```

2. Check Redis is accessible:
   ```bash
   redis-cli -h localhost -p 6379
   ```

3. For Docker:
   ```bash
   docker ps | grep redis
   docker logs redis
   ```

### Performance Issues

**Problem**: Slow operations

**Solutions**:
- Use pipelining for batch operations
- Check memory usage: `redis-cli INFO memory`
- Monitor slow queries: `redis-cli SLOWLOG GET 10`
- Use SCAN instead of KEYS for large datasets
- Enable connection pooling (default in this demo)

### Memory Issues

**Problem**: Redis running out of memory

**Solutions**:
- Set `maxmemory` in redis.conf
- Configure eviction policy: `maxmemory-policy allkeys-lru`
- Monitor memory: `redis-cli INFO memory`
- Use appropriate data structures (hashes vs JSON strings)

## Performance Tips

1. **Use Pipelining**: Batch multiple commands together
2. **Connection Pooling**: Reuse connections (enabled by default)
3. **Choose Right Data Structure**: Hashes for objects, Sorted Sets for rankings
4. **Set Appropriate TTLs**: Don't let data accumulate indefinitely
5. **Use SCAN**: Instead of KEYS for large datasets
6. **Monitor Hit Rates**: Track cache effectiveness
7. **Lua Scripts**: For complex atomic operations

## Production Considerations

For production use, consider:

- **Connection Pooling**: ✅ Implemented in this demo
- **Error Handling**: ✅ Basic error handling included
- **Monitoring**: ✅ Statistics method included
- **Backup Strategies**: Configure RDB/AOF persistence
- **Security**: 
  - Enable authentication (`requirepass`)
  - Use SSL/TLS for remote connections
  - Restrict network access (bind to specific IPs)
- **High Availability**: 
  - Redis Sentinel for automatic failover
  - Redis Cluster for horizontal scaling
- **Monitoring Tools**:
  - RedisInsight (GUI)
  - Prometheus + Redis exporter
  - Custom monitoring using `INFO` command

## Key Learnings

This demo teaches:

1. **When to use Redis**: Caching, sessions, real-time data
2. **Data Structure Selection**: Choosing the right structure for your use case
3. **Performance Optimization**: Pipelining, connection pooling, Lua scripts
4. **Atomic Operations**: Ensuring data consistency
5. **Event-Driven Architecture**: Pub/Sub for decoupled systems
6. **Production Patterns**: Error handling, monitoring, scalability

## Learn More

See `redis_notes.md` for comprehensive Redis documentation including:
- Detailed architecture explanations
- Data structures with examples
- Persistence options (RDB vs AOF)
- Replication and clustering
- Advanced topics (Transactions, Lua, Pub/Sub, Streams)
- Troubleshooting guide
- Performance optimization
- Redis modules

## Additional Resources

- [Redis Official Documentation](https://redis.io/docs/)
- [Redis Commands Reference](https://redis.io/commands/)
- [Redis Python Client](https://redis-py.readthedocs.io/)
- [Redis Best Practices](https://redis.io/docs/manual/patterns/)
