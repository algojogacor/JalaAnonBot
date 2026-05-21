# Changelog

All notable changes to the JalaBot project will be documented in this file.

## [Unreleased]
### Added
- Implemented the `/analyze` Ghosting Insurance command to provide an AI-driven post-chat analysis (reasons for silence, topics discussed, tips) within a 5-minute window after a chat ends (Premium).
- Created an AI Wingman background worker using an `asyncio` task and Redis `SCAN` to monitor active sessions for 60 seconds of silence without blocking the event loop.
- Implemented temporary chat log capture using Redis `LPUSH` and `LTRIM` to keep exactly the last 10 messages of a session for context.
- Integrated the Gemini API into the AI Wingman feature to automatically generate witty icebreakers or roasts based on the captured chat history.
- Built the Co-op Quest (Mutual Reveal) feature (`/reveal`) with an inline acceptance keyboard, `tg://user?id=` fallback linking, and a 60-second `asyncio.create_task` timeout backed by a Redis TTL safety net.
- Implemented `/start` command with aiogram FSM for step-by-step profile onboarding (age, gender, hobbies, bio).
- Integrated Gemini 2.5 Flash API to parse and structure raw onboarding data into clean JSON before saving to Turso.
- Built Queue Matching Worker supporting instant random pairs for basic users and Weighted Scoring (hobbies, interests, age, text overlap) for premium users.
- Added anonymous message routing utilizing `message.copy_to()` to prevent identity leaks via "forwarded from" headers.
- Implemented `/next` and `/stop` commands with automatic session cleanup and a 5-second rate limit on `/next` using Redis TTL.
- Added `/report` and `/block` moderation commands with an Inline Keyboard interface.
- Built a 5-minute `session:last_partner` cache window allowing users to report partners even after the chat has been abruptly closed.
- Created the project folder structure as specified in `AGENTS.md`.
- Added `main.py` entry point with graceful execution loop and shutdown handling.
- Setup `aiogram` 3.x bot instance and dispatcher globally in `src/bot/`.
- Implemented asynchronous Redis connection helper and ping check in `src/redis/`.
- Configured Turso database connection and schema initialization (Users, Sessions_History, Reports) in `src/database/` using `libsql-client`.
- Defined infrastructure split: 2 separate Koyeb accounts (512MB each) to run the Python Bot and Redis independently.
- Enforced Redis security with password authentication over public internet.
- All documentation files (`AGENTS.md`, `README.md`, `ARCHITECTURE.md`, `TODO.md`, `CHANGELOG.md`) fully translated to English and audited for technical accuracy.
- Core logic updated to rely entirely on Redis for active session states and queues to prevent I/O bottlenecks.
