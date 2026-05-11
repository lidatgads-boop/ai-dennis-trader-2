import os
import io
import base64
import logging
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputFile,
    BotCommand,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

TOKEN = os.environ.get("BOT_TOKEN", "")
CONTACT_USERNAME = os.environ.get("CONTACT_USERNAME", "@ai_dennis_trading")

# ─── ConversationHandler state ────────────────────────────────────────────────
QUIZ_QUESTION = 1

# ─── Quiz data ─────────────────────────────────────────────────────────────────
QUIZ = [
    {
        "question": "What does RSI stand for in technical analysis?",
        "options": [
            "Real Stock Index",
            "Relative Strength Index",
            "Rate of Selling Indicator",
            "Risk Sensitivity Index",
        ],
        "answer": 1,
        "explanation": "RSI stands for Relative Strength Index. It is a momentum oscillator that measures the speed and magnitude of price changes on a scale from 0 to 100.",
    },
    {
        "question": "Which of the following best describes a 'stop-loss' order?",
        "options": [
            "An order to buy more when the price rises",
            "An order that locks in a fixed profit target",
            "An instruction to automatically close a trade at a specific price to limit losses",
            "A daily limit on how many trades you can place",
        ],
        "answer": 2,
        "explanation": "A stop-loss is an instruction to your broker to automatically close a trade at a predefined price if the market moves against you, limiting your downside.",
    },
    {
        "question": "In a candlestick chart, what does a 'Green (or White) candle' indicate?",
        "options": [
            "The closing price was lower than the opening price",
            "The closing price was higher than the opening price",
            "The price did not move during the period",
            "The asset reached a new all-time high",
        ],
        "answer": 1,
        "explanation": "A green (bullish) candle means the closing price was higher than the opening price, indicating buying pressure during that period.",
    },
    {
        "question": "What is the 'spread' in trading?",
        "options": [
            "The distance between your stop-loss and take-profit",
            "The total profit from all your trades this month",
            "The difference between the bid price and the ask price",
            "The maximum leverage your broker offers",
        ],
        "answer": 2,
        "explanation": "The spread is the difference between the bid price (what buyers pay) and the ask price (what sellers receive). It represents the broker's primary commission.",
    },
    {
        "question": "According to the 1% rule in risk management, how much should you risk on a single trade if your account is 5,000 USD?",
        "options": [
            "500 USD",
            "250 USD",
            "50 USD",
            "1,000 USD",
        ],
        "answer": 2,
        "explanation": "The 1% rule states you should never risk more than 1% of your account on a single trade. 1% of 5,000 USD equals 50 USD.",
    },
    {
        "question": "What pattern is formed when the 50-period moving average crosses above the 200-period moving average?",
        "options": [
            "Death Cross",
            "Head and Shoulders",
            "Double Top",
            "Golden Cross",
        ],
        "answer": 3,
        "explanation": "When the 50 MA crosses above the 200 MA it is called a Golden Cross — a widely watched bullish signal suggesting upward momentum.",
    },
    {
        "question": "Which market operates 24 hours a day, 7 days a week?",
        "options": [
            "New York Stock Exchange",
            "London Stock Exchange",
            "Cryptocurrency market",
            "Commodities futures market",
        ],
        "answer": 2,
        "explanation": "The cryptocurrency market never closes. It trades 24/7, 365 days a year, unlike traditional stock and futures markets which have set trading hours.",
    },
]

