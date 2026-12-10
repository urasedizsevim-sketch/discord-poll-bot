import json
import logging
import uuid
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands

# =====================================================================
#  SETUP - EDIT ONLY THE VALUES BELOW
#  1. Paste your bot token into DISCORD_TOKEN
#  2. Paste your Discord server (guild) ID into GUILD_ID
#  Then run:  py bot.py
# =====================================================================
DISCORD_TOKEN = "PASTE_YOUR_BOT_TOKEN_HERE"
GUILD_ID = 0  # Your server ID. Use 0 to sync slash commands globally.

POLL_COLOR = 0x5865F2
# =====================================================================


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("poll-bot")

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "polls.json"


def load_polls() -> dict:
    if not DATA_FILE.exists():
        return {}
    try:
        with open(DATA_FILE, encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError) as exc:
        log.error("Could not read polls.json: %s", exc)
        return {}


def save_polls(polls: dict) -> None:
    tmp = DATA_FILE.with_suffix(".tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(polls, handle, ensure_ascii=False, indent=2)
        tmp.replace(DATA_FILE)
    except OSError as exc:
        log.error("Could not write polls.json: %s", exc)


def build_poll_embed(poll: dict) -> discord.Embed:
    total = sum(len(votes) for votes in poll["votes"])
    lines = []
    for index, option in enumerate(poll["options"]):
        count = len(poll["votes"][index])
        percent = (count / total * 100) if total else 0
        filled = round(percent / 10)
        bar = "█" * filled + "░" * (10 - filled)
        lines.append(f"**{index + 1}. {option}**\n`{bar}` {count} votes - {percent:.0f}%")

    embed = discord.Embed(
        title=f"Poll: {poll['question']}",
        description="\n\n".join(lines),
        color=POLL_COLOR,
    )
    status = "Poll closed." if poll.get("ended") else "Click the buttons below to vote."
    embed.set_footer(text=f"{status} Total {total} votes.")
    return embed


class VoteButton(discord.ui.Button):
    def __init__(self, bot: "PollBot", poll_id: str, index: int, label: str):
        super().__init__(
            label=label[:80] or f"Option {index + 1}",
            style=discord.ButtonStyle.primary,
            custom_id=f"poll:{poll_id}:vote:{index}",
        )
        self.bot = bot
        self.poll_id = poll_id
        self.index = index

    async def callback(self, interaction: discord.Interaction):
        await self.bot.handle_vote(interaction, self.poll_id, self.index)


class ResultsButton(discord.ui.Button):
    def __init__(self, bot: "PollBot", poll_id: str):
        super().__init__(
            label="Show Results",
            style=discord.ButtonStyle.secondary,
            custom_id=f"poll:{poll_id}:results",
        )
        self.bot = bot
        self.poll_id = poll_id

    async def callback(self, interaction: discord.Interaction):
        await self.bot.handle_results(interaction, self.poll_id)


class EndButton(discord.ui.Button):
    def __init__(self, bot: "PollBot", poll_id: str):
        super().__init__(
            label="End Poll",
            style=discord.ButtonStyle.danger,
            custom_id=f"poll:{poll_id}:end",
        )
        self.bot = bot
        self.poll_id = poll_id

    async def callback(self, interaction: discord.Interaction):
        await self.bot.handle_end(interaction, self.poll_id)


class PollView(discord.ui.View):
    def __init__(self, bot: "PollBot", poll_id: str):
        super().__init__(timeout=None)
        self.bot = bot
        self.poll_id = poll_id
        poll = bot.polls.get(poll_id)
        if poll is None:
            return

        ended = poll.get("ended", False)
        for index, option in enumerate(poll["options"]):
            self.add_item(VoteButton(bot, poll_id, index, option))
        self.add_item(ResultsButton(bot, poll_id))
        self.add_item(EndButton(bot, poll_id))

        if ended:
            for child in self.children:
                child.disabled = True


class PollBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(command_prefix="!", intents=intents)
        self.polls = load_polls()
        self.views: dict[str, PollView] = {}

    async def setup_hook(self):
        for poll_id, poll in self.polls.items():
            if not poll.get("ended"):
                self.add_view(self.view_for(poll_id))
        log.info("Loaded %s active poll(s).", len(self.views))

        if GUILD_ID:
            guild = discord.Object(id=GUILD_ID)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
            log.info("Slash commands synced to guild %s.", GUILD_ID)
        else:
            await self.tree.sync()
            log.info("Slash commands synced globally.")

    async def on_ready(self):
        log.info("Logged in as %s (%s).", self.user, self.user.id)
        log.info("Active in %s guild(s).", len(self.guilds))

    def view_for(self, poll_id: str) -> PollView:
        view = self.views.get(poll_id)
        if view is None:
            view = PollView(self, poll_id)
            self.views[poll_id] = view
        return view

    async def handle_vote(self, interaction: discord.Interaction, poll_id: str, index: int):
        poll = self.polls.get(poll_id)
        if poll is None:
            await interaction.response.send_message("This poll no longer exists.", ephemeral=True)
            return
        if poll.get("ended"):
            await interaction.response.send_message("This poll is closed, you can't vote.", ephemeral=True)
            return

        user_id = interaction.user.id
        votes = poll["votes"]

        if user_id in votes[index]:
            votes[index].remove(user_id)
            message = "Your vote has been removed."
        else:
            for option_votes in votes:
                if user_id in option_votes:
                    option_votes.remove(user_id)
            votes[index].append(user_id)
            message = f"Vote registered: {poll['options'][index]}"

        save_polls(self.polls)
        await interaction.response.send_message(message, ephemeral=True)
        await interaction.message.edit(embed=build_poll_embed(poll), view=self.view_for(poll_id))

    async def handle_results(self, interaction: discord.Interaction, poll_id: str):
        poll = self.polls.get(poll_id)
        if poll is None:
            await interaction.response.send_message("This poll no longer exists.", ephemeral=True)
            return
        await interaction.response.send_message(embed=build_poll_embed(poll), ephemeral=True)

    async def handle_end(self, interaction: discord.Interaction, poll_id: str):
        poll = self.polls.get(poll_id)
        if poll is None:
            await interaction.response.send_message("This poll no longer exists.", ephemeral=True)
            return
        if poll.get("ended"):
            await interaction.response.send_message("This poll is already closed.", ephemeral=True)
            return

        is_owner = interaction.user.id == poll["author_id"]
        can_manage = (
            isinstance(interaction.user, discord.Member)
            and interaction.user.guild_permissions.manage_guild
        )
        if not (is_owner or can_manage):
            await interaction.response.send_message(
                "Only the poll author or server managers can end this poll.",
                ephemeral=True,
            )
            return

        poll["ended"] = True
        save_polls(self.polls)

        view = self.view_for(poll_id)
        for child in view.children:
            child.disabled = True

        await interaction.response.send_message("Poll closed.", ephemeral=True)
        await interaction.message.edit(embed=build_poll_embed(poll), view=view)


bot = PollBot()


@bot.tree.command(name="poll", description="Creates a new poll.")
@app_commands.describe(
    question="Poll question",
    option1="Option 1",
    option2="Option 2",
    option3="(Optional) Option 3",
    option4="(Optional) Option 4",
    option5="(Optional) Option 5",
)
async def poll_create(
    interaction: discord.Interaction,
    question: str,
    option1: str,
    option2: str,
    option3: str = None,
    option4: str = None,
    option5: str = None,
):
    raw_options = [option1, option2, option3, option4, option5]
    options = [option.strip() for option in raw_options if option and option.strip()]

    if len(options) < 2:
        await interaction.response.send_message("You need at least 2 options.", ephemeral=True)
        return
    if len(question.strip()) > 250:
        await interaction.response.send_message("The question can be at most 250 characters.", ephemeral=True)
        return
    if any(len(option) > 80 for option in options):
        await interaction.response.send_message("Options can be at most 80 characters.", ephemeral=True)
        return

    poll_id = uuid.uuid4().hex[:12]
    poll = {
        "id": poll_id,
        "question": question.strip(),
        "options": options,
        "votes": [[] for _ in options],
        "author_id": interaction.user.id,
        "guild_id": interaction.guild_id,
        "channel_id": interaction.channel_id,
        "message_id": None,
        "ended": False,
    }
    bot.polls[poll_id] = poll

    await interaction.response.send_message(
        embed=build_poll_embed(poll),
        view=bot.view_for(poll_id),
    )

    message = await interaction.original_response()
    poll["message_id"] = message.id
    poll["channel_id"] = message.channel.id
    save_polls(bot.polls)
    log.info("New poll created: %s (%s)", poll["question"], poll_id)


def main():
    token = DISCORD_TOKEN.strip()
    if not token or token.count(".") != 2 or len(token) < 50:
        raise SystemExit(
            "No valid bot token is set in this file:\n"
            f"  {Path(__file__).resolve()}\n"
            "Open that exact file and put your bot token in DISCORD_TOKEN at the top."
        )

    bot.run(token, log_handler=None)


if __name__ == "__main__":
    main()
