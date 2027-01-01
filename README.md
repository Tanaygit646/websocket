# WebSocket Real-Time Chat Platform

## 1. What Is This Project?

- **Full-stack real-time chat application** built with **FastAPI**, **React**, **PostgreSQL**, and **Redis**.
- Provides five communication experiences:
  - Direct client-to-client chat.
  - Named room chat.
  - Random stranger matching.
  - Friend-only private chat.
  - Friend requests and presence.
- Uses WebSockets for live, bidirectional communication and REST APIs for authentication and persistent data.
- Supports horizontal scaling by sharing connection state and event delivery through Redis.

## 2. Why Was It Built?

- **Real-time communication:** WebSockets allow the server and browser to exchange messages immediately.
- **Multiple chat models:** The project demonstrates direct messaging, rooms, matchmaking, and persistent private conversations.
- **Distributed state:** Redis stores shared presence, room membership, random-match state, Pub/Sub events, and cache data.
- **Persistent history:** PostgreSQL stores users, friend relationships, and private messages.
- **Production-oriented learning:** Authentication, migrations, caching, delivery acknowledgements, heartbeats, and load testing are included.

## 3. How Does It Work?

1. A user registers or signs in through the REST API.
2. The server creates a JWT containing the user ID.
3. The React frontend sends the JWT to protected REST endpoints and WebSocket connections.
4. FastAPI validates the JWT and registers the WebSocket connection.
5. Redis shares transient state and broadcasts events between server instances.
6. PostgreSQL stores accounts and durable private/friend data.
7. The frontend updates the active conversation and online status.

---

## 4. Core Features

### Authentication

- User registration with unique username and email.
- Argon2 password hashing through `pwdlib`.
- Login using email and password.
- JWT authentication using `HS256`.
- Access tokens expire after 30 minutes.
- Protected HTTP routes use FastAPI `HTTPBearer`.
- WebSocket routes receive the JWT as a `token` query parameter.

### Direct Chat

- Endpoint: `ws://HOST/ws/{client_id}?token=JWT`
- Uses a unique client ID for the connection.
- Sends a message to a named recipient.
- Reports successful delivery or an offline/user-not-found error.

**Send format:**

```json
{
  "type": "message",
  "to": "recipient-client-id",
  "content": "Hello"
}
```

### Room Chat

- Endpoint: `ws://HOST/ws/room/{room_id}?token=JWT`
- Users join a room using its name.
- Redis tracks room membership.
- Redis Pub/Sub distributes room events across server instances.
- Join and leave system messages are broadcast to room members.

**Send format:**

```json
{
  "message": "Hello from the room"
}
```

### Random Stranger Chat

- Endpoint: `ws://HOST/ws/random?token=JWT`
- Users are placed in a Redis-backed waiting queue.
- Redis Lua scripts atomically prevent duplicate connections and perform matching.
- Heartbeats keep the connection and match active.
- The `next` or `next_stranger` event removes the current partner and searches again.

**Send format:**

```json
{
  "type": "message",
  "content": "Hello"
}
```

**Next-stranger format:**

```json
{
  "type": "next"
}
```

### Friends

- Send and receive friend requests.
- Incoming requests are fetched by the authenticated user.
- Requests can be accepted or rejected.
- Accepted friendships are required for private messaging.
- Friendship data is stored in PostgreSQL.

### Private Chat

- Endpoint: `ws://HOST/ws/private?token=JWT`
- Messages are only accepted between users who are accepted friends.
- Messages are saved to PostgreSQL.
- Redis Pub/Sub delivers live messages across server instances.
- Offline messages are loaded as pending messages when the recipient reconnects.
- Private chat supports `sent`, `delivered`, and `read` message states.

**Send format:**

```json
{
  "receiver_id": 42,
  "content": "Hello from private chat"
}
```

**Delivery acknowledgement:**

```json
{
  "type": "delivery_ack",
  "message_id": 123
}
```

**Read acknowledgement:**

```json
{
  "type": "read_ack",
  "message_id": 123
}
```

### Presence

- Tracks whether a user has an active WebSocket session.
- Stores connection IDs in Redis sorted sets.
- A 20-second heartbeat refreshes a 60-second presence timeout.
- Redis Lua scripts atomically register, refresh, remove, and query presence.
- The frontend refreshes friend and online status every 30 seconds.

---

## 5. Technology Stack

### Backend

- **Python**
- **FastAPI** for REST and WebSocket routing.
- **Uvicorn** as the ASGI server.
- **Pydantic** for request and WebSocket message validation.
- **SQLAlchemy** for PostgreSQL models and ORM operations.
- **Alembic** for database migrations.
- **PyJWT** for JWT creation and validation.
- **pwdlib** for password hashing.
- **Redis asyncio client** for caching, Pub/Sub, matchmaking, rooms, and presence.

### Frontend

- **React 18**
- **Vite 6**
- **Lucide React** for icons.
- **Fetch API** for REST requests.
- Native browser **WebSocket API** for live connections.

### Storage

- **PostgreSQL** for durable application data.
- **Redis** for transient, shared, and cache-oriented data.