# ─── FAQ data ──────────────────────────────────────────────────────────────────
FAQ = [
    {
        "q": "What is trading?",
        "a": "Trading is the act of buying and selling financial instruments — such as stocks, currencies, or cryptocurrencies — with the goal of profiting from price movements over a defined time period.",
    },
    {
        "q": "What is the difference between trading and investing?",
        "a": "Investing is a long-term strategy focused on holding assets for years to build wealth gradually. Trading is shorter-term, aiming to profit from price fluctuations over days, hours, or even minutes.",
    },
    {
        "q": "What is a pip?",
        "a": "A pip (percentage in point) is the smallest standard unit of price movement in the forex market. For most currency pairs it equals 0.0001. For example, if EUR/USD moves from 1.0850 to 1.0851, it has moved 1 pip.",
    },
    {
        "q": "What is leverage and how does it work?",
        "a": "Leverage allows you to control a larger position with a smaller deposit. For example, with 10:1 leverage, a 1,000 USD deposit controls a 10,000 USD position. While it amplifies potential gains, it equally amplifies potential losses.",
    },
    {
        "q": "What is a long position?",
        "a": "Going long means buying an asset with the expectation that its price will rise. You profit when you close the position at a higher price than you entered.",
    },
    {
        "q": "What is a short position?",
        "a": "Going short means selling an asset you do not own, expecting the price to fall. You profit by buying it back later at a lower price. Short selling carries unlimited theoretical risk if the price rises.",
    },
    {
        "q": "What is a bull market?",
        "a": "A bull market is a period of sustained rising prices in a financial market, typically defined as a rise of 20% or more from recent lows. It reflects positive investor sentiment and economic confidence.",
    },
    {
        "q": "What is a bear market?",
        "a": "A bear market is a period of sustained declining prices, typically defined as a drop of 20% or more from recent highs. It often coincides with economic downturns and low investor confidence.",
    },
    {
        "q": "What is a trading plan?",
        "a": "A trading plan is a written document that outlines your strategy, including which markets you trade, entry and exit rules, risk management rules, position sizing, and goals. It removes emotional decision-making.",
    },
    {
        "q": "What is fundamental analysis?",
        "a": "Fundamental analysis evaluates an asset's intrinsic value by examining economic data, company financials, earnings reports, central bank policies, and macroeconomic indicators to forecast long-term price direction.",
    },
    {
        "q": "What is the reward-to-risk ratio?",
        "a": "The reward-to-risk ratio (RRR) compares the potential profit of a trade to the potential loss. A ratio of 2:1 means you aim to earn 200 USD for every 100 USD you risk. Most professional traders aim for a minimum RRR of 2:1.",
    },
    {
        "q": "What is a trading journal and why is it important?",
        "a": "A trading journal is a record of all your trades, including entry/exit prices, reasons for entering, risk/reward, and emotional state. Reviewing it regularly helps you identify patterns in mistakes and refine your strategy over time.",
    },
]

# ─── Glossary data ─────────────────────────────────────────────────────────────
GLOSSARY = [
    ("Ask Price", "The price at which a seller is willing to sell an asset. You buy at the ask price."),
    ("Bid Price", "The price at which a buyer is willing to purchase an asset. You sell at the bid price."),
    ("Spread", "The difference between the bid and ask price. It is the broker's primary commission."),
    ("Pip", "The smallest standard unit of price movement in forex, equal to 0.0001 for most pairs."),
    ("Lot", "A standardised unit of trade size. 1 standard lot = 100,000 units of the base currency."),
    ("Leverage", "A tool that allows traders to control a larger position with a smaller amount of capital. It amplifies both gains and losses."),
    ("Margin", "The deposit required to open and maintain a leveraged position. It is a percentage of the total trade value."),
    ("Drawdown", "The reduction in a trading account from a peak to a trough. A key metric for evaluating strategy performance."),
    ("Stop-Loss", "An order placed to automatically close a trade at a specific price to prevent further losses."),
    ("Take-Profit", "An order placed to automatically close a trade once it reaches a desired profit level."),
    ("Liquidity", "A measure of how easily an asset can be bought or sold without affecting its price. High liquidity means faster execution and tighter spreads."),
    ("Volatility", "The degree of variation in an asset's price over time. High volatility means larger price swings and greater risk and opportunity."),
    ("Bull Market", "A market condition in which prices are rising or expected to rise, reflecting strong investor confidence."),
    ("Bear Market", "A market condition in which prices are falling or expected to fall, reflecting negative investor sentiment."),
    ("RSI (Relative Strength Index)", "A momentum oscillator measuring price change speed on a scale of 0-100. Above 70 suggests overbought; below 30 suggests oversold."),
    ("MACD", "Moving Average Convergence Divergence. An indicator tracking the relationship between two exponential moving averages to signal momentum changes."),
    ("Support Level", "A price level where demand is strong enough to prevent further decline. Buyers tend to enter at support."),
    ("Resistance Level", "A price level where supply is strong enough to prevent further rise. Sellers tend to enter at resistance."),
]


