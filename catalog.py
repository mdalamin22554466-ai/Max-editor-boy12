"""ক্যাটাগরি বোতাম মেনু ও কন্টেন্ট সার্চ। সবাই ফ্রিতে ব্যবহার করতে পারে।"""
import time

from aiogram import F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from config import config
from db import db
from filters import bn_digits, search_rank

router = Router()
ADMIN = F.from_user.id == config.admin_id
PRIVATE = F.chat.type == "private"
PAGE, MAX_BODY, MAX_CATEGORIES = 8, 3500, 40


def button(text: str, data: str):
    return InlineKeyboardButton(text=text, callback_data=data)


def home_markup():
    return InlineKeyboardMarkup(inline_keyboard=[
        [button("📂 ক্যাটাগরি", "cat:home"), button("🔎 সার্চ", "cat:search")],
        [button("❓ প্রশ্নোত্তর", "faq:menu"), button("💬 মতামত", "fb:info")]])


def categories_view():
    rows = db.execute(
        "SELECT c.id, c.name, COUNT(t.id) FROM categories c "
        "LEFT JOIN content t ON t.cat_id=c.id GROUP BY c.id ORDER BY c.name LIMIT ?",
        (MAX_CATEGORIES,)).fetchall()
    if not rows:
        return "এখনো কোনো ক্যাটাগরি নেই।", home_markup()
    keys = [[button(f"📁 {name} ({bn_digits(n)})", f"cat:{cid}:0")] for cid, name, n in rows]
    keys.append([button("🏠 মেনু", "cat:menu")])
    return "📂 ক্যাটাগরি বেছে নিন:", InlineKeyboardMarkup(inline_keyboard=keys)


