TOKEN = None
ACTIVE_GUILD = None
MURDER_ENABLED = True
GRACE_PERIOD = 60
  
import discord
from discord.ext import commands, tasks

import datetime
from asyncio import create_task, sleep
import random
import os

import time

os.chdir(os.path.split(__file__)[0])

if not os.path.exists("casualties"): os.mkdir("casualties")

INTENTS = discord.Intents.all()
INTENTS.message_content = True

bot = commands.Bot(
    command_prefix="!",
    intents=INTENTS
)

NO_MENTIONS = discord.AllowedMentions.none()

async def get_role(name:str, guild:discord.Guild) -> discord.Role:
    role = discord.utils.get(guild.roles, name=name)
    if role is not None: return role
    role = await guild.create_role(
        name=name,
        reason="Auto-created missing role"
    )
    return role

class Roles:
    MEDICATED = "medicated"
    EMERGENCY = "emergency wing"
    MORGUE = "morgue"
    PATIENT = "Patient"
    DOCTOR = "Doctor"
    STAFF = "Hospital Staff"
    FAKE = "Fake role"
    PSYCHE = "psyche ward"
    MEDICAL = "medical surgical ward"
    ALL = [
        MEDICATED, EMERGENCY, MORGUE,
        PATIENT, STAFF, DOCTOR,
        PSYCHE, MEDICAL,
    ]

"""

"""

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} (ID: {bot.user.id})")
    print("------")

    bot.add_view(TeamSelectView())
    if not heartbeat.is_running():
        heartbeat.start()
    if not midnight.is_running():
        create_task(start_midnight())

async def start_midnight():
    guild = bot.get_guild(ACTIVE_GUILD)
    lab_channel = await get_lab_channel(guild)
    await lab_channel.send(f"You all have a grace period of `{GRACE_PERIOD}` seconds.")
    await sleep(GRACE_PERIOD)
    if MURDER_ENABLED == True:
        await lab_channel.send("Grace period's up. Slaughter time.")
    if MURDER_ENABLED == False:
        await lab_channel.send("Grace period's up. Slaughter t- wait, I've been told that I'm not allowed to murder you guys yet.")
    midnight.start()

@bot.event
async def on_message(message: discord.Message):
    if message.author.bot: return
    await message_events(message)
    await bot.process_commands(message)

async def message_events(message: discord.Message):
    create_task(daily_post_handler(message))

"""

"""


async def daily_post_handler(message: discord.Message):
    guild = message.guild
    if ("labs" not in message.channel.name): return
    if (not message.attachments): return
    medicated_role = await get_role(Roles.MEDICATED, guild)
    emergency_role = await get_role(Roles.EMERGENCY, guild)
    roles = message.author.roles.copy()
    if emergency_role in roles:
        roles.remove(emergency_role)
        if medicated_role not in roles: 
            roles.append(medicated_role)

    await message.author.edit(
        roles=roles,
        reason="posted in labs"
    )
    
    sent_message = await message.channel.send(daily_post_done_message(message))
    await sleep(5)
    await sent_message.delete()


def daily_post_done_message(message: discord.Message):
    choices = [
        f"{message.author.mention}, you have been accounted for",
        f"{message.author.mention}, you have taken your meds",
        f"patient {message.author.mention} is all medicated",
        f"{message.author.mention} is safe... for now",
    ]
    return random.choice(choices)


"""
THE CODE BELOW IS RESPONSIBLE FOR NEW DAYS AND MIDNIGHT CUTS
"""

async def get_lab_channel(guild:discord.Guild) -> discord.TextChannel:
    for channel in guild.text_channels:
        if "lab" in channel.name:
            return channel
    return

@bot.command()
@commands.has_any_role("Doctor")
async def start_new_day(ctx: commands.Context):
    """Morgues all emergency patients, then sets everyone to emergency wing."""
    print("STARTING THE NEW DAY TASK")
    create_task(new_day_task(ctx))


def minutes_until_midnight():
    now = datetime.datetime.now()
    midnight = datetime.datetime(now.year, now.month, now.day) + datetime.timedelta(days=1)
    
    time_remaining = midnight - now
    
    return int(time_remaining.total_seconds() / 60)

