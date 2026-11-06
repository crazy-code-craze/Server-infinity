import os
import discord
from discord.ext import commands
from flask import Flask
from threading import Thread

app = Flask('')

@app.route('/')
def home():
    return "Bloxen is online!"

def run():
    # Bind explicitly to 0.0.0.0 and port 10000
    app.run(host='0.0.0.0', port=10000)

def keep_alive():
    t = Thread(target=run)
    t.start()

intents = discord.Intents.all()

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


@bot.event
async def on_member_join(member):
    channel = member.guild.system_channel
    if channel is not None:
        await channel.send(f"Welcome {member.mention}! we are so glad that you joined our server!!!")


  # Example prefix command (!)
#@bot.command(name="ping")
#async def ping(ctx):
    #await ctx.send("Pong!")

  # Example slash command (/)
#@bot.tree.command(name="hello", description="Says hello to you!")
#async def hello(interaction: discord.Interaction):
#    await interaction.response.send_message(f"Hello, {interaction.user.name}!")
