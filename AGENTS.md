# AGENTS.md — JalaBot Developer Guide

This is the "brain" for AI agents working on JalaBot. For every new session, the agent MUST adhere to these rules.

## 📌 Project Overview
- **Project Name**: JalaBot
- **Description**: Anonymous Telegram chat bot under the JalaJO ecosystem. Uses a "free premium, paid AI" business model with a Smart Match algorithm.

## 🛠️ Tech Stack & Infrastructure
- **Bot Hosting**: Koyeb Account A (Max 512MB RAM).
- **Redis Hosting**: Upstash (Singapore, free tier, TLS enabled).
- **Language**: Python 3.x
- **Bot Framework**: aiogram 3.x
- **Database**: Turso (Persistent storage: users, history)
- **Cache/Queue**: Redis (Volatile storage: active routing, queues). MUST use TLS/SSL connection.
- **AI**: Gemini API (Google)

## ⚖️ Coding Rules (Strict)
1. **Always Asynchronous**: Use `asyncio` and `async`/`await` for all handlers and I/O (Turso, Redis, Telegram).
2. **Type Hinting**: Use strict Python type hints (`-> None`, `Dict[str, Any]`, etc.).
3. **No Hardcode Secrets**: Never hardcode credentials. Use `os.getenv`.
4. **Safety First**: NEVER `DROP TABLE` or delete the database.
5. **Memory Management**: Since the bot runs on 512MB RAM, avoid loading massive arrays into memory. Process data in streams or batches.
6. **Stateless Handlers**: All session state MUST live in Redis. Do not use global Python variables for chat states.


## 🚨 Error Handling Rules
1. **Redis Fallbacks**: All Redis calls MUST be wrapped in `try/except`. If Redis is unreachable or times out, notify the user gracefully (e.g., "Our matching servers are currently busy, please try again in a moment") and do not crash the bot.
2. **Gemini API Resilience**: All Gemini API calls must have a strict timeout. Provide a graceful fallback message if the API fails, times out, or quota is exceeded.
3. **Bulletproof Main Loop**: Never let an unhandled exception kill the main polling/webhook loop. Catch general exceptions at the top level of your handlers.

## 📂 Folder Structure
```text
jalabot/
├── src/
│   ├── bot/          # Bot instance & dispatcher setup
│   ├── handlers/     # Command handlers (/start, /next, /stop)
│   ├── services/     # Business logic (matching queue, AI wingman)
│   ├── database/     # Turso queries & schema
│   ├── redis/        # Redis connection & cache management
│   └── utils/        # Helper functions, logger
├── .env.example      # Environment template
├── requirements.txt  # Dependencies
└── main.py           # Entry point
```

## 🚀 Core Features
- **Queue Matching**: Basic users randomly paired < 10s. Premium users paired via Weighted Scoring algorithm. Handled in Redis.
- **Anonymous Sessions**: Message routing via Redis `session:active` keys without leaking IDs.
- **Mutual Reveal**: AI-driven Co-op quest to reveal identities.
- **AI Wingman**: Gemini automatically chimes in if the chat is silent for > 1 minute (monitored via Redis `last_message_at`).
- **Ghosting Insurance**: Pay to let AI analyze chat logs and roast/explain why the partner left.
