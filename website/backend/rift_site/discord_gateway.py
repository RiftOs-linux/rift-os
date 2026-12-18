"""Gateway of the Rift OS application. Role grants use their own worker."""
import asyncio
import logging
import os
import re
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import discord_ai as ai
from . import link_scan
from . import trust_board as tb
from .config import DiscordAIConfig

LOG = logging.getLogger(__name__)
CONTEXT_TTL = timedelta(minutes=15)
MAX_CONVERSATIONS = 512


CLAUDE_MODEL = os.environ.get("RIFT_AI_CLAUDE_MODEL", "claude-haiku-5-5")

RIFT_GUILD = 1570836408745074770

MARK = "\n\nOfficial Rift OS website excerpts:\n"


def system_blocks(system):
    """Fixed rules and facts are cached; the per-question website excerpts are not."""
    fixed, _, excerpts = system.partition(MARK)
    blocks = [{"type": "text", "text": fixed, "cache_control": {"type": "ephemeral"}}]
    if excerpts:
        blocks.append({"type": "text", "text": MARK.strip() + "\n" + excerpts})
    return blocks


def read_credential(name):
    value = (Path(os.environ["CREDENTIALS_DIRECTORY"]) / name).read_text(encoding="utf-8").strip()
    if not value or any(character.isspace() for character in value):
        raise ValueError("Missing or invalid Discord AI credential")
    return value


async def previous_messages(message):
    recent = []
    cutoff = message.created_at - CONTEXT_TTL
    async for previous in message.channel.history(limit=16, before=message):
        if previous.created_at < cutoff:
            break
        if (previous.author.id == message.author.id and previous.content.strip()
                and not previous.webhook_id):
            recent.append(previous.content)
            if len(recent) == 4:
                break
    return recent[::-1]


def reply_context(message, bot_id):
    if message.author.id == bot_id and not message.content and message.embeds:
        return message.embeds[0].description or ""
    return message.content


async def reply_with_embed(message, embed_factory, no_mentions, text):
    words = re.finditer(r"\S+", text)
    for index, word in enumerate(words):
        if index == 500:
            text = text[:word.start()].rstrip()
            break
    # Count UTF-16 units conservatively for Discord's embed description limit.
    description = text.encode("utf-16-le")[:8192].decode("utf-16-le", errors="ignore").rstrip()
    embed = embed_factory(description=description)
    embed.set_footer(text="AI-generated. AI can make mistakes.")
    await message.reply(embed=embed, allowed_mentions=no_mentions, mention_author=False)


