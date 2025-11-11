# Redis: Comprehensive Guide and Architecture

## Table of Contents
1. [Introduction to Redis](#introduction-to-redis)
2. [Redis Architecture](#redis-architecture)
3. [Data Structures](#data-structures)
4. [Persistence and Replication](#persistence-and-replication)
5. [Performance Characteristics](#performance-characteristics)
6. [Use Cases](#use-cases)
7. [Python Integration](#python-integration)

---

## Introduction to Redis

**Redis** (Remote Dictionary Server) is an open-source, in-memory data structure store that can be used as:
- **Database**: Primary data store
- **Cache**: High-speed caching layer
- **Message Broker**: Pub/sub messaging system
- **Session Store**: User session management

### Key Features
- **In-Memory Storage**: Data stored in RAM for ultra-fast access
- **Data Structures**: Rich set of data types (strings, lists, sets, hashes, sorted sets, etc.)
- **Persistence**: Optional disk persistence for durability
- **Replication**: Master-slave replication for high availability
- **Atomic Operations**: All operations are atomic
- **Pub/Sub**: Built-in publish/subscribe messaging
- **Lua Scripting**: Server-side scripting support

---

## Redis Architecture

### 1. Core Architecture Components

#### **Single-Threaded Event Loop**
- Redis uses a single-threaded event loop model
- All commands are executed sequentially
- Non-blocking I/O using epoll/kqueue
- Extremely fast due to:
  - No context switching overhead
  - No synchronization primitives needed
  - Simple execution model

#### **Memory Management**
- All data stored in RAM
- Configurable memory limits (`maxmemory`)
- Eviction policies when memory limit reached:
  - `noeviction`: Return errors when memory limit reached
  - `allkeys-lru`: Evict least recently used keys
  - `allkeys-lfu`: Evict least frequently used keys
  - `volatile-lru`: Evict LRU keys with expiration
  - `volatile-lfu`: Evict LFU keys with expiration
  - `allkeys-random`: Random eviction
  - `volatile-random`: Random eviction of keys with expiration
  - `volatile-ttl`: Evict keys with shortest TTL

### 2. Data Persistence

Redis offers two persistence mechanisms:

#### **RDB (Redis Database Backup)**
- Point-in-time snapshots
- Binary format, compact
- Fork-based snapshotting
- Configurable frequency
- Pros: Fast recovery, compact files
- Cons: May lose data between snapshots

#### **AOF (Append-Only File)**
- Logs every write operation
- More durable than RDB
- Can be synced:
  - `everysec`: Sync every second (default)
  - `always`: Sync on every write
  - `no`: Let OS decide
- Pros: Better durability, human-readable
- Cons: Larger files, slower recovery

#### **Hybrid Approach**
- Use both RDB and AOF together
- RDB for fast recovery
- AOF for durability

### 3. Replication Architecture

#### **Master-Slave Replication**
```
Master Redis Instance
    │
    ├───> Slave 1 (Read Replica)
    ├───> Slave 2 (Read Replica)
    └───> Slave 3 (Read Replica)
```

**How it works:**
1. Slave connects to master
2. Master sends full RDB snapshot initially
3. Master streams all subsequent commands
4. Slaves can serve read requests
5. Automatic reconnection on failure

**Features:**
- Asynchronous replication
- One master, multiple slaves
- Slaves can have their own slaves (cascading)
- Partial resynchronization after disconnection

### 4. Redis Cluster Architecture

For horizontal scaling and high availability:

```
Redis Cluster (6 nodes minimum)
├── Node 1 (Master) ──> Node 4 (Replica)
├── Node 2 (Master) ──> Node 5 (Replica)
└── Node 3 (Master) ──> Node 6 (Replica)
```

**Key Concepts:**
- **Hash Slots**: 16384 slots distributed across nodes
- **Key Hashing**: Keys mapped to slots using CRC16
- **Automatic Sharding**: Data distributed automatically
- **High Availability**: Automatic failover
- **No Proxy Needed**: Clients route directly to nodes

### 5. Sentinel Architecture

For automatic failover and monitoring:

```
Sentinel 1 ──┐
Sentinel 2 ──┼──> Monitor Master
Sentinel 3 ──┘
    │
    ├──> Detect Master Failure
    ├──> Elect New Master
    └──> Update Configuration
```

**Features:**
- Monitors master and replicas
- Automatic failover
- Configuration provider
- Notification system

---

## Data Structures

### 1. Strings
- Simple key-value pairs
- Can store strings, integers, floats
- Max size: 512 MB
- Operations: GET, SET, INCR, DECR, APPEND

### 2. Lists
- Ordered collection of strings
- Implemented as linked lists
- Operations: LPUSH, RPUSH, LPOP, RPOP, LRANGE
- Use cases: Queues, stacks, timelines

### 3. Sets
- Unordered collection of unique strings
- Implemented as hash tables
- Operations: SADD, SREM, SMEMBERS, SINTER, SUNION
- Use cases: Tags, followers, unique items

### 4. Sorted Sets
- Sets with scores for ordering
- Implemented as skip lists + hash tables
- Operations: ZADD, ZRANGE, ZRANK, ZSCORE
- Use cases: Leaderboards, rankings, time-series

### 5. Hashes
- Field-value pairs within a key
- Operations: HSET, HGET, HGETALL, HDEL
- Use cases: User profiles, objects, counters

### 6. Bitmaps
- String operations on bits
- Operations: SETBIT, GETBIT, BITCOUNT, BITOP
- Use cases: Real-time analytics, user activity

### 7. HyperLogLog
- Probabilistic data structure for cardinality
- Operations: PFADD, PFCOUNT, PFMERGE
- Use cases: Unique visitors, distinct counts

### 8. Streams
- Log-like data structure
- Operations: XADD, XREAD, XGROUP
- Use cases: Event sourcing, message queues

### 9. Geospatial
- Store and query geographic coordinates
- Operations: GEOADD, GEODIST, GEORADIUS
- Use cases: Location-based services

---

## Persistence and Replication

### Persistence Configuration

```redis
# RDB Configuration
save 900 1      # Save if at least 1 key changed in 900 seconds
save 300 10     # Save if at least 10 keys changed in 300 seconds
save 60 10000   # Save if at least 10000 keys changed in 60 seconds

# AOF Configuration
appendonly yes
appendfsync everysec  # everysec, always, or no
```

### Replication Configuration

**Master:**
```redis
# No special configuration needed
```

**Slave:**
```redis
replicaof <master-ip> <master-port>
replica-read-only yes
```

---

## Performance Characteristics

### Speed
- **Throughput**: 100,000+ operations/second
- **Latency**: Sub-millisecond for simple operations
- **Factors affecting performance**:
  - Network latency
  - Command complexity
  - Data size
  - Persistence settings

### Memory Efficiency
- **Overhead**: ~100 bytes per key
- **Compression**: Can compress values
- **Memory optimization**: Use appropriate data structures

### Scalability
- **Vertical**: Limited by RAM
- **Horizontal**: Redis Cluster, sharding
- **Read scaling**: Replication
- **Write scaling**: Sharding/partitioning

---

## Use Cases

### 1. Caching
- Cache database queries
- Cache API responses
- Cache computed results
- TTL-based expiration

### 2. Session Management
- Store user sessions
- Distributed session storage
- Fast session retrieval

### 3. Real-time Analytics
- Counters and metrics
- Real-time dashboards
- User activity tracking

### 4. Leaderboards
- Game scores
- Rankings
- Top-N queries

### 5. Rate Limiting
- API rate limiting
- Request throttling
- Sliding window counters

### 6. Pub/Sub Messaging
- Real-time notifications
- Event broadcasting
- Chat systems

### 7. Job Queues
- Background job processing
- Task queues
- Delayed jobs

### 8. Full-Text Search
- With RedisSearch module
- Indexing and querying
- Faceted search

---

## Python Integration

### Installation
```bash
pip install redis
```

### Basic Usage
```python
import redis

# Connect to Redis
r = redis.Redis(host='localhost', port=6379, db=0)

# String operations
r.set('key', 'value')
value = r.get('key')

# Hash operations
r.hset('user:1', 'name', 'John')
name = r.hget('user:1', 'name')

# List operations
r.lpush('queue', 'item1')
item = r.rpop('queue')

# Set operations
r.sadd('tags', 'python', 'redis')
tags = r.smembers('tags')

# Sorted set operations
r.zadd('leaderboard', {'player1': 100})
top_players = r.zrevrange('leaderboard', 0, 9)
```

### Connection Pooling
```python
import redis

pool = redis.ConnectionPool(host='localhost', port=6379, db=0, max_connections=50)
r = redis.Redis(connection_pool=pool)
```

### Pipelining
```python
pipe = r.pipeline()
pipe.set('key1', 'value1')
pipe.set('key2', 'value2')
pipe.execute()
```

### Pub/Sub
```python
# Publisher
r.publish('channel', 'message')

# Subscriber
pubsub = r.pubsub()
pubsub.subscribe('channel')
for message in pubsub.listen():
    print(message)
```

---

## Best Practices

### 1. Key Naming
- Use consistent naming conventions
- Use colons as separators: `user:123:profile`
- Keep keys descriptive but concise

### 2. Expiration
- Set TTL on temporary data
- Use EXPIRE or SET with EX option
- Monitor memory usage

### 3. Connection Management
- Use connection pooling
- Reuse connections
- Handle connection errors gracefully

### 4. Data Modeling
- Choose appropriate data structures
- Avoid storing large objects
- Use hashes for objects
- Use sorted sets for rankings

### 5. Security
- Use authentication (AUTH)
- Bind to specific interfaces
- Use SSL/TLS in production
- Restrict commands (rename-command)

### 6. Monitoring
- Monitor memory usage
- Track hit/miss ratios
- Monitor slow queries
- Set up alerts

### 7. Backup and Recovery
- Regular RDB backups
- AOF for critical data
- Test recovery procedures
- Store backups off-server

---

## Redis vs Other Solutions

### Redis vs Memcached
- **Redis**: More data structures, persistence, replication
- **Memcached**: Simpler, multi-threaded, better for pure caching

### Redis vs MongoDB
- **Redis**: In-memory, fast, simple data structures
- **MongoDB**: Disk-based, complex queries, document store

### Redis vs RabbitMQ
- **Redis**: Pub/sub, simple queues, in-memory
- **RabbitMQ**: Full-featured message broker, persistent queues

---

## Conclusion

Redis is a powerful, versatile tool that excels at:
- High-speed data access
- Caching layers
- Real-time applications
- Session management
- Pub/sub messaging

Understanding its architecture helps in:
- Optimizing performance
- Designing scalable systems
- Choosing appropriate data structures
- Configuring for reliability

The single-threaded model, combined with in-memory storage and efficient data structures, makes Redis one of the fastest data stores available.
