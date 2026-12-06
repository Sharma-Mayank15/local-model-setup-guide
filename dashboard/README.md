# Qwen Dashboard

The web dashboard for local Qwen: chat, saved chats, analytics, and system health.

- Runs automatically at login (`~/Library/LaunchAgents/com.local.qwen-dashboard.plist`).
- Open http://localhost:8765. From other devices, use any username + the password in `.password`.
- `server.py`: Python standard library only. `index.html`: the whole UI. `data/`: chats + usage log.

Full guide: `~/Desktop/Qwen/GUIDE.md`
