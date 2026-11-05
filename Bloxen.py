import os
import discord
from discord.ext import commands

intents = discord.Intents.default()
intents.message_content = True

# Initialize as a Bot so you can use prefixes and slash command trees
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    
    # Optional: Sync slash commands globally so '/' commands show up in Discord
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash command(s)")
    except Exception as e:
        print(e)

  # Example prefix command (!)
#@bot.command(name="ping")
#async def ping(ctx):
    #await ctx.send("Pong!")

  # Example slash command (/)
#@bot.tree.command(name="hello", description="Says hello to you!")
#async def hello(interaction: discord.Interaction):
#    await interaction.response.send_message(f"Hello, {interaction.user.name}!")

# This uses bot.run safely with your environment variable
bot.run(os.getenv("DISCORD_TOKEN"))
# wakeo was here!!