# ─── Keyboards ─────────────────────────────────────────────────────────────────
def main_menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Trading Lessons", callback_data="lessons")],
        [InlineKeyboardButton("Quiz", callback_data="quiz_start")],
        [InlineKeyboardButton("Questions and Answers", callback_data="faq_list")],
        [InlineKeyboardButton("Trader's Glossary", callback_data="glossary_list")],
        [InlineKeyboardButton("Contact Us", callback_data="contact")],
    ])


def back_to_menu_keyboard():
    return InlineKeyboardMarkup([[InlineKeyboardButton("Back to Menu", callback_data="menu")]])


# ─── Handlers ──────────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "Welcome to AI Dennis Trading\n\n"
        "This bot will help you learn the foundations of trading — "
        "from understanding markets to managing risk like a professional.\n\n"
        "Choose a section below to get started:"
    )
    await update.message.reply_text(text, reply_markup=main_menu_keyboard())


async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = (
        "Welcome to AI Dennis Trading\n\n"
        "Choose a section below:"
    )
    await query.edit_message_text(text, reply_markup=main_menu_keyboard())


# ─── Lessons ───────────────────────────────────────────────────────────────────
async def lessons_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("Lesson 1 — Introduction to Trading", callback_data="pdf_1")],
        [InlineKeyboardButton("Lesson 2 — Technical Analysis", callback_data="pdf_2")],
        [InlineKeyboardButton("Lesson 3 — Risk Management", callback_data="pdf_3")],
        [InlineKeyboardButton("Back to Menu", callback_data="menu")],
    ])
    await query.edit_message_text(
        "Trading Lessons\n\nSelect a lesson to download it as a PDF:",
        reply_markup=keyboard,
    )


PDF_FILES = {
    "pdf_1": ("pdfs/lesson1_introduction_to_trading.pdf", "Lesson 1: Introduction to Trading"),
    "pdf_2": ("pdfs/lesson2_technical_analysis.pdf", "Lesson 2: Technical Analysis"),
    "pdf_3": ("pdfs/lesson3_risk_management.pdf", "Lesson 3: Risk Management"),
}


async def send_pdf_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    key = query.data
    if key not in PDF_FILES:
        return
    filepath, caption = PDF_FILES[key]

    # Try multiple possible base directories to find the file
    candidates = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), filepath),
        os.path.join(os.getcwd(), filepath),
        os.path.join("/app", filepath),
        filepath,
    ]

    full_path = None
    for candidate in candidates:
        logger.info(f"Trying PDF path: {candidate} — exists: {os.path.exists(candidate)}")
        if os.path.exists(candidate) and os.path.getsize(candidate) > 100:
            full_path = candidate
            break

    if not full_path:
        logger.error(f"PDF not found. Tried: {candidates}")
        await query.message.reply_text(
            "Sorry, the file could not be found on the server. Please contact support."
        )
        return

    filename = os.path.basename(full_path)
    logger.info(f"Sending PDF: {full_path} ({os.path.getsize(full_path)} bytes)")

    with open(full_path, "rb") as f:
        await query.message.reply_document(
            document=f,
            filename=filename,
            caption=caption,
        )
    await query.message.reply_text(
        "You can go back to lessons or return to the main menu:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("Back to Lessons", callback_data="lessons")],
            [InlineKeyboardButton("Back to Menu", callback_data="menu")],
        ]),
    )


# ─── Quiz ──────────────────────────────────────────────────────────────────────
async def quiz_start_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data["quiz_index"] = 0
    context.user_data["quiz_score"] = 0
    await send_quiz_question(query.message, context, edit=False)
    return QUIZ_QUESTION


async def send_quiz_question(message, context, edit=False):
    idx = context.user_data.get("quiz_index", 0)
    q = QUIZ[idx]
    total = len(QUIZ)
    text = (
        f"Question {idx + 1} of {total}\n\n"
        f"{q['question']}"
    )
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(f"{i + 1}. {opt}", callback_data=f"quiz_ans_{i}")]
        for i, opt in enumerate(q["options"])
    ])
    if edit:
        await message.edit_text(text, reply_markup=keyboard)
    else:
        await message.reply_text(text, reply_markup=keyboard)


