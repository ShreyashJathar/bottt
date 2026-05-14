import telebot
from telebot import types
import requests
import sqlite3
import json

BOT_TOKEN = "8603545111:AAEzEkr-BYGyrWe5H6slycIqSm_7JIcl6Z0"
bot = telebot.TeleBot(BOT_TOKEN)

# ================= CONFIGURATION =================
# 1. Admin ID for requests and broadcast (Change this to your Telegram ID)
# To find your ID, use a bot like @userinfobot
ADMIN_ID = 123456789 

# 2. Force Subscribe Channel (Make sure the bot is an admin in this channel)
CHANNEL_USERNAME = "@Shreyash940"

# 3. OMDB API Key (Get a free one at http://www.omdbapi.com/apikey.aspx)
OMDB_API_KEY = "bdf15208"

# 4. Link Shortener API 
SHORTENER_API_KEY = "d3a6c313d893910a1b4860b284826b8a2b56bab1"
# Change this if you use ShareUS, GPlinks, Shrinkearn etc.
SHORTENER_API_URL = "https://indianshortner.in/api"

# ================= DATABASE SETUP =================
def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY)''')
    conn.commit()
    conn.close()

def add_user(user_id):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
    conn.commit()
    conn.close()

def get_all_users():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("SELECT user_id FROM users")
    users = [row[0] for row in c.fetchall()]
    conn.close()
    return users

# Initialize database
init_db()

# ================= UTILS =================
def check_membership(user_id):
    """Check if user is subscribed to the channel"""
    if CHANNEL_USERNAME == "@YourChannelUsername":
        return True # Skip checking if user hasn't configured it yet
    try:
        member = bot.get_chat_member(CHANNEL_USERNAME, user_id)
        if member.status in ['member', 'administrator', 'creator']:
            return True
        return False
    except Exception as e:
        # If bot is not admin in channel, or channel doesn't exist, allow pass
        return True 

def shorten_link(long_url):
    """Shorten the movie link using the Link Shortener API"""
    try:
        url = f"{SHORTENER_API_URL}?api={SHORTENER_API_KEY}&url={long_url}"
        response = requests.get(url).json()
        if response.get("status") == "success":
            return response.get("shortenedUrl")
        return long_url
    except:
        return long_url

# ================= HANDLERS =================

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    add_user(message.chat.id) # Save user to DB for broadcast
    
    if not check_membership(message.from_user.id):
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("📢 Join Channel", url=f"https://t.me/{CHANNEL_USERNAME[1:]}"))
        markup.add(types.InlineKeyboardButton("✅ I Joined", callback_data="check_join"))
        bot.reply_to(message, "🛑 *Wait!* You must join our channel to use this bot.", parse_mode='Markdown', reply_markup=markup)
        return

    welcome_text = (
        "🎬 *Welcome to the Ultimate Movie Bot!* 🍿\n\n"
        "Send me any movie name, and I will find it for you!\n"
        "You can also use me in any chat by typing `@bot_username movie_name`\n\n"
        "_(Note: Make sure the Admin configures the OMDB API key for me to work!)_"
    )
    bot.reply_to(message, welcome_text, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "check_join")
def check_join_callback(call):
    if check_membership(call.from_user.id):
        bot.answer_callback_query(call.id, "✅ Thank you for joining! You can now search for movies.", show_alert=True)
        bot.send_message(call.message.chat.id, "Send me a movie name to start searching! 🍿")
    else:
        bot.answer_callback_query(call.id, "❌ You haven't joined the channel yet!", show_alert=True)

@bot.message_handler(commands=['broadcast'])
def broadcast_message(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "❌ You are not authorized to use this command.")
        return
    
    text = message.text.replace('/broadcast', '').strip()
    if not text:
        bot.reply_to(message, "Please provide a message. Example: `/broadcast Hello everyone!`")
        return
        
    users = get_all_users()
    success = 0
    bot.reply_to(message, f"Broadcasting to {len(users)} users...")
    for user in users:
        try:
            bot.send_message(user, f"📢 *Broadcast*\n\n{text}", parse_mode='Markdown')
            success += 1
        except:
            pass
    bot.send_message(message.chat.id, f"✅ Broadcast finished. Sent to {success}/{len(users)} users.")

@bot.message_handler(func=lambda message: True)
def handle_movie_search(message):
    add_user(message.chat.id)
    
    if not check_membership(message.from_user.id):
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("📢 Join Channel", url=f"https://t.me/{CHANNEL_USERNAME[1:]}"))
        markup.add(types.InlineKeyboardButton("✅ I Joined", callback_data="check_join"))
        bot.reply_to(message, "🛑 *Wait!* You must join our channel to search for movies.", parse_mode='Markdown', reply_markup=markup)
        return

    search_query = message.text.strip()
    bot.send_chat_action(message.chat.id, 'typing')
    
    if OMDB_API_KEY == "YOUR_OMDB_API_KEY":
        bot.reply_to(message, "⚠️ OMDB API Key is not set up yet. The Admin needs to get a free API key and configure it in the code!")
        return

    # Fetch from OMDB
    url = f"http://www.omdbapi.com/?t={search_query}&apikey={OMDB_API_KEY}"
    try:
        response = requests.get(url).json()
        if response.get("Response") == "True":
            title = response.get("Title")
            year = response.get("Year")
            plot = response.get("Plot")
            poster = response.get("Poster")
            rating = response.get("imdbRating")
            
            # Here we mock the file download link (you can link your own file database here)
            download_url = f"https://example.com/download/{title.replace(' ', '_')}"
            short_url = shorten_link(download_url)
            
            caption = f"🎬 *{title} ({year})*\n\n⭐ *IMDb*: {rating}\n📖 *Plot*: {plot}\n\n📥 Click below to download!"
            
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("📥 Download Movie", url=short_url))
            
            if poster and poster != "N/A":
                bot.send_photo(message.chat.id, poster, caption=caption, parse_mode='Markdown', reply_markup=markup)
            else:
                bot.reply_to(message, caption, parse_mode='Markdown', reply_markup=markup)
        else:
            # Movie not found
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("🙋‍♂️ Request this Movie", callback_data=f"req_{search_query[:20]}"))
            bot.reply_to(message, f"😔 I couldn't find *{search_query}*.\nWould you like to request it from the admin?", parse_mode='Markdown', reply_markup=markup)
    except Exception as e:
        bot.reply_to(message, "❌ Error fetching movie data.")

@bot.callback_query_handler(func=lambda call: call.data.startswith("req_"))
def handle_request(call):
    movie_name = call.data.replace("req_", "")
    user_info = f"{call.from_user.first_name} (@{call.from_user.username if call.from_user.username else call.from_user.id})"
    
    bot.answer_callback_query(call.id, "✅ Request sent to Admin!")
    bot.edit_message_text(f"✅ Your request for *{movie_name}* has been sent to the admin.", call.message.chat.id, call.message.message_id, parse_mode='Markdown')
    
    if ADMIN_ID != 123456789:
        bot.send_message(ADMIN_ID, f"🆕 *New Movie Request*\n\nMovie: `{movie_name}`\nFrom: {user_info}", parse_mode='Markdown')

# ================= INLINE SEARCH =================
@bot.inline_handler(func=lambda query: len(query.query) > 0)
def query_text(query):
    """Allows users to search movies from any chat via @bot_username movie"""
    if OMDB_API_KEY == "YOUR_OMDB_API_KEY":
        return
        
    url = f"http://www.omdbapi.com/?s={query.query}&apikey={OMDB_API_KEY}"
    try:
        response = requests.get(url).json()
        results = []
        if response.get("Response") == "True":
            movies = response.get("Search", [])[:5] # Top 5 results
            for idx, movie in enumerate(movies):
                title = movie.get("Title")
                year = movie.get("Year")
                poster = movie.get("Poster") if movie.get("Poster") != "N/A" else "https://via.placeholder.com/150"
                
                # Mock download url
                dl_url = shorten_link(f"https://example.com/download/{title.replace(' ', '_')}")
                
                content = types.InputTextMessageContent(f"🎬 *{title} ({year})*\n\n📥 [Download Here]({dl_url})", parse_mode="Markdown")
                
                item = types.InlineQueryResultArticle(
                    id=str(idx),
                    title=f"{title} ({year})",
                    input_message_content=content,
                    thumbnail_url=poster,
                    description="Click to send download link"
                )
                results.append(item)
            bot.answer_inline_query(query.id, results)
    except:
        pass

if __name__ == "__main__":
    print("Ultimate Movie Bot is starting...")
    bot.infinity_polling()