### Testing and Load Tools

- Python Redis/Lua test scripts.
- **k6** WebSocket and connection load tests.
- HTTP token generation utility for load testing.

---

## 6. Architecture

### Application Entry Point

- [main.py](main.py) creates the FastAPI application.
- The lifespan handler connects Redis at startup and closes it during shutdown.
- CORS rules allow local Vite and static-server origins plus an optional deployed frontend URL.
- `/` confirms the server is running.
- `/health/redis` verifies Redis connectivity.

### REST and WebSocket Routers

- [auth/router.py](auth/router.py): register, login, and current-user profile.
- [friends/router.py](friends/router.py): friend requests and accepted friendships.
- [private_chat/router.py](private_chat/router.py): persistent private messages and private WebSockets.
- [chat/router.py](chat/router.py): direct client chat.
- [rooms/router.py](rooms/router.py): room chat.
- [random_chat/router.py](random_chat/router.py): stranger matchmaking.
- [chat/presence_router.py](chat/presence_router.py): online-status HTTP endpoints.

### Database Layer

- [database/models.py](database/models.py) defines:
  - `User`
  - `FriendRequest`
  - `PrivateMessage`
- [database/database.py](database/database.py) creates the SQLAlchemy engine and database sessions.
- [migrations/](migrations/) contains Alembic schema migrations.

### Redis Layer

- [core/redis.py](core/redis.py) creates and manages the shared Redis client.
- [core/pubsub.py](core/pubsub.py) distributes events between FastAPI server instances.
- [chat/redis_presence.py](chat/redis_presence.py) implements Redis Lua presence operations.
- [chat/presence_service.py](chat/presence_service.py) sends periodic presence heartbeats.
- [core/cache.py](core/cache.py) serializes JSON cache values and manages Redis TTLs.

### Horizontal Scaling Concepts

- WebSocket connections remain attached to the FastAPI process that accepts them.
- Redis Pub/Sub forwards events to every process that has subscribed to the relevant channel.
- Redis presence and matchmaking state are not limited to local process memory.
- Room and private connection managers unsubscribe from Redis channels when sockets disconnect.

---

## 7. REST API Summary

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/auth/register` | Create a user |
| `POST` | `/auth/login` | Return a JWT |
| `GET` | `/auth/me` | Return the authenticated profile |
| `POST` | `/friends/requests/{receiver_id}` | Send a friend request |
| `GET` | `/friends/requests/incoming` | List pending incoming requests |
| `PUT` | `/friends/requests/{request_id}/accept` | Accept a request |
| `PUT` | `/friends/requests/{request_id}/reject` | Reject a request |
| `GET` | `/friends/` | List accepted friends |
| `POST` | `/private/messages` | Send a persistent private message |
| `GET` | `/private/messages/{friend_id}` | Retrieve a private conversation |
| `GET` | `/presence/online` | List online user IDs |
| `GET` | `/presence/online/{user_id}` | Check one user's status |
| `GET` | `/health/redis` | Check Redis connectivity |

---

## 8. Environment Variables

Create a `.env` file in the project root:

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE
REDIS_URL=redis://localhost:6379/0
JWT_SECRET_KEY=replace-with-at-least-32-random-characters
JWT_ALGORITHM=HS256
FRONTEND_URL=http://localhost:5173
VITE_API_BASE_URL=http://127.0.0.1:8000
```

### Variable Requirements

- `DATABASE_URL`: Required PostgreSQL SQLAlchemy connection URL.
- `REDIS_URL`: Redis connection URL; defaults to `redis://localhost:6379/0`.
- `JWT_SECRET_KEY`: Required and must contain at least 32 characters.
- `JWT_ALGORITHM`: Required and must be `HS256`.
- `FRONTEND_URL`: Optional deployed frontend origin.
- `VITE_API_BASE_URL`: Optional frontend API URL; defaults to `http://127.0.0.1:8000`.

---

## 9. Local Setup

### Prerequisites

- Python 3.10 or newer.
- PostgreSQL.
- Redis.
- Node.js and npm.

### 9.1 Create and Activate a Python Environment

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 9.2 Configure PostgreSQL

Create a PostgreSQL database, then add its connection URL to `DATABASE_URL`.

### 9.3 Run Migrations

```bash
alembic upgrade head
```

To create a future migration after changing SQLAlchemy models:

```bash
alembic revision --autogenerate -m "describe the schema change"
```

### 9.4 Start Redis

Example for a local Redis installation:

```bash
redis-server
```

### 9.5 Start the Backend

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

- API documentation: `http://127.0.0.1:8000/docs`
- Alternative ReDoc: `http://127.0.0.1:8000/redoc`
- Redis health: `http://127.0.0.1:8000/health/redis`

### 9.6 Start the Frontend

```bash
cd frontend
npm install
npm run dev
```

The Vite development server normally runs at `http://localhost:5173`.

---

## 10. Authentication Example

### Register

```bash
curl -X POST http://127.0.0.1:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","email":"alice@example.com","password":"strong-password"}'
```

### Login