def items_view(cat_id: int, page: int):
    cat = db.execute("SELECT name FROM categories WHERE id=?", (cat_id,)).fetchone()
    if not cat:
        return None
    total = db.execute("SELECT COUNT(*) FROM content WHERE cat_id=?", (cat_id,)).fetchone()[0]
    page = max(0, min(page, max(0, (total - 1) // PAGE)))
    rows = db.execute("SELECT id, title FROM content WHERE cat_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
                      (cat_id, PAGE, page * PAGE)).fetchall()
    keys = [[button(title[:60], f"item:{i}")] for i, title in rows]
    nav = []
    if page > 0:
        nav.append(button("⬅️ আগে", f"cat:{cat_id}:{page - 1}"))
    if (page + 1) * PAGE < total:
        nav.append(button("পরে ➡️", f"cat:{cat_id}:{page + 1}"))
    if nav:
        keys.append(nav)
    keys.append([button("📂 ক্যাটাগরি", "cat:home")])
    text = f"📁 {cat[0]}" + ("" if total else "\n\nএখনো কিছু নেই।")
    return text, InlineKeyboardMarkup(inline_keyboard=keys)


def item_view(item_id: int):
    row = db.execute("SELECT cat_id, title, body, link FROM content WHERE id=?",
                     (item_id,)).fetchone()
    if not row:
        return None
    cat_id, title, body, link = row
    keys = []
    if link:
        keys.append([InlineKeyboardButton(text="🔗 খুলুন", url=link)])
    keys.append([button("⬅️ ফিরে যান", f"cat:{cat_id}:0")])
    return f"📌 {title}\n\n{body}"[:4000], InlineKeyboardMarkup(inline_keyboard=keys)


async def show(query: CallbackQuery, view):
    """বর্তমান মেসেজ বদলে দেখায়; না পারলে নতুন মেসেজ পাঠায়।"""
    await query.answer()
    if not isinstance(query.message, Message):  # খুব পুরনো মেসেজ হলে বদলানো যায় না
        return
    text, markup = view
    try:
        await query.message.edit_text(text, reply_markup=markup)
    except TelegramAPIError:
        await query.message.answer(text, reply_markup=markup)


@router.message(CommandStart())
@router.message(Command("menu"))
async def start(message: Message):
    if message.chat.type == "private" and message.from_user:
        db.execute("INSERT OR IGNORE INTO users VALUES(?)", (message.from_user.id,))
    hint = "\n\n🔧 অ্যাডমিন প্যানেল: /panel" if (
        message.from_user and message.from_user.id == config.admin_id
        and message.chat.type == "private") else ""
    await message.answer(
        "👋 স্বাগতম! সব ফিচার সবার জন্য সম্পূর্ণ ফ্রি।\n"
        "নিচের বোতাম থেকে বেছে নিন, অথবা লিখুন: /search শব্দ" + hint,
        reply_markup=home_markup())


@router.message(Command("myid"), PRIVATE)
async def my_id(message: Message):
    await message.answer(f"আপনার আইডি: {message.from_user.id}")


@router.callback_query(F.data.startswith("cat:"))
async def on_category(query: CallbackQuery):
    parts = query.data.split(":")
    key = parts[1]
    if key == "menu":
        return await show(query, ("কী করতে চান?", home_markup()))
    if key == "home":
        return await show(query, categories_view())
    if key == "search":
        await query.answer()
        if query.message:
            await query.message.answer("খুঁজতে লিখুন:\n/search শব্দ")
        return
    try:
        view = items_view(int(key), int(parts[2]) if len(parts) > 2 else 0)
    except ValueError:
        view = None
    await show(query, view or ("এই ক্যাটাগরিটি আর নেই।", home_markup()))


@router.callback_query(F.data.startswith("item:"))
async def on_item(query: CallbackQuery):
    try:
        view = item_view(int(query.data.split(":")[1]))
    except ValueError:
        view = None
    await show(query, view or ("কন্টেন্টটি আর নেই।", home_markup()))


@router.message(Command("search", "find"))
async def search(message: Message, command: CommandObject):
    text = (command.args or "").strip()[:100]
    if not text:
        return await message.reply("ব্যবহার: /search শব্দ")
    rows = db.execute("SELECT t.id, t.title, t.body, c.name FROM content t "
                      "JOIN categories c ON c.id=t.cat_id").fetchall()
    ids = search_rank(rows, text)[:10]
    if not ids:
        return await message.reply("কিছু পাওয়া যায়নি। অন্য শব্দে চেষ্টা করুন, অথবা ক্যাটাগরি দেখুন।",
                                   reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                                       [button("📂 ক্যাটাগরি", "cat:home")]]))
    titles = {r[0]: r[1] for r in rows}
    keys = [[button(titles[i][:60], f"item:{i}")] for i in ids]
    await message.reply(f"🔎 {bn_digits(len(ids))}টি ফল পাওয়া গেছে:",
                        reply_markup=InlineKeyboardMarkup(inline_keyboard=keys))


# ---------- অ্যাডমিন: কন্টেন্ট ব্যবস্থাপনা ----------

@router.message(Command("addcat"), ADMIN, PRIVATE)
async def add_category(message: Message, command: CommandObject):
    name = (command.args or "").strip()[:40]
    if not name:
        return await message.answer("ব্যবহার: /addcat নাম")
    cur = db.execute("INSERT OR IGNORE INTO categories(name) VALUES(?)", (name,))
    await message.answer("✅ যোগ হয়েছে।" if cur.rowcount else "এই ক্যাটাগরি আগেই আছে।")


@router.message(Command("delcat"), ADMIN, PRIVATE)
async def del_category(message: Message, command: CommandObject):
    args = (command.args or "").strip()
    force = args.endswith(" force")
    name = args.removesuffix(" force").strip()
    row = db.execute("SELECT id FROM categories WHERE name=?", (name,)).fetchone()
    if not row:
        return await message.answer("ব্যবহার: /delcat নাম\nক্যাটাগরি পাওয়া যায়নি।")
    count = db.execute("SELECT COUNT(*) FROM content WHERE cat_id=?", (row[0],)).fetchone()[0]
    if count and not force:
        return await message.answer(
            f"এতে {bn_digits(count)}টি কন্টেন্ট আছে। সবসহ মুছতে লিখুন:\n/delcat {name} force")
    db.execute("DELETE FROM content WHERE cat_id=?", (row[0],))
    db.execute("DELETE FROM categories WHERE id=?", (row[0],))
    await message.answer("মুছে ফেলা হয়েছে।")


@router.message(Command("addcontent"), ADMIN, PRIVATE)
async def add_content(message: Message, command: CommandObject):
    parts = [p.strip() for p in (command.args or "").split("|", 3)]
    if len(parts) < 3 or not all(parts[:3]):
        return await message.answer(
            "ব্যবহার:\n/addcontent ক্যাটাগরি | শিরোনাম | বিবরণ | https://লিংক\n"
            "(লিংক ঐচ্ছিক। ক্যাটাগরি না থাকলে নিজে তৈরি হবে।)")
    category, title, body = parts[:3]
    link = parts[3] if len(parts) == 4 else ""
    if link and not link.startswith(("https://", "http://")):
        return await message.answer("লিংক অবশ্যই https:// দিয়ে শুরু হতে হবে।")
    if len(body) > MAX_BODY:
        return await message.answer(f"বিবরণ সর্বোচ্চ {MAX_BODY} অক্ষরের হতে পারে।")
    db.execute("INSERT OR IGNORE INTO categories(name) VALUES(?)", (category[:40],))
    cat_id = db.execute("SELECT id FROM categories WHERE name=?", (category[:40],)).fetchone()[0]
    cur = db.execute("INSERT INTO content(cat_id,title,body,link,created) VALUES(?,?,?,?,?)",
                     (cat_id, title[:100], body, link, time.time()))
    await message.answer(f"✅ যোগ হয়েছে, আইডি {cur.lastrowid}।")


@router.message(Command("delcontent"), ADMIN, PRIVATE)
async def del_content(message: Message, command: CommandObject):
    cur = db.execute("DELETE FROM content WHERE id=?", ((command.args or "").strip(),))
    await message.answer("মুছে ফেলা হয়েছে।" if cur.rowcount else "আইডি পাওয়া যায়নি।")


@router.message(Command("contents"), ADMIN, PRIVATE)
async def list_content(message: Message, command: CommandObject):
    name = (command.args or "").strip()
    sql = ("SELECT t.id, c.name, t.title FROM content t JOIN categories c ON c.id=t.cat_id "
           + ("WHERE c.name=? " if name else "") + "ORDER BY c.name, t.id LIMIT 60")
    rows = db.execute(sql, (name,) if name else ()).fetchall()
    await message.answer("\n".join(f"#{i} [{c}] {t}" for i, c, t in rows)[:4000] or "খালি।")