async def run():
    import aiohttp
    import discord

    config = DiscordAIConfig.from_env()
    token = read_credential("discord-bot-token")
    try:
        claude_key = read_credential("anthropic-api-key")
        LOG.info("Claude %s enabled, Ollama as fallback", CLAUDE_MODEL)
    except (KeyError, OSError, ValueError):
        claude_key = None
        LOG.warning("No Claude key, Ollama only")

    intents = discord.Intents.none()
    intents.guilds = intents.guild_messages = intents.message_content = True
    no_mentions = discord.AllowedMentions.none()
    client = discord.Client(intents=intents, allowed_mentions=no_mentions, max_messages=None)
    conversations = OrderedDict()
    pending = set()
    model_slot = asyncio.Semaphore(1)
    outage_notified = False

    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=90)) as session:
        async def ask_claude(body):
            messages = body["messages"]
            payload = {
                "model": CLAUDE_MODEL,
                "max_tokens": int(body.get("options", {}).get("num_predict") or 1024),
                "system": system_blocks(messages[0]["content"]) + (
                    [{"type": "text", "text": body["stats"]}] if body.get("stats") else []),
                "messages": [{"role": m["role"], "content": m["content"]} for m in messages[1:]],
            }
            headers = {"x-api-key": claude_key, "anthropic-version": "2023-06-01"}
            async with session.post(
                "https://api.anthropic.com/v1/messages", json=payload, headers=headers,
                timeout=aiohttp.ClientTimeout(total=20), allow_redirects=False,
            ) as response:
                if response.status != 200:
                    raise ValueError(f"Claude HTTP {response.status}")
                data = await response.json()
            usage = data.get("usage", {})
            LOG.info("Claude tokens: in=%s cache_read=%s cache_write=%s out=%s", usage.get("input_tokens"),
                     usage.get("cache_read_input_tokens"), usage.get("cache_creation_input_tokens"), usage.get("output_tokens"))
            text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
            if not text.strip():
                raise ValueError("Claude returned no text")
            return {"message": {"content": text}, "done": True}

        stats_cache = {"at": 0.0, "text": ""}

        async def live_stats():
            now = asyncio.get_running_loop().time()
            if now - stats_cache["at"] < 600:
                return stats_cache["text"]
            stats_cache["at"] = now
            try:
                async with session.get("https://rift.example/stats.json", timeout=aiohttp.ClientTimeout(total=5),
                                       headers={"User-Agent": "RiftLinuxBot/1.0"}, allow_redirects=False) as r:
                    s = await r.json(content_type=None) if r.status == 200 else {}
                stats_cache["text"] = (
                    "Live public Rift OS statistics (same numbers as the rift.example home page): "
                    f"{s['complete']} completed ISO downloads in total; {s['machines']} different PCs have run Rift OS "
                    "(seen by Rift Update). Quote these when asked how "
                    "many downloads or users Rift has."
                )
            except (aiohttp.ClientError, asyncio.TimeoutError, KeyError, ValueError, TypeError):
                LOG.warning("Public stats unavailable")
            return stats_cache["text"]

        async def request(body):
            extra = await live_stats()
            if extra:
                body = dict(body, messages=[dict(body["messages"][0])] + body["messages"][1:])
                body["stats"] = extra
            if claude_key:
                try:
                    return await ask_claude(body)
                except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, KeyError) as exc:
                    LOG.warning("Claude unavailable (%s), falling back to Ollama", exc.__class__.__name__ if not isinstance(exc, ValueError) else exc)
            return await ask_ollama(body)

        async def ask_ollama(body):
            if body.get("stats"):
                body = dict(body)
                stats = body.pop("stats")
                body["messages"] = [dict(body["messages"][0], content=body["messages"][0]["content"] + "\n\n" + stats)] + body["messages"][1:]
            try:
                async with session.post(
                    config.ollama_url + "/api/chat", json=body, allow_redirects=False
                ) as response:
                    if response.status != 200:
                        raise ValueError("Ollama request rejected")
                    return await response.json()
            except aiohttp.ClientError as exc:
                raise OSError("Ollama request failed") from exc

        assistant = ai.Assistant(request, config.model)
        links = link_scan.from_env(os.environ, config)
        link_jobs = set()

        async def staff_channel():
            try:
                return (client.get_channel(links.staff_channel)
                        or await client.fetch_channel(links.staff_channel))
            except discord.HTTPException:
                LOG.warning("Link check staff channel not found")
                return None

        async def scan_links(message, too_many):
            try:
                if too_many:
                    results = [link_scan.throttled(message.content)]
                else:
                    results = await links.scanner.check_message(message.content)
                flagged = [r.url for r in results if r.verdict != "clean"]
                if not flagged or not links.fresh(message.id, flagged):
                    return
                await link_scan.act(message, results, await staff_channel(), no_mentions,
                                    discord.HTTPException)
            except Exception:   # a failed check never stops the assistant
                LOG.exception("Link check failed")
            finally:
                links.throttle.finished()

        def watch_links(message):
            # after the message is shown: chat never waits for the check
            if (links is None or message.guild is None or message.guild.id != ai.GUILD_ID
                    or message.author.bot or message.webhook_id is not None
                    or not link_scan.find_links(message.content)):
                return
            admitted = links.throttle.admit(message.author.id)
            if admitted == "skip":
                LOG.info("Link check skipped: member or checker already flagged as flooding")
                return
            links.throttle.started()
            job = asyncio.create_task(scan_links(message, admitted == "report"))
            link_jobs.add(job)
            job.add_done_callback(link_jobs.discard)

        @client.event
        async def on_ready():
            LOG.info("Rift OS Discord assistant ready")

        @client.event
        async def on_error(event, *args, **kwargs):
            LOG.warning("Discord event failed")

        async def reply_parent(message):
            reference = message.reference
            if (message.type != discord.MessageType.reply or reference is None
                    or reference.channel_id != message.channel.id or reference.message_id is None):
                return None
            if isinstance(reference.resolved, discord.Message):
                return reference.resolved
            if reference.resolved is not None:  # Discord marks deleted parents explicitly.
                return None
            try:
                return await asyncio.wait_for(
                    message.channel.fetch_message(reference.message_id), timeout=2
                )
            except (discord.HTTPException, TimeoutError):
                return None

        @client.event
        async def on_message(message):
            nonlocal outage_notified
            watch_links(message)
            if (message.guild is None or message.author.bot or message.webhook_id is not None
                    or message.mention_everyone):
                return
            question = ai.clean(message.content)
            if not question:
                return
            channel = message.channel
            thread = isinstance(channel, discord.Thread)
            help_channel = (
                message.guild.id == ai.GUILD_ID
                and (channel.id in config.help_channels
                     or (thread and channel.parent_id in config.help_channels))
                and not (thread and channel.is_private())
                and channel.permissions_for(message.guild.default_role).view_channel
            )
            bot_id = client.user.id
            mentioned = f"<@{bot_id}>" in message.content or f"<@!{bot_id}>" in message.content
            is_reply = message.type == discord.MessageType.reply
            if not (help_channel or mentioned or is_reply):
                return

            async def reply(text):
                await reply_with_embed(message, discord.Embed, no_mentions, text)

            parent = await reply_parent(message) if is_reply else None
            replies_to_bot = parent is not None and parent.author.id == bot_id
            if not (help_channel or mentioned or replies_to_bot):
                return

            member = message.author.id
            if member in pending or len(pending) >= 4:
                await reply(ai.BUSY)
                return

            pending.add(member)
            try:
                now = datetime.now(timezone.utc)
                key = (channel.id, member)
                while conversations and now - next(iter(conversations.values()))[0] >= CONTEXT_TTL:
                    conversations.popitem(last=False)
                recent = conversations.get(key, (None, []))[1]
                if replies_to_bot:
                    chain = [reply_context(parent, bot_id)]
                    for _ in range(3):
                        parent = await reply_parent(parent)
                        if parent is None:
                            break
                        chain.append(reply_context(parent, bot_id))
                    recent = [line for line in recent if line not in chain] + chain[::-1]
                elif not recent and help_channel and thread and channel.parent_id in config.help_channels:
                    try:
                        recent = await asyncio.wait_for(previous_messages(message), timeout=8)
                    except (discord.HTTPException, TimeoutError):
                        LOG.warning("Discord thread history unavailable")

                async with model_slot:
                    async with channel.typing():
                        answer = await assistant.answer(question, recent)
                    if answer == ai.UNAVAILABLE and not outage_notified:
                        try:
                            async with asyncio.timeout(5):
                                owner = await client.fetch_user(config.owner_id)
                                await owner.send(
                                    "The local model for the Rift OS Discord assistant is unavailable.",
                                    allowed_mentions=no_mentions,
                                )
                        except (discord.HTTPException, TimeoutError):
                            LOG.warning("Discord owner DM failed")
                        else:
                            outage_notified = True
                    elif answer not in (ai.UNAVAILABLE, ai.REFUSAL):
                        outage_notified = False
                if token in answer:
                    answer = ai.REFUSAL
                await reply(answer)
                if answer not in (ai.UNAVAILABLE, ai.REFUSAL):
                    history = conversations.get(key, (None, []))[1]
                    conversations[key] = (datetime.now(timezone.utc), history[-2:] + [question, ai.clean(answer)])
                    conversations.move_to_end(key)
                    if len(conversations) > MAX_CONVERSATIONS:
                        conversations.popitem(last=False)
            finally:
                pending.discard(member)

        @client.event
        async def on_raw_message_edit(payload):
            data = payload.data or {}
            # a real edit (not a link preview arriving) that adds a link to check
            if (links is None or payload.guild_id != ai.GUILD_ID or not data.get("edited_timestamp")
                    or (data.get("author") or {}).get("bot")
                    or not link_scan.find_links(data.get("content") or "")):
                return
            channel = client.get_channel(payload.channel_id)
            if channel is None:
                return
            try:
                watch_links(await channel.fetch_message(payload.message_id))
            except (discord.HTTPException, AttributeError):
                LOG.warning("Edited message not fetched for the link check")

        # The Trust Score board's buttons: the grants worker posts the board with
        # this application's token, so its clicks come here. Every answer is
        # ephemeral: only the person who clicked sees it.
        def board_reply(data):
            embed = discord.Embed(title=data["title"], description=data["description"],
                                  colour=tb.COLOR)
            embed.set_footer(text=data["footer"])
            view = discord.ui.View(timeout=600)
            for b in data["buttons"]:
                view.add_item(discord.ui.Button(
                    custom_id=b["custom_id"], emoji=b["emoji"], label=b.get("label"),
                    disabled=b["disabled"],
                    style=discord.ButtonStyle.primary if b.get("label") else discord.ButtonStyle.secondary))
            return {"embed": embed, "view": view} if data["buttons"] else {"embed": embed}

        def search_box():
            # built when needed: nothing of discord.ui is touched at start
            class BoardSearch(discord.ui.Modal, title="Search the Trust Score"):
                query = discord.ui.TextInput(label="Name (or part of it)", min_length=1, max_length=40)

                async def on_submit(self, interaction):
                    board = tb.load()
                    if board is None:
                        await interaction.response.send_message(
                            "The Trust Score board is not available right now.", ephemeral=True)
                        return
                    await interaction.response.send_message(
                        ephemeral=True, **board_reply(tb.search(board, self.query.value)))
            return BoardSearch()

        @client.event
        async def on_interaction(interaction):
            if interaction.type != discord.InteractionType.component:
                return
            custom_id = (interaction.data or {}).get("custom_id", "")
            if not custom_id.startswith("trustboard:"):
                return
            try:
                board = tb.load()
                if board is None or interaction.guild_id != RIFT_GUILD:
                    await interaction.response.send_message(
                        "The Trust Score board is not available right now.", ephemeral=True)
                    return
                if custom_id == "trustboard:search":
                    await interaction.response.send_modal(search_box())
                    return
                answer = board_reply(tb.page(board, tb.page_of(custom_id) or 0))
                if interaction.message is not None and interaction.message.flags.ephemeral:
                    await interaction.response.edit_message(**answer)
                else:
                    await interaction.response.send_message(ephemeral=True, **answer)
            except discord.HTTPException:
                LOG.warning("Trust Score board button not answered")

        async with client:
            await client.start(token)


def main():
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass
    except Exception:
        LOG.error("Discord assistant stopped. Check its settings, dependencies and credentials.")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
