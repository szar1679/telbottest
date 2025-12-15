import telebot
import requests
import sqlite3
import datetime
from telebot.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    InlineQueryResultArticle,
    InputTextMessageContent,
)


token = "8449113977:AAFb9AAWGdPBE_3ajYe1dkzQKGRVMvDmh5g"
OMDB_API_KEY = "c769213b"
OMDB_API_BASE_URL = "http://www.omdbapi.com/"

DATABASE_NAME = "content_cache.db"


def adapt_datetime(dt):
    return dt.isoformat().encode("utf8")


def convert_datetime(s):
    return datetime.datetime.fromisoformat(s.decode("utf8"))


sqlite3.register_adapter(datetime.datetime, adapt_datetime)
sqlite3.register_converter("DATETIME", convert_datetime)


def init_db():
    conn = None
    try:
        conn = sqlite3.connect(DATABASE_NAME, detect_types=sqlite3.PARSE_DECLTYPES)
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS content_cache (
                imdb_id TEXT PRIMARY KEY,
                title TEXT,
                year TEXT,
                poster TEXT,
                item_type TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """
        )
        conn.commit()
    except sqlite3.Error as e:
        print(f"Database error: {e}")
    finally:
        if conn:
            conn.close()


def get_content_by_imdb_id_from_cache(imdb_id):
    conn = None
    try:
        conn = sqlite3.connect(DATABASE_NAME, detect_types=sqlite3.PARSE_DECLTYPES)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT imdb_id, title, year, poster, item_type FROM content_cache WHERE imdb_id = ?",
            (imdb_id,),
        )
        return cursor.fetchone()
    except sqlite3.Error as e:
        print(f"Database read error: {e}")
        return None
    finally:
        if conn:
            conn.close()


def search_content_by_title_from_cache(query_text):
    conn = None
    try:
        conn = sqlite3.connect(DATABASE_NAME, detect_types=sqlite3.PARSE_DECLTYPES)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT imdb_id, title, year, poster, item_type FROM content_cache WHERE title LIKE ? COLLATE NOCASE LIMIT 5",
            (f"%{query_text}%",),
        )
        return cursor.fetchall()
    except sqlite3.Error as e:
        print(f"Database search by title error: {e}")
        return []
    finally:
        if conn:
            conn.close()


def add_content_to_cache(imdb_id, title, year, poster, item_type):
    conn = None
    try:
        conn = sqlite3.connect(DATABASE_NAME, detect_types=sqlite3.PARSE_DECLTYPES)
        cursor = conn.cursor()
        print(".......")
        cursor.execute(
            """
            INSERT OR REPLACE INTO content_cache (imdb_id, title, year, poster, item_type, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
        """,
            (
                imdb_id,
                title,
                year,
                poster,
                item_type,
                datetime.datetime.now(),
            ),
        )
        print(cursor)
        conn.commit()
    except sqlite3.Error as e:
        print(f"Database write error: {e}")
        pass
    finally:
        if conn:
            conn.close()


bot = telebot.TeleBot(token)


def escape_markdown_v2(text: str) -> str:
    special_chars = "_*[]()~`>#+-=|{}.!"
    for char in special_chars:
        text = text.replace(char, f"\\{char}")
    return text


def gen_markup_custom():
    markup = InlineKeyboardMarkup()

    markup.add(
        InlineKeyboardButton("دکمه 1", callback_data="btn1"),
        InlineKeyboardButton("دکمه 2", callback_data="btn2"),
    )

    markup.add(
        InlineKeyboardButton("دکمه 3", callback_data="btn3"),
        InlineKeyboardButton("دکمه 4", callback_data="btn4"),
    )

    markup.add(
        InlineKeyboardButton("دکمه 5", callback_data="btn5"),
        InlineKeyboardButton("دکمه 6", callback_data="btn6"),
    )

    markup.add(InlineKeyboardButton("دکمه 7", callback_data="btn7"))

    return markup


@bot.message_handler(commands=["start"])
def send_welcome(message):
    bot.reply_to(
        message,
        "به ربات سریال بلاگ خوش آمدید :\n برای سرچ مستقیم میتوانید کد IMDb فیلم یا سریال انتخابی خود را به صورت :\n`@test202202t\\_bot` `IMDb\\_code`",
        reply_markup=gen_markup_custom(),
        parse_mode="MarkdownV2",
    )


@bot.inline_handler(lambda query: True)
def query_text(inline_query):
    query = inline_query.query.strip()
    results = []
    if not query or len(query) < 3:
        results.append(
            InlineQueryResultArticle(
                id="initial_tip",
                title="حداقل 3 حرف برای جستجو وارد کنید...",
                input_message_content=InputTextMessageContent(
                    message_text="لطفا حداقل 3 حرف از نام فیلم/سریال یا کد IMDb \\(مثال: `imdb\\_tt0133093`\\) را وارد کنید\\.",
                    parse_mode="MarkdownV2",
                ),
                description=escape_markdown_v2("مثال: The Matrix یا imdb_tt0133093"),
            )
        )
        bot.answer_inline_query(inline_query.id, results, cache_time=10)
        return

    items_from_cache = []

    if query.lower().startswith("tt"):
        cached_item = get_content_by_imdb_id_from_cache(query)
        if cached_item:
            items_from_cache.append(cached_item)
    else:
        cached_items = search_content_by_title_from_cache(query)
        if cached_items:
            items_from_cache.extend(cached_items)

    if items_from_cache:
        for item_data in items_from_cache:
            (
                imdb_id,
                title,
                year,
                poster,
                item_type,
            ) = item_data

            escaped_title_for_display = escape_markdown_v2(title)
            escaped_year_for_display = escape_markdown_v2(year)
            escaped_item_type_for_display = escape_markdown_v2(item_type)

            description = f"year: {escaped_year_for_display} \\| type: {escaped_item_type_for_display}"
            message_content_text = (
                f"*{escaped_title_for_display}* \\({escaped_year_for_display}\\)\n"
                f"type: {escaped_item_type_for_display}\n"
                f"IMDb ID: `{escape_markdown_v2(imdb_id)}`\n"
            )

            message_content_text += f"\n\n {escape_markdown_v2("IMDb link : (https://www.imdb.com/title/{imdb_id}/)")}"

            results.append(
                InlineQueryResultArticle(
                    id=imdb_id,
                    title=f"{escaped_title_for_display} \\({escaped_year_for_display}\\) (Cached)",
                    input_message_content=InputTextMessageContent(
                        message_text=message_content_text,
                        parse_mode="MarkdownV2",
                    ),
                    description=description,
                    thumbnail_url=(poster if poster and poster != "N/A" else None),
                )
            )
        bot.answer_inline_query(inline_query.id, results, cache_time=10)
        return

    ####################

    print(query)
    if query.lower().startswith("tt") and len(query) >= 7:
        params = {"i": query, "apikey": OMDB_API_KEY}
    else:
        params = {"s": query, "apikey": OMDB_API_KEY}

    try:
        response = requests.get(OMDB_API_BASE_URL, params=params)
        data = response.json()

        if data["Response"] == "True":
            if "Search" in data:
                items = data["Search"]
            else:
                items = [data]
            # print(items)
            for item in items[:5]:
                title = item.get("Title", "N/A")
                year = item.get("Year", "N/A")
                imdb_id = item.get("imdbID", "N/A")
                item_type = item.get("Type", "N/A")
                poster = item.get("Poster", "")
                add_content_to_cache(
                    imdb_id,
                    title,
                    year,
                    poster,
                    item_type,
                )

                escaped_title_for_display = escape_markdown_v2(title)
                escaped_year_for_display = escape_markdown_v2(year)

                description = f"year: {escape_markdown_v2(year)} | type: {escape_markdown_v2(item_type)}\nIMDb ID: {escape_markdown_v2(imdb_id)}"

                message_content_text = (
                    f"*{escape_markdown_v2(title)}* \\({escape_markdown_v2(year)}\\)\n"
                    f"type: {escape_markdown_v2(item_type)}\n"
                    f"IMDb ID: `{escape_markdown_v2(imdb_id)}`\n"
                )

                if poster and poster != "N/A":
                    message_content_text += f"\n[پوستر]({poster})"

                results.append(
                    InlineQueryResultArticle(
                        id=imdb_id,
                        title=f"{escaped_title_for_display} \\({escaped_year_for_display}\\)",
                        input_message_content=InputTextMessageContent(
                            message_text=message_content_text,
                            parse_mode="MarkdownV2",
                        ),
                        description=description,
                        thumbnail_url=(poster if poster and poster != "N/A" else None),
                    )
                )

        else:
            print("OMDB API Response False")
            results.append(
                InlineQueryResultArticle(
                    id="no_results",
                    title="هیچ نتیجه‌ای یافت نشد.",
                    input_message_content=InputTextMessageContent(
                        message_text="متاسفانه فیلم یا سریالی با این مشخصات یافت نشد."
                    ),
                )
            )

    except Exception as e:
        print(e)

    try:
        bot.answer_inline_query(inline_query.id, results, cache_time=10)
    except Exception as e:
        print(f"Failed to answer inline query: {e}")


init_db()

bot.infinity_polling()
