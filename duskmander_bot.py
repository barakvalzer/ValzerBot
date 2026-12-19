"""Voice-only Discord bot that randomly plays your custom audio clips from sounds/
every minute in a voice channel—without sending any text messages in Discord.

Setup:
  1. Put your .wav / .mp3 / .ogg / .m4a clips inside a folder named "sounds"
     right next to this script (e.g. C:\\Users\\Barak\\Downloads\\sounds\\).
  2. Set your bot token and voice channel ID:
       Windows (cmd):
         set DISCORD_BOT_TOKEN=your_bot_token_here
         set DISCORD_VOICE_CHANNEL_ID=1143239900255240236
       macOS / Linux:
         export DISCORD_BOT_TOKEN="your_bot_token_here"
         export DISCORD_VOICE_CHANNEL_ID="1143239900255240236"
  3. Run the bot:
       python duskmander_bot.py
"""

import os
import random
from pathlib import Path
from typing import Optional

import discord
from discord.ext import commands, tasks

# Folder containing your custom sound clips (resolved relative to this script).
SOUNDS_DIR = Path(__file__).resolve().parent / "sounds"
AUDIO_EXTENSIONS = {".wav", ".mp3", ".ogg", ".m4a"}

# Chance (0.0 to 1.0) that the bot plays a random clip each minute.
# Set to 1.0 to play every single minute without skipping.
RANDOM_MINUTE_CHANCE = 0.5

# Voice channel ID to auto-join when the bot starts.
RAW_VOICE_CHANNEL_ID = os.environ.get("DISCORD_VOICE_CHANNEL_ID", "").strip()
TARGET_VOICE_CHANNEL_ID = (
    int(RAW_VOICE_CHANNEL_ID) if RAW_VOICE_CHANNEL_ID.isdigit() else None
)

intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True

bot = commands.Bot(command_prefix="!", intents=intents)

_last_clip: Optional[Path] = None


def pick_sound_clip() -> Optional[Path]:
    global _last_clip
    if not SOUNDS_DIR.is_dir():
        return None

    clips = [p for p in SOUNDS_DIR.iterdir() if p.suffix.lower() in AUDIO_EXTENSIONS]
    if not clips:
        return None

    # Avoid playing the exact same clip twice in a row when multiple exist.
    if len(clips) > 1 and _last_clip in clips:
        choices = [p for p in clips if p != _last_clip]
    else:
        choices = clips

    chosen = random.choice(choices)
    _last_clip = chosen
    return chosen


def play_clip(voice_client: discord.VoiceClient) -> Optional[Path]:
    if not voice_client.is_connected() or voice_client.is_playing():
        return None

    clip = pick_sound_clip()
    if clip is None:
        print(
            f"No audio clips found in {SOUNDS_DIR}. "
            "Put your .wav/.mp3 files in that folder."
        )
        return None

    def after_playing(error: Optional[Exception]) -> None:
        if error:
            print(f"Voice playback error: {error}")

    source = discord.FFmpegPCMAudio(str(clip))
    voice_client.play(source, after=after_playing)
    print(f"Playing {clip.name} in {voice_client.channel}")
    return clip


async def auto_join_voice_channel() -> None:
    if TARGET_VOICE_CHANNEL_ID is None:
        return

    channel = bot.get_channel(TARGET_VOICE_CHANNEL_ID)
    if channel is None:
        try:
            channel = await bot.fetch_channel(TARGET_VOICE_CHANNEL_ID)
        except (discord.NotFound, discord.Forbidden, discord.HTTPException) as exc:
            print(f"Could not fetch voice channel {TARGET_VOICE_CHANNEL_ID}: {exc}")
            return

    if not isinstance(channel, discord.VoiceChannel):
        print(f"Channel {TARGET_VOICE_CHANNEL_ID} is not a voice channel.")
        return

    existing = discord.utils.get(bot.voice_clients, guild=channel.guild)
    if existing and existing.is_connected():
        if existing.channel.id != channel.id:
            await existing.move_to(channel)
        return

    try:
        await channel.connect()
        print(f"Joined voice channel: {channel.name} ({channel.id})")
    except Exception as exc:
        print(f"Could not join voice channel {channel.id}: {exc}")


@tasks.loop(minutes=1)
async def random_sound_loop() -> None:
    if random.random() > RANDOM_MINUTE_CHANCE:
        return

    for vc in list(bot.voice_clients):
        if vc.is_connected() and not vc.is_playing():
            try:
                play_clip(vc)
            except Exception as exc:
                print(f"Could not play clip in {vc.channel}: {exc}")


@random_sound_loop.before_loop
async def before_random_sound_loop() -> None:
    await bot.wait_until_ready()


@bot.event
async def on_ready() -> None:
    print(f"Logged in as {bot.user} (ID: {bot.user.id}) [voice-only mode]")

    clips = (
        [p.name for p in SOUNDS_DIR.iterdir() if p.suffix.lower() in AUDIO_EXTENSIONS]
        if SOUNDS_DIR.is_dir()
        else []
    )
    print(f"Loaded {len(clips)} clip(s) from {SOUNDS_DIR}: {clips}")

    await auto_join_voice_channel()

    if not random_sound_loop.is_running():
        random_sound_loop.start()
        print(
            f"Started every-minute random sound loop "
            f"(chance: {int(RANDOM_MINUTE_CHANCE * 100)}%/min)."
        )


# Silent control commands (they never write messages in Discord; status logs to terminal).
@bot.command(name="join")
async def join_command(ctx: commands.Context) -> None:
    if not ctx.author.voice or not ctx.author.voice.channel:
        print("!join ignored: user is not in a voice channel.")
        return

    channel = ctx.author.voice.channel
    if ctx.voice_client and ctx.voice_client.is_connected():
        await ctx.voice_client.move_to(channel)
    else:
        await channel.connect()
    print(f"Joined voice channel: {channel.name}")


@bot.command(name="leave")
async def leave_command(ctx: commands.Context) -> None:
    if ctx.voice_client and ctx.voice_client.is_connected():
        await ctx.voice_client.disconnect()
        print("Left voice channel.")


@bot.command(name="speak")
async def speak_command(ctx: commands.Context) -> None:
    if not ctx.voice_client or not ctx.voice_client.is_connected():
        print("!speak ignored: bot is not in a voice channel.")
        return
    play_clip(ctx.voice_client)


@bot.command(name="pause")
async def pause_command(ctx: commands.Context) -> None:
    if random_sound_loop.is_running():
        random_sound_loop.stop()
        print("Paused every-minute sound loop.")


@bot.command(name="resume")
async def resume_command(ctx: commands.Context) -> None:
    if not random_sound_loop.is_running():
        random_sound_loop.start()
        print("Resumed every-minute sound loop.")


def main() -> None:
    token = os.environ.get("DISCORD_BOT_TOKEN")
    if not token:
        raise SystemExit(
            "Missing DISCORD_BOT_TOKEN environment variable. "
            "Set it with: set DISCORD_BOT_TOKEN=your-token-here"
        )
    bot.run(token)


if __name__ == "__main__":
    main()