import sqlite3
import random
from telegram import (
    Update,
    ReplyKeyboardMarkup,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    WebAppInfo
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters
)

TOKEN = "8785307109:AAEHHum5H8O3_LRbGOm_BaETyeF203FxmIE"

ADMINS = [8222482959, 7765264959]

WITHDRAW_GROUP = -1003711076147
SUPPORT = "@Earnherbot"

GAME_WEBAPP = "https://example.com/game.html"   # replace with your game url

WALLET_TYPE, WALLET_VALUE, WITHDRAW_AMOUNT, GIFTCODE_AMOUNT, GIFTCODE_LIMIT = range(5)

conn = sqlite3.connect("users.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users(
user_id INTEGER PRIMARY KEY,
balance INTEGER DEFAULT 0,
wallet TEXT,
wallet_type TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS giftcodes(
code TEXT PRIMARY KEY,
amount INTEGER,
max_claim INTEGER
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS claimed(
code TEXT,
user_id INTEGER
)
""")

conn.commit()


def menu(uid):

    keyboard = [
        ["👤 Profile", "🎮 Game"],
        ["💳 Set Wallet", "💰 Withdraw"],
        ["🎁 Claim Giftcode", "🔗 Referral"],
        ["📞 Support"]
    ]

    if uid in ADMINS:
        keyboard.append(["🎁 Create Giftcode"])

    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.message.from_user

    cursor.execute(
        "INSERT OR IGNORE INTO users (user_id,balance) VALUES (?,?)",
        (user.id, 0)
    )
    conn.commit()

    await update.message.reply_text(
        "Welcome to PrimeTrusted Bot",
        reply_markup=menu(user.id)
    )


async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.message.from_user

    if user.id in ADMINS:
        balance = "∞"
    else:
        cursor.execute("SELECT balance FROM users WHERE user_id=?", (user.id,))
        balance = cursor.fetchone()[0]

    await update.message.reply_text(
        f"User ID: {user.id}\nBalance: {balance}"
    )


async def referral(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.message.from_user
    bot_username = context.bot.username

    link = f"https://t.me/{bot_username}?start={user.id}"

    await update.message.reply_text(
        f"Your referral link:\n{link}\n\nReward: ₹0"
    )


async def open_game(update: Update, context: ContextTypes.DEFAULT_TYPE):

    keyboard = [
        [
            InlineKeyboardButton(
                "🎮 Play Game",
                web_app=WebAppInfo(url=GAME_WEBAPP)
            )
        ]
    ]

    await update.message.reply_text(
        "Open the game below:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(SUPPORT)


# WALLET
async def set_wallet(update: Update, context: ContextTypes.DEFAULT_TYPE):

    keyboard = [
        [
            InlineKeyboardButton("UPI", callback_data="upi"),
            InlineKeyboardButton("UltraPay", callback_data="ultrapay")
        ]
    ]

    await update.message.reply_text(
        "Select wallet type",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    return WALLET_TYPE


async def wallet_type(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query
    await query.answer()

    context.user_data["wallet_type"] = query.data

    if query.data == "upi":
        await query.message.reply_text("Send your UPI ID")
    else:
        await query.message.reply_text("Send your UltraPay number")

    return WALLET_VALUE


async def wallet_value(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.message.from_user
    wallet_id = update.message.text
    wallet_type = context.user_data["wallet_type"]

    cursor.execute(
        "UPDATE users SET wallet=?, wallet_type=? WHERE user_id=?",
        (wallet_id, wallet_type, user.id)
    )
    conn.commit()

    await update.message.reply_text(
        "Wallet set successfully",
        reply_markup=menu(user.id)
    )

    return ConversationHandler.END


# WITHDRAW
async def withdraw(update: Update, context: ContextTypes.DEFAULT_TYPE):

    keyboard = [[InlineKeyboardButton("Cancel", callback_data="cancel")]]

    await update.message.reply_text(
        "Enter withdraw amount (min ₹5)",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    return WITHDRAW_AMOUNT


async def cancel_withdraw(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query
    await query.answer()

    await query.message.reply_text("Withdraw cancelled")

    return ConversationHandler.END


async def withdraw_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user = update.message.from_user

    try:
        amount = int(update.message.text)
    except:
        await update.message.reply_text("Send number only")
        return WITHDRAW_AMOUNT

    if user.id in ADMINS:
        await update.message.reply_text("Admin withdraw bypass")
        return ConversationHandler.END

    cursor.execute("SELECT balance,wallet FROM users WHERE user_id=?", (user.id,))
    balance, wallet = cursor.fetchone()

    if wallet is None:
        await update.message.reply_text("Set wallet first")
        return ConversationHandler.END

    if amount < 5:
        await update.message.reply_text("Minimum withdraw ₹5")
        return ConversationHandler.END

    if amount > balance:
        await update.message.reply_text("Invalid balance")
        return ConversationHandler.END

    new_balance = balance - amount

    cursor.execute(
        "UPDATE users SET balance=? WHERE user_id=?",
        (new_balance, user.id)
    )
    conn.commit()

    await context.bot.send_message(
        chat_id=WITHDRAW_GROUP,
        text=f"Withdraw\nUser:{user.id}\nAmount:{amount}"
    )

    await update.message.reply_text("Withdraw request sent")

    return ConversationHandler.END


# MENU ROUTER
async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):

    text = update.message.text

    if text == "👤 Profile":
        await profile(update, context)

    elif text == "🎮 Game":
        await open_game(update, context)

    elif text == "🔗 Referral":
        await referral(update, context)

    elif text == "📞 Support":
        await support(update, context)


def main():

    app = Application.builder().token(TOKEN).build()

    wallet_conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^💳 Set Wallet$"), set_wallet)],
        states={
            WALLET_TYPE: [CallbackQueryHandler(wallet_type)],
            WALLET_VALUE: [MessageHandler(filters.TEXT & ~filters.COMMAND, wallet_value)]
        },
        fallbacks=[]
    )

    withdraw_conv = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^💰 Withdraw$"), withdraw)],
        states={
            WITHDRAW_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, withdraw_amount)]
        },
        fallbacks=[CallbackQueryHandler(cancel_withdraw, pattern="cancel")]
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(wallet_conv)
    app.add_handler(withdraw_conv)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, menu_handler))

    print("Bot running...")
    app.run_polling()


if __name__ == "__main__":
    main()