async def quiz_answer_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    idx = context.user_data.get("quiz_index", 0)
    score = context.user_data.get("quiz_score", 0)
    q = QUIZ[idx]
    chosen = int(query.data.split("_")[-1])
    correct = q["answer"]

    if chosen == correct:
        score += 1
        context.user_data["quiz_score"] = score
        result_line = "Correct!"
    else:
        result_line = f"Not quite. The correct answer was: {q['options'][correct]}"

    explanation = q["explanation"]
    feedback = f"{result_line}\n\n{explanation}"

    idx += 1
    context.user_data["quiz_index"] = idx

    if idx < len(QUIZ):
        keyboard = InlineKeyboardMarkup(
            [[InlineKeyboardButton("Next Question", callback_data="quiz_next")]]
        )
        await query.edit_message_text(feedback, reply_markup=keyboard)
        return QUIZ_QUESTION
    else:
        total = len(QUIZ)
        pct = int((score / total) * 100)
        if pct == 100:
            verdict = "Perfect score. Excellent work!"
        elif pct >= 70:
            verdict = "Good result. Keep studying and you will master this."
        elif pct >= 40:
            verdict = "A decent start. Review the lessons and try again."
        else:
            verdict = "There is room to improve. Go through the lessons and give it another try."

        summary = (
            f"{feedback}\n\n"
            f"Quiz complete!\n"
            f"Your score: {score} out of {total} ({pct}%)\n\n"
            f"{verdict}"
        )
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("Try Again", callback_data="quiz_start")],
            [InlineKeyboardButton("Back to Menu", callback_data="menu")],
        ])
        await query.edit_message_text(summary, reply_markup=keyboard)
        return ConversationHandler.END


async def quiz_next_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await send_quiz_question(query.message, context, edit=True)
    return QUIZ_QUESTION


# ─── FAQ ───────────────────────────────────────────────────────────────────────
async def faq_list_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = InlineKeyboardMarkup(
        [[InlineKeyboardButton(f"{i + 1}. {item['q']}", callback_data=f"faq_{i}")]
         for i, item in enumerate(FAQ)]
        + [[InlineKeyboardButton("Back to Menu", callback_data="menu")]]
    )
    await query.edit_message_text(
        "Questions and Answers\n\nSelect a question to see the answer:",
        reply_markup=keyboard,
    )


async def faq_item_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    idx = int(query.data.split("_")[-1])
    item = FAQ[idx]
    text = f"{item['q']}\n\n{item['a']}"
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("Back to Questions", callback_data="faq_list")],
        [InlineKeyboardButton("Back to Menu", callback_data="menu")],
    ])
    await query.edit_message_text(text, reply_markup=keyboard)


# ─── Glossary ──────────────────────────────────────────────────────────────────
async def glossary_list_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = InlineKeyboardMarkup(
        [[InlineKeyboardButton(term, callback_data=f"gloss_{i}")]
         for i, (term, _) in enumerate(GLOSSARY)]
        + [[InlineKeyboardButton("Back to Menu", callback_data="menu")]]
    )
    await query.edit_message_text(
        "Trader's Glossary\n\nSelect a term to see its definition:",
        reply_markup=keyboard,
    )


async def glossary_item_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    idx = int(query.data.split("_")[-1])
    term, definition = GLOSSARY[idx]
    text = f"{term}\n\n{definition}"
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("Back to Glossary", callback_data="glossary_list")],
        [InlineKeyboardButton("Back to Menu", callback_data="menu")],
    ])
    await query.edit_message_text(text, reply_markup=keyboard)


# ─── Contact ───────────────────────────────────────────────────────────────────
async def contact_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    text = (
        "Contact Us\n\n"
        f"For questions, mentorship, or partnership inquiries, reach out via Telegram: {CONTACT_USERNAME}\n\n"
        "We are here to help you grow as a trader."
    )
    await query.edit_message_text(text, reply_markup=back_to_menu_keyboard())


# ─── Command handlers for bot menu ────────────────────────────────────────────
async def cmd_lessons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("Lesson 1 — Introduction to Trading", callback_data="pdf_1")],
        [InlineKeyboardButton("Lesson 2 — Technical Analysis", callback_data="pdf_2")],
        [InlineKeyboardButton("Lesson 3 — Risk Management", callback_data="pdf_3")],
        [InlineKeyboardButton("Back to Menu", callback_data="menu")],
    ])
    await update.message.reply_text(
        "Trading Lessons\n\nSelect a lesson to download it as a PDF:",
        reply_markup=keyboard,
    )


