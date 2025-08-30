import asyncio, time, logging
import discord
from discord import app_commands
from discord.ext import tasks
from gunpost_watcher.logging_setup import setup_logging
from gunpost_watcher.settings import settings
from gunpost_watcher.storage import JsonStore
from gunpost_watcher.watch_manager import check_watch, chunk

setup_logging()
log = logging.getLogger("gunpost_watcher")

intents = discord.Intents.default()
bot = discord.Client(intents=intents)
tree = app_commands.CommandTree(bot)
store = JsonStore(settings.STORE_PATH)

def ad_embed(ad,label=None):
    e=discord.Embed(title=ad.title or "(no title)", url=ad.url, description=f"New ad • {label or ''}", timestamp=discord.utils.utcnow())
    if ad.price: e.add_field(name="Price",value=ad.price,inline=True)
    if ad.location: e.add_field(name="Location",value=ad.location,inline=True)
    if ad.posted: e.add_field(name="Posted",value=ad.posted,inline=True)
    if ad.image: e.set_thumbnail(url=ad.image)
    e.set_footer(text=f"ID: {ad.id}")
    return e

@bot.event
async def on_ready():
    log.info("Logged in as %s", bot.user)
    if settings.GUILD_ID: await tree.sync(guild=discord.Object(id=int(settings.GUILD_ID)))
    else: await tree.sync()
    scheduled.change_interval(seconds=settings.CHECK_INTERVAL_SEC)
    scheduled.start()

@tree.command(description="Add GunPost watch")
async def watch_add(inter,key:str=None,url:str=None,label:str=None):
    await inter.response.defer(ephemeral=True)
    full = url or f"https://www.gunpost.ca/ads?key={key}"
    try: store.add(inter.channel_id,full,label or "")
    except Exception as e: return await inter.followup.send(f"Error: {e}",ephemeral=True)
    await inter.followup.send(f"Added {full}",ephemeral=True)

@tree.command(description="List watches")
async def watch_list(inter):
    ws=store.list(inter.channel_id)
    if not ws: return await inter.response.send_message("None",ephemeral=True)
    out="\n".join(f"{i+1}. {w.label or '(no label)'} → {w.url}" for i,w in enumerate(ws))
    await inter.response.send_message(out,ephemeral=True)

@tree.command(description="Remove watch")
async def watch_remove(inter,index:int):
    try: r=store.remove(inter.channel_id,index)
    except Exception as e: return await inter.response.send_message(f"Error {e}",ephemeral=True)
    await inter.response.send_message(f"Removed {r.url}",ephemeral=True)

@tree.command(description="Force check now")
async def watch_check(inter):
    await inter.response.defer(ephemeral=True)
    posted=await run_checks(inter.channel)
    await inter.followup.send(f"Posted {posted} new ads",ephemeral=True)

async def run_checks(chan):
    ws=store.list(chan.id); tot=0
    for w in ws:
        try:
            ads=await check_watch(w.url,w.seen)
            if not ads: continue
            embeds=[ad_embed(a,w.label) for a in ads]
            for c in chunk(embeds,10): await chan.send(content=f"{len(c)} new ads — {w.label or w.url}",embeds=c)
            store.mark_seen(chan.id,w.url,ads); tot+=len(ads)
        except Exception as e: await chan.send(f"Error {e}")
    return tot

@tasks.loop(seconds=300)
async def scheduled():
    for cid in list(store.data.get("channels",{}).keys()):
        c=bot.get_channel(int(cid))
        if c: await run_checks(c); await asyncio.sleep(2)

def main(): bot.run(settings.DISCORD_TOKEN)
if __name__=="__main__": main()
