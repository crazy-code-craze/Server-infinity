import os
import asyncio
import calendar
import threading
from datetime import date, datetime
from zoneinfo import ZoneInfo

import discord
from discord import app_commands
from discord.ext import commands, tasks
from flask import Flask

from database import database


# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

BIRTHDAY_TIMEZONE = ZoneInfo("America/Chicago")

try:
    BIRTHDAY_CHANNEL_ID = int(
        os.getenv("BIRTHDAY_CHANNEL_ID", "0") or "0"
    )
except ValueError as error:
    raise RuntimeError(
        "BIRTHDAY_CHANNEL_ID must be a numeric Discord channel ID."
    ) from error


# --------------------------------------------------
# FLASK HEALTH SERVER
# --------------------------------------------------

app = Flask(__name__)


@app.route("/")
def home():
    return "server-infinity is alive!"


def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)


# --------------------------------------------------
# DISCORD BOT
# --------------------------------------------------

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)


# --------------------------------------------------
# AUTOMATIC BIRTHDAY ANNOUNCEMENTS
# --------------------------------------------------

@tasks.loop(minutes=15)
async def birthday_announcements():
    if not BIRTHDAY_CHANNEL_ID:
        return

    now = datetime.now(BIRTHDAY_TIMEZONE)

    # In non-leap years, celebrate February 29 birthdays on February 28.
    include_feb29 = (
        now.month == 2
        and now.day == 28
        and not calendar.isleap(now.year)
    )

    try:
        birthdays = await database.get_birthdays_for_day(
            now.month,
            now.day,
            now.year,
            include_feb29=include_feb29,
        )
    except Exception as error:
        print(f"Birthday database check failed: {error}")
        return

    for birthday in birthdays:
        server_id = birthday["server_id"]
        user_id = birthday["user_id"]

        guild = bot.get_guild(server_id)
        if guild is None:
            continue

        channel = guild.get_channel(BIRTHDAY_CHANNEL_ID)

        if channel is None:
            try:
                channel = await guild.fetch_channel(BIRTHDAY_CHANNEL_ID)
            except discord.NotFound:
                print(
                    f"Birthday channel {BIRTHDAY_CHANNEL_ID} "
                    f"was not found in server {server_id}."
                )
                continue
            except discord.Forbidden:
                print(
                    f"Server-Infinity cannot access birthday channel "
                    f"{BIRTHDAY_CHANNEL_ID} in server {server_id}."
                )
                continue
            except discord.HTTPException as error:
                print(f"Could not fetch birthday channel: {error}")
                continue

        if not isinstance(channel, discord.TextChannel):
            print(
                f"Birthday channel {BIRTHDAY_CHANNEL_ID} "
                "is not a regular text channel."
            )
            continue

        if channel.guild.id != server_id:
            continue

        try:
            await channel.send(
                f"🎉🎂 **HAPPY BIRTHDAY!** 🎂🎉\n\n"
                f"Everyone wish <@{user_id}> a very happy birthday!\n\n"
                "We hope you have an amazing day filled with "
                "fun, games, and great memories! 🎈🎁",
                allowed_mentions=discord.AllowedMentions(
                    users=True,
                    roles=False,
                    everyone=False,
                ),
            )
        except discord.Forbidden:
            print(
                f"Missing permission to post in birthday channel "
                f"{BIRTHDAY_CHANNEL_ID}."
            )
            continue
        except discord.HTTPException as error:
            print(f"Birthday announcement failed: {error}")
            continue

        try:
            await database.mark_birthday_announced(
                server_id,
                user_id,
                now.year,
            )
            print(
                f"Announced birthday for user {user_id} "
                f"in server {server_id}."
            )
        except Exception as error:
            print(
                f"Birthday was posted for user {user_id}, but the "
                f"announcement could not be recorded in Neon: {error}"
            )


@birthday_announcements.before_loop
async def before_birthday_announcements():
    await bot.wait_until_ready()


# --------------------------------------------------
# BOT STARTUP AND SLASH COMMAND SYNC
# --------------------------------------------------

