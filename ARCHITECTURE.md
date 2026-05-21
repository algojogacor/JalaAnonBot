# ARCHITECTURE — JalaBot

This document serves as the final, audited architectural reference for JalaBot. It explains the infrastructure, database responsibilities, and system workflows.

## 1. Infrastructure & Deployment
JalaBot is designed for high scalability with $0 operational cost by maximizing free tiers.

- **Service 1: Bot Application (Koyeb Account A)**
  - Limit: 512 MB RAM.
  - Stack: Python 3, aiogram 3.x.
  - Role: Runs Telegram long-polling / webhooks, processes commands, and calls the Gemini API.
- **Service 2: Cache & Queue (Upstash)**
  - Limit: Free tier (Singapore).
  - Stack: Serverless Redis with TLS.
  - Role: Handles user matching queues, active session states, and rate limiting.
  - Security: Communicates over the public internet. MUST be secured with Upstash password and TLS enabled.
- **Database (Turso)**
  - Role: Persistent storage (User Profiles, Chat History, Premium/Billing Data).
- **AI Engine (Google Gemini API)**
  - Role: AI Wingman, Analyzer, Co-op Quest, and JSON extraction during onboarding.

## 2. Data Split (Turso vs Redis)
To prevent OOM (Out of Memory) crashes and latency, data is strictly separated:

- **Redis (In-Memory)**: 
  - `queue:basic` (List) -> FIFO queue for basic users.
  - `queue:premium` (List/Sorted Set) -> Queue for premium users (weighted scoring algorithm).
  - `session:active:{telegram_id}` (Hash) -> Stores partner ID and `last_message_at` for instant message routing without hitting the disk.
- **Turso (SQLite)**:
  - `users` table: telegram_id, bio, age, hobbies, interests, premium_status.
  - `sessions_history` table: Logs of when User A and User B matched and ended.
  - `reports` table: Block/report logs.

## 3. Core Workflows

### A. Registration Flow (`/start`)
1. User sends `/start`.
2. Bot checks if `telegram_id` exists in the `users` table (Turso).
3. If not, the bot initiates Onboarding: capturing age, gender, hobbies, and bio (Natural Language).
4. Gemini extracts data from the bio input into a structured JSON format.
5. Profile data is saved to Turso.

### B. Queue & Matching Flow (`/next`)
1. User sends `/next` or clicks "Find Partner".
2. Bot pushes the user into the Redis Queue (`queue:basic` or `queue:premium`).
3. **Queue Worker / Polling Logic**:
   - **Basic User**: `RPOP` 2 users from `queue:basic` and pair them instantly (< 10 seconds).
   - **Premium User**: Fetch users from the queue, calculate **Weighted Score** (hobbies 30%, age 15%, profession 10%, interests 20%, bio 15%), and pair the highest scores.
4. Bot creates a session state in Redis: `session:active:{user_A} = user_B` and vice versa.
5. Bot logs the match in `sessions_history` (status "open") in Turso.
6. Notification sent: *"Partner found! Start chatting."*

### C. Anonymous Chat Routing
1. User A sends text/sticker/photo.
2. Bot reads Redis `session:active:{user_A}` to get User B's ID.
3. Bot relays the message to User B anonymously (no *forwarded from* header).
4. Bot updates `last_message_at` in Redis to the current timestamp.

### D. AI Wingman (Silence Trigger)
1. A background task (`asyncio` loop) runs every 10-20 seconds checking all `session:active` in Redis.
2. If it finds a session with `last_message_at` older than 1 minute (awkward silence):
3. Bot pulls the last 10 chat logs from temporary memory and sends them to Gemini API.
4. Gemini responds with an icebreaker or a witty roast.
5. Bot sends this message to both users as the "🤖 AI Wingman".
6. `last_message_at` is reset to prevent spamming.

### E. End of Session (`/stop` or `/next`)
1. User sends `/stop`.
2. Bot deletes `session:active` keys from Redis for both users.
3. Bot updates `sessions_history` in Turso to status "closed".
4. Bot sends *"Your partner has left the chat."* to the remaining user.

## 4. Security & Reliability
- **Redis Password**: Enforced `--requirepass Arya260408` on the Koyeb deployment.
- **Rate Limiting**: Enforce a strict rate limit for the `/next` command (maximum 1 request per 5 seconds per user) via a Redis TTL key to prevent spam and queue flooding.
- **Koyeb Sleep/Idle Prevention**: Run a minimal `aiohttp` web server alongside the bot on the same process, listening on `0.0.0.0:8000`. This provides the required open HTTP port so Koyeb does not put the instance to sleep.