async def cmd_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["quiz_index"] = 0
    context.user_data["quiz_score"] = 0
    await send_quiz_question(update.message, context, edit=False)
    return QUIZ_QUESTION


async def cmd_faq(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = InlineKeyboardMarkup(
        [[InlineKeyboardButton(f"{i + 1}. {item['q']}", callback_data=f"faq_{i}")]
         for i, item in enumerate(FAQ)]
        + [[InlineKeyboardButton("Back to Menu", callback_data="menu")]]
    )
    await update.message.reply_text(
        "Questions and Answers\n\nSelect a question to see the answer:",
        reply_markup=keyboard,
    )


async def cmd_glossary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = InlineKeyboardMarkup(
        [[InlineKeyboardButton(term, callback_data=f"gloss_{i}")]
         for i, (term, _) in enumerate(GLOSSARY)]
        + [[InlineKeyboardButton("Back to Menu", callback_data="menu")]]
    )
    await update.message.reply_text(
        "Trader's Glossary\n\nSelect a term to see its definition:",
        reply_markup=keyboard,
    )


async def cmd_contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "Contact Us\n\n"
        f"For questions, mentorship, or partnership inquiries, reach out via Telegram: {CONTACT_USERNAME}\n\n"
        "We are here to help you grow as a trader."
    )
    await update.message.reply_text(text, reply_markup=back_to_menu_keyboard())


async def cmd_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Welcome to AI Dennis Trading\n\nChoose a section below:",
        reply_markup=main_menu_keyboard(),
    )


# ─── Register bot commands in Telegram UI ─────────────────────────────────────
async def post_init(application):
    commands = [
        BotCommand("start", "Start the bot"),
        BotCommand("menu", "Show main menu"),
        BotCommand("lessons", "Trading lessons (PDF)"),
        BotCommand("quiz", "Test your knowledge"),
        BotCommand("faq", "Questions and answers"),
        BotCommand("glossary", "Trader's glossary"),
        BotCommand("contact", "Contact the mentor"),
    ]
    await application.bot.set_my_commands(commands)


# ─── Application setup ────────────────────────────────────────────────────────
def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN environment variable is not set.")

    app = Application.builder().token(TOKEN).post_init(post_init).build()

    quiz_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(quiz_start_callback, pattern="^quiz_start$"),
            CommandHandler("quiz", cmd_quiz),
        ],
        states={
            QUIZ_QUESTION: [
                CallbackQueryHandler(quiz_answer_callback, pattern="^quiz_ans_"),
                CallbackQueryHandler(quiz_next_callback, pattern="^quiz_next$"),
            ],
        },
        fallbacks=[CallbackQueryHandler(menu_callback, pattern="^menu$")],
        per_message=False,
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", cmd_menu))
    app.add_handler(CommandHandler("lessons", cmd_lessons))
    app.add_handler(CommandHandler("faq", cmd_faq))
    app.add_handler(CommandHandler("glossary", cmd_glossary))
    app.add_handler(CommandHandler("contact", cmd_contact))
    app.add_handler(quiz_conv)
    app.add_handler(CallbackQueryHandler(menu_callback, pattern="^menu$"))
    app.add_handler(CallbackQueryHandler(lessons_callback, pattern="^lessons$"))
    app.add_handler(CallbackQueryHandler(send_pdf_callback, pattern="^pdf_[123]$"))
    app.add_handler(CallbackQueryHandler(faq_list_callback, pattern="^faq_list$"))
    app.add_handler(CallbackQueryHandler(faq_item_callback, pattern="^faq_\\d+$"))
    app.add_handler(CallbackQueryHandler(glossary_list_callback, pattern="^glossary_list$"))
    app.add_handler(CallbackQueryHandler(glossary_item_callback, pattern="^gloss_\\d+$"))
    app.add_handler(CallbackQueryHandler(contact_callback, pattern="^contact$"))

    logger.info("AI Dennis Trading bot is starting...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
