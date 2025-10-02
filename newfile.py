import telebot
import re

# --- Bot credentials ---
# NOTE: Replace with your actual token and Owner ID
TOKEN = "8388385727:AAGTGJcTDWW7sIlG2rgcr6W2g2ZzLNKtiRQ"
OWNER_ID = 7502550238 
bot = telebot.TeleBot(TOKEN)

# --- Settings ---
block_links = True
block_groups = True

# Store groups where bot is admin
active_groups = set()

# Regex for links
link_pattern = re.compile(r"(https?://\S+|t\.me/\S+)", re.IGNORECASE)


# ---- Owner start command ----
@bot.message_handler(commands=["start"])
def start(message):
    global active_groups
    if message.from_user.id != OWNER_ID:
        return  # ignore non-owners

    if not active_groups:
        bot.send_message(message.chat.id, "⚠️ Bot does not see any groups yet. Send a message in groups where I am admin first.")
        return

    for group_id in list(active_groups):
        try:
            # Check if bot is still admin and chat exists before sending
            bot.send_message(group_id, "🤖 Promotion stopper bot is alive 🚀")
        except Exception as e:
            # Safely remove group if sending fails (e.g., bot was removed)
            active_groups.discard(group_id) 
            print(f"Failed to send alive message in {group_id}: {e}")

    bot.send_message(message.chat.id, "✅ Alive message sent to all active groups!")


# ---- Owner-only settings commands ----
@bot.message_handler(commands=["settings"])
def settings(message):
    global block_links, block_groups
    if message.from_user.id != OWNER_ID:
        return
    text = (
        f"⚙️ Current settings:\n"
        f"🔗 Block Links: {'✅ ON' if block_links else '❌ OFF'}\n"
        f"📢 Block Group/Channel Tags: {'✅ ON' if block_groups else '❌ OFF'}\n\n"
        f"Commands:\n"
        f"/toggle_links - Enable/Disable link blocking\n"
        f"/toggle_groups - Enable/Disable group/channel blocking"
    )
    bot.send_message(message.chat.id, text)


@bot.message_handler(commands=["toggle_links"])
def toggle_links(message):
    global block_links
    if message.from_user.id != OWNER_ID:
        return
    block_links = not block_links
    bot.send_message(message.chat.id, f"🔗 Link blocking {'✅ Enabled' if block_links else '❌ Disabled'}")


@bot.message_handler(commands=["toggle_groups"])
def toggle_groups(message):
    global block_groups
    if message.from_user.id != OWNER_ID:
        return
    block_groups = not block_groups
    bot.send_message(message.chat.id, f"📢 Group/Channel blocking {'✅ Enabled' if block_groups else '❌ Disabled'}")


# ---- Track groups & filter messages ----
@bot.message_handler(func=lambda message: True, content_types=["text"])
def filter_messages(message):
    global block_links, block_groups, active_groups

    # Only process messages in groups/supergroups
    if message.chat.type not in ["group", "supergroup"]:
        return

    # Track group if bot is admin
    try:
        member = bot.get_chat_member(message.chat.id, bot.get_me().id)
        if member.status in ["administrator", "creator"]:
            active_groups.add(message.chat.id)
        # If bot is not admin, it can't delete messages, so just return
        else:
            return 
    except Exception as e:
        # Bot might have been kicked, or chat ID is bad
        active_groups.discard(message.chat.id)
        print(f"Error checking admin status/chat: {e}")
        return

    text = message.text or ""

    # 1️⃣ Delete links if enabled
    if block_links and link_pattern.search(text):
        try:
            bot.delete_message(message.chat.id, message.message_id)
            print(f"Deleted message {message.message_id} in {message.chat.id} (Link)")
        except Exception as e:
            print(f"Error deleting link: {e}")
        return

    # 2️⃣ Delete group/channel mentions if enabled
    if block_groups and message.entities:
        for ent in message.entities:
            # Skip user profile links ('text_mention') as they are not channel promotions
            if ent.type == "text_mention":
                continue 

            # Check for @username mentions
            if ent.type == "mention":
                # Get the username part and remove the leading '@'
                mention_text = text[ent.offset:ent.offset + ent.length]
                username = mention_text.lstrip('@')
                
                # --- CORRECTED LOGIC ---
                # Attempt to get chat info. If successful and it's a group/channel, delete.
                try:
                    # Prepend '@' for get_chat to work with public usernames
                    chat = bot.get_chat('@' + username) 
                    
                    # If chat type is a group, supergroup, or channel, it's a promotion
                    if chat.type in ["group", "supergroup", "channel"]:
                        bot.delete_message(message.chat.id, message.message_id)
                        print(f"Deleted message {message.message_id} in {message.chat.id} (Group/Channel Mention: {mention_text})")
                        return # Message deleted, stop processing
                        
                except Exception:
                    # bot.get_chat typically fails for a USER's private username.
                    # We ignore this failure as it means it's likely a user mention, which we want to keep.
                    continue 

    # If the message passes all checks, it remains.

print("🚀 Bot is running...")
bot.polling(none_stop=True)