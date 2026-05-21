# JalaBot

Anonymous Telegram chat bot from the JalaJO ecosystem featuring a Smart Match Algorithm and AI Features. Built for high concurrency on a zero-cost infrastructure.

## 🌟 Key Features
- **⚡ Fast Random Pairing**: Connect to a stranger in under 10 seconds.
- **🎯 Smart Match (Premium)**: Matched based on hobbies, age, profession, and interests (Weighted Scoring).
- **🤖 AI Wingman**: AI breaks the ice if the chat goes silent (1 minute awkward silence).
- **🕵️ Mutual Reveal (Co-op Quest)**: Reveal identities with your partner through AI intimacy games.
- **🛡️ Safe & Anonymous**: No personal data leaked without explicit consent.

## 🏗️ Infrastructure
- **Python Bot**: Deployed on Koyeb (512MB limit).
- **Redis Server**: Deployed on a separate Koyeb account (512MB limit). Secured via password.
- **Database**: Turso (SQLite).

## 💻 Installation
1. Clone this repository.
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Copy the environment file and fill it:
   ```bash
   cp .env.example .env
   ```

## 🚀 Usage
```bash
python main.py
```

## 📱 Bot Commands
- `/start` — Register profile and enter the main menu.
- `/next` — End current session and immediately find a new partner.
- `/stop` — Leave the chat and return to the main menu.
- `/profile` — Edit profile data (bio, interests, hobbies).
- `/report` — Report user for violations.
- `/block` — Block current partner.
- `/reveal` — Invite partner to play a Co-op Quest to mutually reveal identities.
- `/analyze` — Analyze your last conversation with AI (Premium).
