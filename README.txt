DUSKMANDER Discord Voice Bot - Deploy Package

Files included:
- duskmander_bot.py  (voice-only bot, never sends text messages)
- sounds/            (all generated .wav sound clips)
- requirements.txt   (discord.py[voice]==2.7.1, davey==0.1.7)
- Dockerfile         (installs ffmpeg and runs the bot)
- .gitignore         (prevents committing secrets)

Environment variables to set on your host (NEVER commit your token!):
- DISCORD_BOT_TOKEN=<your bot token>
- DISCORD_VOICE_CHANNEL_ID=623198114584461345

Railway / Docker deploy:
1. Upload this folder's contents to a PRIVATE GitHub repo.
2. In Railway: New Project -> Deploy from GitHub repo.
3. Under Variables, add DISCORD_BOT_TOKEN and DISCORD_VOICE_CHANNEL_ID.
4. Railway detects Dockerfile and starts the bot automatically.