@tasks.loop(minutes=1)
async def midnight():
    guild = bot.get_guild(ACTIVE_GUILD)
    minutes = minutes_until_midnight()
    today_str = datetime.date.today().isoformat()
    print(f"it is {today_str}\n{minutes} minutes until midnight")
    files = os.listdir("casualties")
    if f"{today_str}.txt" in files: return
    if MURDER_ENABLED == False: return
    channel = guild.text_channels[0]
    lab_channel = await get_lab_channel(guild)
    if lab_channel is None:
        await channel.send("WHY ISN'T THERE A LAB CHANNEL??!?!?")
        return
    emergency_role = await get_role(Roles.EMERGENCY, guild)
    victims = [
        f"{member.id} | {member.display_name}\n"
        for member in guild.members
        if member.bot == False
        if emergency_role in member.roles
    ]
    with open(f"casualties/{today_str}.txt", "w", encoding="utf-8") as file:
        file.writelines(victims)
    sent_message = await channel.send(f"`A NEW DAY HAS BEEN DETECTED`\n\nLOCKING {lab_channel.mention}")
    everyone_role = guild.default_role
    await lock(everyone_role, lab_channel)
    await new_day_task(guild)


async def lock(role:discord.Role, channel:discord.TextChannel):
    await channel.set_permissions(role, send_messages=False)
    await channel.send("This channel is now locked.")

async def unlock(role:discord.Role, channel:discord.TextChannel):
    await channel.set_permissions(role, send_messages=None)
    await channel.send("This channel is now unlocked.")

@bot.command()
@commands.has_any_role("Doctor")
async def toggle_murder(ctx:commands.Context):
    "Solves daylight-savings issues"
    globals()["MURDER_ENABLED"] = not MURDER_ENABLED
    await ctx.send(f"Murder enabled: `{MURDER_ENABLED}`")

@midnight.before_loop
async def before_midnight():
    await bot.wait_until_ready()

async def new_day_task(ctx:commands.Context):
    print("NEW DAY TASK STARTED")
    task = await NewDayTask().task(ctx)

class NewDayTask:
    def __init__(self):
        self.members:list[discord.Member]

    async def new_day_roles(self, member:discord.Member):
        guild = member.guild
        roles = member.roles.copy()
        medicated_role = await get_role(Roles.MEDICATED, guild)
        emergency_role = await get_role(Roles.EMERGENCY, guild)
        morgue_role = await get_role(Roles.MORGUE, guild)
        if emergency_role in roles:
            roles.remove(emergency_role)
            roles.append(morgue_role)
        if medicated_role in roles:
            roles.remove(medicated_role)
            roles.append(emergency_role)
        print(member, roles)
        return roles

    async def task(self, guild:discord.Guild):
        self.members = [
            member
            for member in guild.members
            if (member.bot == False)
        ]
        member_roles = {
            member:await self.new_day_roles(member)
            for member in self.members
        }
        
        await self.update_member_roles(member_roles)
        channel = guild.text_channels[0]
        emergency_role = await get_role(Roles.EMERGENCY, guild)
        morgue_role = await get_role(Roles.MORGUE, guild)
        
        await channel.send(
            f"A new day has begun. The morning med pass begins. The doctors are starting their morning rounds.\n\nAll patients have been moved to the {emergency_role.mention}.\n\nThose who have not taken their meds have passed away and have been moved to the {morgue_role.mention}.",
            allowed_mentions=NO_MENTIONS,                   
        )
        everyone_role = guild.default_role
        lab_channel = await get_lab_channel(guild)
        await sleep(60)
        await unlock(everyone_role, lab_channel)

    async def update_member_roles(
        self, 
        member_roles:dict[discord.Member,list[discord.Role]]
    ):
        for member, new_roles in member_roles.items():
            await member.edit(
                roles=new_roles,
                reason="daily role update"
            )

async def send_unmedicated_to_morgue(ctx: commands.Context):
    guild = ctx.guild
    medicated_role = discord.utils.get(guild.roles, name="medicated")
    emergency_role = discord.utils.get(guild.roles, name="emergency wing")
    morgue_role = discord.utils.get(guild.roles, name="morgue")
    print(emergency_role)
    for member in guild.members:
        if member.bot: continue
        
        if emergency_role in member.roles:
            await member.remove_roles(
                emergency_role,
                reason="patient died"
            )
            await member.add_roles(
                morgue_role,
                reason="patient died"
            )