```bash
curl -X POST http://127.0.0.1:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"alice@example.com","password":"strong-password"}'
```

Use the returned `message` value as the Bearer token:

```bash
curl http://127.0.0.1:8000/auth/me \
  -H "Authorization: Bearer YOUR_JWT"
```

For WebSockets, URL-encode the JWT and pass it in the query string:

```text
ws://127.0.0.1:8000/ws/private?token=YOUR_JWT
```

---

## 11. Important Implementation Concepts

- **ASGI:** FastAPI handles asynchronous HTTP and WebSocket traffic through an ASGI server.
- **JWT:** Signed login tokens carry the user ID and expiration time.
- **Password hashing:** Plain-text passwords are never stored.
- **SQLAlchemy sessions:** Short-lived database sessions are used for each request or WebSocket event.
- **Connection managers:** Each chat mode tracks live WebSocket objects and Redis subscriptions.
- **Redis Pub/Sub:** The server publishes events, while subscribed server instances route them to local sockets.
- **Redis Lua:** Matching and presence operations are executed atomically inside Redis.
- **Heartbeats:** Timed tasks refresh Redis state and detect stale connections.
- **Caching:** Private conversation history uses versioned Redis keys and a 30-second TTL.
- **Delivery states:** Private messages move through `sent`, `delivered`, and `read`.
- **Pending delivery:** Undelivered private messages are fetched when a recipient reconnects.
- **CORS:** Browser origins are restricted by FastAPI middleware.
- **Load testing:** k6 scenarios measure connection and message behavior under concurrency.

---

## 12. Redis Key Patterns

| Pattern | Purpose |
|---|---|
| `presence:user:{id}` | Redis sorted set of active presence connection IDs |
| `app:private:{id}` | Private-chat Pub/Sub channel |
| `app:room:{room}` | Room Pub/Sub channel |
| `app:global:broadcast` | Direct-chat broadcast channel |
| `app:global:{client_id}` | Direct-chat personal channel |
| `random:*` | Waiting queue, connections, matches, and heartbeats |
| `rooms:{room}:members` | Room member set |
| `cache:private:messages:*` | Versioned private-conversation cache |

Redis keys for shared application state make services communicate independently of local Python process memory.

---

## 13. Load Testing

The [load-tests/](load-tests/) directory contains k6 scripts for:

- Opening many authenticated WebSocket connections.
- Sending direct-chat messages.
- Measuring delivery, duplicates, failures, and acknowledgements.

Generate test tokens:

```bash
cd load-tests
python get_tokens.py
```

Run the connection test:

```bash
k6 run websocket_test.js
```

Run the message test:

```bash
k6 run message_test.js
```

Update `BASE_URL` and WebSocket host values in the scripts if testing a local or alternate deployment.

---

## 14. Project Structure

```text
.
├── auth/                  # Authentication, JWT, and user dependencies
├── chat/                  # Direct chat, presence, and Redis Pub/Sub behavior
├── core/                  # Redis, Pub/Sub, caching, and configuration
├── database/              # SQLAlchemy engine and models
├── friends/               # Friend request and friendship APIs
├── frontend/              # React and Vite interface
├── load-tests/            # k6 load-test scripts and token utility
├── migrations/            # Alembic database migrations
├── private_chat/          # Persistent private messaging
├── random_chat/           # Redis-backed stranger matching
├── rooms/                 # Redis-backed room chat
├── test_redis_lua/        # Redis Lua behavior tests
├── index.html             # Standalone static page
├── main.py                # FastAPI application entry point
└── requirements.txt       # Python dependencies
```

---

## 15. Security and Operational Notes

- Keep `JWT_SECRET_KEY` private and rotate it when necessary.
- Use HTTPS and secure WebSocket (`wss://`) in production.
- Restrict CORS origins to trusted frontend domains.
- Configure PostgreSQL and Redis credentials through environment variables.
- Do not commit `.env`, private keys, database credentials, or generated load-test tokens.
- Validate and size-limit user input.
- Private messages are only returned to accepted friends.
- Direct-chat client IDs and room names should be treated as user-controlled routing values.
- Replace development secrets before deployment.

---

## 16. Common Troubleshooting

### Database URL Missing

- Confirm `DATABASE_URL` exists in `.env`.
- Restart the backend after changing environment variables.

### JWT Secret Missing or Rejected

- Set `JWT_SECRET_KEY` to at least 32 characters.
- Set `JWT_ALGORITHM=HS256`.

### Redis Connection Failed

- Confirm Redis is running.
- Check `REDIS_URL`.
- Open `/health/redis` to verify connectivity.

### WebSocket Closed with Policy Error

- Ensure the JWT is included as `?token=...`.
- Check whether the token expired.
- Confirm the referenced user still exists.

### Frontend Cannot Reach Backend

- Verify `VITE_API_BASE_URL`.
- Ensure CORS allows the frontend origin.
- Restart Vite after changing `VITE_API_BASE_URL`.

### Migration Fails

- Confirm PostgreSQL is reachable.
- Confirm `DATABASE_URL` is valid.
- Run `alembic upgrade head` from the repository root.