@bot.event
async def on_ready():
    await database.connect()
    await database.ensure_birthday_table()

    print("Neon database connected!")
    print(f"Logged in as {bot.user}")

    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash command(s).")
    except Exception as error:
        print(f"Slash command sync failed: {error}")

    if BIRTHDAY_CHANNEL_ID:
        print(f"Birthday announcements channel: {BIRTHDAY_CHANNEL_ID}")
    else:
        print(
            "BIRTHDAY_CHANNEL_ID is not set. "
            "Birthday announcements are disabled until it is configured."
        )

    if not birthday_announcements.is_running():
        birthday_announcements.start()
        print("Birthday announcement checker started.")


# --------------------------------------------------
# WELCOME MESSAGE
# --------------------------------------------------

@bot.event
async def on_member_join(member):
    channel = member.guild.system_channel

    if channel is not None:
        try:
            await asyncio.sleep(5)

            await channel.send(
                f"Welcome {member.mention}! We are beyond and most sincerely thrilled to have you join us today!! Grab a cozy spot, get comfortable, and make yourself completely at home!!! we hope you can enjoy our server and will check it often!\n"
                "📌 Quick start tips:\n"
                "     ○ ⚠️⚠️⚠️ YOU WILL HAVE TO WAIT UNTILL YOU HAVE BEEN GIVEN THE MEMBER ROLE TO SEE ALL CHANNALS\n"
                "     ○ remember to check out #rules and #info channals\n"
                "     ○ any finicky permissions, plz report to #questions-comments-concerns-or-suggestions\n"
                "     ○ chat about anything in #off-topic!\n"
                "     ○ any random conversation about games can be done in #general\n"
                "     ○ #games-launching is for launching discords activities!\n"
                "     ○ the lounge is for hanging out. you can chat about anything and stream anything!!\n"
                "     ○ I recomend muting #giff-spam"
            )
        except Exception as error:
            print(f"Could not send welcome message: {error}")


# --------------------------------------------------
# HELP COMMAND
# --------------------------------------------------

@bot.tree.command(
    name="help",
    description="tells you how to use bot!"
)
async def help_command(interaction: discord.Interaction):
    await interaction.response.send_message(
        f"How to use this bot, {interaction.user.name}!\n"
        "○ no info yet."
    )


# --------------------------------------------------
# BIRTHDAY COMMAND
# --------------------------------------------------

@bot.tree.command(
    name="set-birthday",
    description="Set your birthday so Server-Infinity can celebrate it!"
)
@app_commands.describe(
    month="Your birth month (1-12)",
    day="Your birth day (1-31)",
)
async def birthday_command(
    interaction: discord.Interaction,
    month: app_commands.Range[int, 1, 12],
    day: app_commands.Range[int, 1, 31],
):
    if interaction.guild_id is None:
        await interaction.response.send_message(
            "You can only set your birthday inside a server.",
            ephemeral=True,
        )
        return

    # The year 2000 is a leap year, allowing February 29.
    try:
        date(2000, month, day)
    except ValueError:
        await interaction.response.send_message(
            "That is not a valid birthday date. Please try again.",
            ephemeral=True,
        )
        return

    try:
        await database.save_birthday(
            interaction.guild_id,
            interaction.user.id,
            month,
            day,
        )

        leap_note = (
            "\nFebruary 29 birthdays are celebrated on February 28 "
            "in non-leap years."
            if month == 2 and day == 29
            else ""
        )

        await interaction.response.send_message(
            f"🎂 Your birthday has been saved as **{month}/{day}**!\n"
            "Server-Infinity will celebrate with you on your birthday! 🎉"
            f"{leap_note}",
            ephemeral=True,
        )
    except Exception as error:
        print(f"Could not save birthday: {error}")

        if not interaction.response.is_done():
            await interaction.response.send_message(
                "Sorry! I couldn't save your birthday. Please try again later.",
                ephemeral=True,
            )


# --------------------------------------------------
# START FLASK AND DISCORD
# --------------------------------------------------

flask_thread = threading.Thread(target=run_flask, daemon=True)
flask_thread.start()

bot.run(os.getenv("DISCORD_TOKEN"))