async def set_all_to_emergency_wing(ctx: commands.Context):
    guild = ctx.guild
    medicated_role = discord.utils.get(guild.roles, name="medicated")
    emergency_role = discord.utils.get(guild.roles, name="emergency wing")
    print(emergency_role)
    for member in guild.members:
        if member.bot: continue
        print(member.display_name)
        await member.add_roles(
            emergency_role,
            reason="day reset"
        )
        await member.remove_roles(
            medicated_role,
            reason="day reset"
        )
        print(member.roles)

"""
THE CODE ABOVE IS RESPONSIBLE FOR DAY RESETS
"""

@bot.command()
@commands.has_any_role("Doctor")
async def give_fake_role(ctx: commands.Context):
    "(debug) gives the user a role that does not exist"
    fake_role = await get_role(Roles.FAKE, ctx.guild)
    roles = ctx.author.roles.copy()
    if fake_role not in roles: roles.append(fake_role)
    await ctx.author.edit(roles=roles)

@bot.command()
async def roles(ctx: commands.Context):
    "Displays a bunch of roles"
    guild = ctx.guild
    all_roles = [
        (await get_role(name, guild)).mention
        for name in Roles.ALL
    ]
    content = "\n".join(all_roles)
    await ctx.send(content, allowed_mentions=NO_MENTIONS)
    

@bot.command()
@commands.has_any_role("Doctor")
async def medicate_all(ctx: commands.Context):
    "Sets all users to medicated and clears all emergency and morgue states."
    create_task(medicate_all_task(ctx))

async def medicate_all_task(ctx:commands.Context):
    guild = ctx.guild
    medicated_role = await get_role(Roles.MEDICATED, guild)
    emergency_role = await get_role(Roles.EMERGENCY, guild)
    morgue_role = await get_role(Roles.MORGUE, guild)
    await ctx.send("medicating everyone")
    print("medicating all")
    for member in guild.members:
        if member.bot: continue
        print(f"medicating {member}")
        roles = member.roles.copy()
        if emergency_role in roles: roles.remove(emergency_role)
        if morgue_role in roles: roles.remove(morgue_role)
        if medicated_role not in roles: roles.append(medicated_role)
        await member.edit(
            roles=roles,
            reason="mass medication",
        )

@tasks.loop(seconds=10)
async def heartbeat():
    now = datetime.datetime.now().strftime("%H:%M:%S")
    print(f"[Heartbeat] Bot alive at {now}")

@heartbeat.before_loop
async def before_heartbeat():
    await bot.wait_until_ready()

"""
PANELS AND VIEWS AND SHI BELOW
"""


class TeamSelectView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="🔴 Take the red pill 🔴",
        style=discord.ButtonStyle.blurple,
        custom_id="team:red"
    )
    async def red(
        self, 
        interaction:discord.Interaction, 
        button:discord.ui.Button
    ):
        await self.click_button(
            interaction, button
        )

    @discord.ui.button(
        label="🔵 Take the blue pill 🔵",
        style=discord.ButtonStyle.blurple,
        custom_id="team:blue"
    )
    async def blue(
        self, 
        interaction:discord.Interaction, 
        button:discord.ui.Button
    ):
        await self.click_button(
            interaction, button
        )

    async def click_button(
        self,
        interaction:discord.Interaction,
        button:discord.ui.Button      
    ):
        
        roles = interaction.user.roles.copy()
        guild = interaction.guild
        red_role = await get_role(Roles.PSYCHE, guild)
        blue_role = await get_role(Roles.MEDICAL, guild)
        chosen_role:discord.Role = {
            "team:blue":blue_role,
            "team:red":red_role,
        }[button.custom_id]
        choice_was_already_made = False
        if red_role in roles: choice_was_already_made = True
        if blue_role in roles: choice_was_already_made = True
        if choice_was_already_made:
            await self.choice_already_made(interaction) 
            return
        roles.append(chosen_role)
        await interaction.response.send_message(
            "Your choice has been made.",
            ephemeral=True
        )
        await interaction.user.edit(
            roles=roles
        )

    async def choice_already_made(self, interaction):
        await interaction.response.send_message(
            "You already made a choice.",
            ephemeral=True
        )

@bot.command()
@commands.has_permissions(administrator=True)
async def setup_teams(ctx):
    embed = discord.Embed(
        title="Choose Your Fate",
        description="Click a button below to decide your fate..",
        color=discord.Color.blurple()
    )

    await ctx.send(
        embed=embed,
        view=TeamSelectView()
    )

"""
PANELS ABOVE
"""

bot.run(TOKEN)

