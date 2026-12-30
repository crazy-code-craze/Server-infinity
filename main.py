import os
import discord
from discord.ext import commands
import threading
from flask import Flask
import asyncio
from database import database

app = Flask(__name__)

@app.route('/')
def home():
    return "server-infinity is alive!"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

intents = discord.Intents.all()

# Initialize as a Bot so you can use prefixes and slash command trees
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    await database.connect()
    print("Neon database connected!")
    print(f"Logged in as {bot.user}")
    
    # Optional: Sync slash commands globally so '/' commands show up in Discord
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash command(s)")
    except Exception as e:
        print(e)


@bot.event
async def on_member_join(member):
    channel = member.guild.system_channel
    if channel is not None:
        try:
            await asyncio.sleep(2)
            await channel.send(f"Welcome {member.mention}! We are beyond and most sincerely thrilled to have you join us today!! Grab a cozy spot, get comfortable, and make yourself completely at home!!! we hope you can enjoy our server and will check it often!\n"
                              "📌 Quick start tips:\n"
                              "     ○ remember to check out #rules and #info channals\n"
                              "     ○ any finicky permissions, plz report to #questions-comments-concerns-or-suggestions"
                              "     ○ chat about anything in #off-topic!\n"
                              "     ○ any random conversation about games can be done in #general\n"
                              "     ○ #games-launching is for launching discords activities!\n"
                              "     ○ the lounge is for hanging out. you can chat about anything and stream anything!!"
                              )
        except Exception as e:
            print(f"Could not send welcome message: {e}")

  # Example prefix command (!)
#@bot.command(name="ping")
#async def ping(ctx):
    #await ctx.send("Pong!")

  # Example slash command (/)
@bot.tree.command(name="help", description="tells you how to use bot!")
async def help_command(interaction: discord.Interaction):
    await interaction.response.send_message(
        f"How to use this bot, {interaction.user.name}!\n"
        "○ no info yet. \n"
        "○ no info yet"

    )


# @bot.tree.command(name="wipe", description="deletes a chosen number of messages")
# async def delete_messages(interaction: discord.Interaction, amount: int):
#     if amount > 100:
#         await interaction.response.send_message("You can only delete up to 100 messages at a time.", ephemeral=True)
#         return
    
#     await interaction.response.defer(ephemeral=True)

#     try:
       
#         deleted = await interaction.channel.purge(limit=amount)
      
#         await interaction.followup.send(f"Successfully deleted {len(deleted)} messages.")
#     except discord.Forbidden:
       
#         await interaction.followup.send("I cannot delete messages here. Please make sure my bot role has 'Manage Messages' enabled!")
#     except Exception as e:
#         await interaction.followup.send(f"An error occurred: {e}")


flask_thread = threading.Thread(target=run_flask, daemon=True)
flask_thread.start()

bot.run(os.getenv("DISCORD_TOKEN"))
