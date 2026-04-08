import telebot
import sqlite3
import pandas as pd
import os

# --- CONFIGURATION ---
# Replace 'YOUR_BOT_TOKEN_HERE' with your actual token from BotFather before running locally.
# DO NOT share your real token on public repositories like GitHub.
TOKEN = 'YOUR_BOT_TOKEN_HERE'  
DB_PATH = 'data.db'

bot = telebot.TeleBot(TOKEN)

# --- HELPER FUNCTIONS ---

def execute_query(query):
    """Executes SQL queries and returns results as a Pandas DataFrame."""
    try:
        if not os.path.exists(DB_PATH):
            return None, "Database file not found. Please run the setup script first."
        
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df, None
    except Exception as e:
        return None, str(e)

def setup_users_table():
    """Initializes the users table in the database if it doesn't exist."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

# Initialize tables on startup
setup_users_table()

# --- COMMAND HANDLERS ---

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    """Registers the user and displays the welcome message with available commands."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        # Register or update user info
        cursor.execute('INSERT OR REPLACE INTO users (user_id, username, first_name) VALUES (?, ?, ?)',
                       (message.from_user.id, message.from_user.username, message.from_user.first_name))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Error registering user: {e}")

    welcome_text = (
        "📊 *Welcome to EliteDesk Data Bot*\n\n"
        "I am ready to analyze your SQL data.\n"
        "Available commands:\n"
        "🔹 /stats - Total Revenue statistics\n"
        "🔹 /list - Product and Price list\n"
        "🔹 /top - Top 5 Best-selling products\n"
        "🔹 /whoami - View my data in the database\n"
        "🔹 /users - Total number of registered users\n"
        "🔹 /status - Check database connection"
    )
    bot.send_message(message.chat.id, welcome_text, parse_mode='Markdown')

@bot.message_handler(commands=['stats'])
def show_stats(message):
    """Calculates and displays total revenue."""
    query = "SELECT SUM(Price * Sales_Count) as total FROM sales"
    df, error = execute_query(query)
    
    if error:
        bot.reply_to(message, f"❌ Error: {error}")
    else:
        total = df['total'].iloc[0]
        bot.reply_to(message, f"💰 *Total Revenue:* ${total:,.2f}", parse_mode='Markdown')

@bot.message_handler(commands=['list'])
def list_products(message):
    """Displays a formatted list of all products."""
    query = "SELECT Product, Price, Sales_Count FROM sales"
    df, error = execute_query(query)
    
    if error:
        bot.reply_to(message, f"❌ Error: {error}")
    elif df is not None:
        response = "📦 *Product List:*\n\n"
        response += "```\n" + df.to_string(index=False) + "\n```"
        bot.send_message(message.chat.id, response, parse_mode='Markdown')

@bot.message_handler(commands=['top'])
def show_top_sales(message):
    """Displays the top 5 products by sales count."""
    query = "SELECT Product, Sales_Count FROM sales ORDER BY Sales_Count DESC LIMIT 5"
    df, error = execute_query(query)
    
    if error:
        bot.reply_to(message, f"❌ Error: {error}")
    elif df is not None:
        response = "🔝 *Top Sales:*\n"
        for i, row in df.iterrows():
            response += f"{i+1}. {row['Product']}: {row['Sales_Count']} units\n"
        bot.send_message(message.chat.id, response, parse_mode='Markdown')

@bot.message_handler(commands=['whoami'])
def who_am_i(message):
    """Fetches the current user's profile from the database."""
    query = f"SELECT first_name, username, last_seen FROM users WHERE user_id = {message.from_user.id}"
    df, error = execute_query(query)
    
    if error:
        bot.reply_to(message, f"❌ Error: {error}")
    elif not df.empty:
        name = df['first_name'].iloc[0]
        uname = df['username'].iloc[0]
        date = df['last_seen'].iloc[0]
        bot.reply_to(message, f"👤 *Database Profile:*\n\n"
                            f"🏷 Name: {name}\n"
                            f"🆔 Username: @{uname}\n"
                            f"📅 Registered on: {date}", parse_mode='Markdown')

@bot.message_handler(commands=['users'])
def show_users_count(message):
    """Displays the total number of registered users."""
    query = "SELECT COUNT(*) as total_users FROM users"
    df, error = execute_query(query)
    
    if error:
        bot.reply_to(message, f"❌ Error: {error}")
    else:
        total = df['total_users'].iloc[0]
        bot.reply_to(message, f"👥 *Total Registered Users:* {total}", parse_mode='Markdown')

@bot.message_handler(commands=['status'])
def check_status(message):
    """Checks if the database file exists on the server."""
    if os.path.exists(DB_PATH):
        bot.reply_to(message, "✅ Database Connected. Server: Production Environment")
    else:
        bot.reply_to(message, "⚠️ Database file not found.")

# --- START BOT ---
if __name__ == '__main__':
    print("🚀 Bot is successfully running...")
    try:
        bot.infinity_polling()
    except Exception as e:
        print(f"Connection error: {e}")