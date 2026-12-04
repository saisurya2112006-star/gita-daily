
import os
import json
import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

import discord

IST = ZoneInfo("Asia/Kolkata")

DATA_FILE = "gita.json"
PROGRESS_FILE = "progress.json"


def load_progress():
    with open(PROGRESS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_progress(progress):
    temporary_file = PROGRESS_FILE + ".tmp"

    with open(temporary_file, "w", encoding="utf-8") as file:
        json.dump(progress, file, indent=2)

    os.replace(temporary_file, PROGRESS_FILE)


def split_text(text, limit=3900):
    text = text.strip()
    if not text:
        return []

    chunks = []

    while len(text) > limit:
        split_at = text.rfind(" ", 0, limit)

        if split_at == -1:
            split_at = limit

        chunks.append(text[:split_at])
        text = text[split_at:].strip()

    if text:
        chunks.append(text)

    return chunks


async def main():
    token = os.environ["DISCORD_TOKEN"]
    channel_id = int(os.environ["CHANNEL_ID"])

    with open(DATA_FILE, "r", encoding="utf-8") as file:
        verses = json.load(file)

    if len(verses) != 700:
        raise ValueError(
            f"Expected 700 verses, found {len(verses)}. "
            "Please check gita.json."
        )

    progress = load_progress()
    index = progress.get("next_index", 0)
    cycle = progress.get("cycle", 1)

    if not 0 <= index < len(verses):
        raise ValueError("Invalid next_index in progress.json")

    today = datetime.now(IST).date().isoformat()

    if progress.get("last_posted") == today:
        print("Today's verse has already been posted. Skipping.")
        return

    verse = verses[index]

    intents = discord.Intents.none()
    client = discord.Client(intents=intents)

    async with client:
        await client.login(token)

        channel = await client.fetch_channel(channel_id)

        chapter = verse["chapter"]
        number = verse["verse"]

        embed = discord.Embed(
            title=f"📖 Bhagavad Gita — {chapter}.{number}",
            color=discord.Color.gold()
        )

        embed.add_field(
            name="🕉️ Sanskrit",
            value=verse["sanskrit"][:1024] or "Not available",
            inline=False
        )

        embed.add_field(
            name="🔤 Transliteration",
            value=verse["transliteration"][:1024] or "Not available",
            inline=False
        )

        embed.add_field(
            name="🌼 English Meaning",
            value=verse["english"][:1024] or "Not available",
            inline=False
        )

        embed.set_footer(
            text=f"Gita Daily • Cycle {cycle} • Sriman Narayana"
        )

        await channel.send(embed=embed)

        commentary = verse.get("ramanuja_commentary", "").strip()

        if commentary:
            chunks = split_text(commentary)

            for part_number, chunk in enumerate(chunks, start=1):
                comment_embed = discord.Embed(
                    title=(
                        "📜 Sri Ramanujacharya's Commentary"
                        if part_number == 1
                        else "📜 Commentary (continued)"
                    ),
                    description=chunk,
                    color=discord.Color.blue()
                )

                await channel.send(embed=comment_embed)

        # Advance only after all messages have been sent.
        next_index = index + 1

        if next_index >= len(verses):
            next_index = 0
            cycle += 1

        progress["next_index"] = next_index
        progress["cycle"] = cycle
        progress["last_posted"] = today

        save_progress(progress)

        print(
            f"Successfully posted {chapter}.{number}. "
            f"Next index: {next_index}, Cycle: {cycle}"
        )

        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
