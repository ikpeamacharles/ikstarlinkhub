import asyncio
from datetime import datetime, timedelta

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message, CallbackQuery,
    InlineKeyboardMarkup, InlineKeyboardButton
)

from config import BOT_TOKEN, ADMIN_ID
from database.db import (
    create_tables, add_voucher, get_voucher,
    mark_used, count_vouchers,
    save_pending_payment, get_pending_payment,
    delete_pending_payment, get_all_pending_payments,
    save_user_history, get_all_user_history
)
from reminders import check_reminders

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

admin_state = {}
user_state = {}

PLAN_DAYS = {
    "1month": 30,
    "3months": 90,
    "6months": 180,
}


# ─── KEYBOARDS ────────────────────────────────────────

def plans_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="1️⃣ 1 Month - ₦25,000", callback_data="plan_1month")],
        [InlineKeyboardButton(text="2️⃣ 3 Months - ₦45,000", callback_data="plan_3months")],
        [InlineKeyboardButton(text="3️⃣ 6 Months - ₦65,000", callback_data="plan_6months")],
    ])

def admin_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Add Quick Voucher", callback_data="admin_addvoucher")],
        [InlineKeyboardButton(text="📦 Add Bulk Vouchers", callback_data="admin_bulkvoucher")],
        [InlineKeyboardButton(text="📊 View Stock", callback_data="admin_stock")],
        [InlineKeyboardButton(text="📋 Pending Payments", callback_data="admin_pending")],
        [InlineKeyboardButton(text="👥 User History", callback_data="admin_users")],
    ])

def add_voucher_plan_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="1 Month", callback_data="addplan_1month")],
        [InlineKeyboardButton(text="3 Months", callback_data="addplan_3months")],
        [InlineKeyboardButton(text="6 Months", callback_data="addplan_6months")],
        [InlineKeyboardButton(text="⬅️ Back", callback_data="admin_back")],
    ])

def approve_keyboard(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Approve", callback_data=f"approve_{user_id}"),
            InlineKeyboardButton(text="❌ Reject", callback_data=f"reject_{user_id}"),
        ]
    ])

def back_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Back", callback_data="admin_back")]
    ])


# ─── /start ───────────────────────────────────────────
@dp.message(CommandStart())
async def start_handler(message: Message):
    await message.answer(
        "👋 Welcome to IK Starlink Hub!\n\n"
        "We provide fast and reliable internet "
        "access via Starlink.\n\n"
        "Use the commands below:\n"
        "/plans - View available plans\n"
        "/buy - Purchase a voucher"
    )


# ─── /plans ───────────────────────────────────────────
@dp.message(Command("plans"))
async def plans_handler(message: Message):
    await message.answer(
        "📶 Available Starlink Plans:\n\n"
        "Tap a plan below to purchase:",
        reply_markup=plans_keyboard()
    )


# ─── /buy ─────────────────────────────────────────────
@dp.message(Command("buy"))
async def buy_handler(message: Message):
    await message.answer(
        "🛒 Select the plan you want to purchase:",
        reply_markup=plans_keyboard()
    )


# ─── /admin ───────────────────────────────────────────
@dp.message(Command("admin"))
async def admin_handler(message: Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ You are not authorized.")
        return
    admin_state.pop(message.from_user.id, None)
    await message.answer(
        "👨‍💼 Admin Panel\n\nWhat would you like to do?",
        reply_markup=admin_keyboard()
    )


# ─── CUSTOMER: Plan selected ──────────────────────────
@dp.callback_query(F.data.startswith("plan_"))
async def plan_selected(callback: CallbackQuery):
    plan = callback.data.replace("plan_", "")
    prices = {
        "1month": ("1 Month", "₦25,000"),
        "3months": ("3 Months", "₦45,000"),
        "6months": ("6 Months", "₦65,000"),
    }
    plan_name, price = prices[plan]
    user_state[callback.from_user.id] = f"awaiting_payment:{plan}"
    await callback.message.edit_text(
        f"✅ You selected: {plan_name} - {price}\n\n"
        f"Please make payment to:\n\n"
        f"🏦 Bank: Opay\n"
        f"💳 Account: 7041743501\n"
        f"👤 Name: Ikpeama Kosisochukwu\n"
        f"💰 Amount: {price}\n\n"
        f"After payment, send a screenshot of your "
        f"payment receipt here."
    )
    await callback.answer()


# ─── ADMIN: Add Quick Voucher ─────────────────────────
@dp.callback_query(F.data == "admin_addvoucher")
async def admin_addvoucher(callback: CallbackQuery):
    await callback.message.edit_text(
        "➕ Add Quick Voucher\n\n"
        "Which plan is this voucher for?",
        reply_markup=add_voucher_plan_keyboard()
    )
    await callback.answer()


# ─── ADMIN: Plan selected for quick voucher ───────────
@dp.callback_query(F.data.startswith("addplan_"))
async def admin_plan_selected(callback: CallbackQuery):
    plan = callback.data.replace("addplan_", "")
    admin_state[callback.from_user.id] = f"adding_voucher:{plan}"
    await callback.message.edit_text(
        f"➕ Adding voucher for: {plan}\n\n"
        f"Now type and send the voucher code:"
    )
    await callback.answer()


# ─── ADMIN: Add Bulk Vouchers ─────────────────────────
@dp.callback_query(F.data == "admin_bulkvoucher")
async def admin_bulkvoucher(callback: CallbackQuery):
    admin_state[callback.from_user.id] = "bulk_adding"
    await callback.message.edit_text(
        "📦 Add Bulk Vouchers\n\n"
        "Paste your voucher codes in this format:\n\n"
        "1month: CODE1, CODE2, CODE3\n"
        "3months: CODE4, CODE5\n"
        "6months: CODE6, CODE7\n\n"
        "Just paste and send!"
    )
    await callback.answer()


# ─── ADMIN: View Stock ────────────────────────────────
@dp.callback_query(F.data == "admin_stock")
async def admin_stock(callback: CallbackQuery):
    one = count_vouchers("1month")
    three = count_vouchers("3months")
    six = count_vouchers("6months")

    def status(count):
        if count == 0:
            return "🔴"
        elif count <= 5:
            return "🟡"
        else:
            return "🟢"

    await callback.message.edit_text(
        f"📊 Current Voucher Stock:\n\n"
        f"{status(one)} 1 Month: {one} voucher(s)\n"
        f"{status(three)} 3 Months: {three} voucher(s)\n"
        f"{status(six)} 6 Months: {six} voucher(s)\n\n"
        f"🟢 Good  🟡 Low (≤5)  🔴 Empty",
        reply_markup=back_keyboard()
    )
    await callback.answer()


# ─── ADMIN: Pending Payments ──────────────────────────
@dp.callback_query(F.data == "admin_pending")
async def admin_pending(callback: CallbackQuery):
    pending = get_all_pending_payments()
    if not pending:
        await callback.message.edit_text(
            "📋 No pending payments at the moment.",
            reply_markup=back_keyboard()
        )
        await callback.answer()
        return

    text = "📋 Pending Payments:\n\n"
    for user_id, full_name, username, plan in pending:
        text += (
            f"👤 {full_name} (@{username})\n"
            f"📦 Plan: {plan}\n"
            f"🆔 ID: {user_id}\n\n"
        )
    await callback.message.edit_text(
        text,
        reply_markup=back_keyboard()
    )
    await callback.answer()


# ─── ADMIN: User History ──────────────────────────────
@dp.callback_query(F.data == "admin_users")
async def admin_users(callback: CallbackQuery):
    history = get_all_user_history()
    if not history:
        await callback.message.edit_text(
            "👥 No user history yet.",
            reply_markup=back_keyboard()
        )
        await callback.answer()
        return

    text = "👥 User History:\n\n"
    for user_id, full_name, username, plan, code, purchased_at, expires_at in history:
        # Check if expired
        expiry = datetime.strptime(expires_at, "%Y-%m-%d %H:%M:%S")
        now = datetime.now()
        days_left = (expiry - now).days
        if days_left < 0:
            status = "🔴 Expired"
        elif days_left <= 3:
            status = f"🟡 Expires in {days_left} day(s)"
        else:
            status = f"🟢 Active ({days_left} days left)"

        text += (
            f"👤 {full_name} (@{username})\n"
            f"📦 Plan: {plan}\n"
            f"🔑 Code: {code}\n"
            f"📅 Bought: {purchased_at}\n"
            f"⏰ Expires: {expires_at}\n"
            f"Status: {status}\n\n"
        )

    await callback.message.edit_text(
        text,
        reply_markup=back_keyboard()
    )
    await callback.answer()


# ─── ADMIN: Back ──────────────────────────────────────
@dp.callback_query(F.data == "admin_back")
async def admin_back(callback: CallbackQuery):
    admin_state.pop(callback.from_user.id, None)
    await callback.message.edit_text(
        "👨‍💼 Admin Panel\n\nWhat would you like to do?",
        reply_markup=admin_keyboard()
    )
    await callback.answer()


# ─── ADMIN: Approve payment ───────────────────────────
@dp.callback_query(F.data.startswith("approve_"))
async def approve_payment(callback: CallbackQuery):
    customer_id = int(callback.data.replace("approve_", ""))
    pending = get_pending_payment(customer_id)
    if not pending:
        await callback.message.edit_text(
            "❌ No pending payment found for this user."
        )
        await callback.answer()
        return

    plan = pending[0]
    voucher = get_voucher(plan)
    if not voucher:
        await callback.answer(
            f"❌ No vouchers available for {plan}! "
            f"Add more first.", show_alert=True
        )
        return

    voucher_id, code = voucher
    mark_used(voucher_id)
    delete_pending_payment(customer_id)

    # Calculate purchase and expiry times
    purchased_at = datetime.now()
    days = PLAN_DAYS[plan]
    expires_at = purchased_at + timedelta(days=days)

    purchased_str = purchased_at.strftime("%Y-%m-%d %H:%M:%S")
    expires_str = expires_at.strftime("%Y-%m-%d %H:%M:%S")

    # Get customer info from pending
    from database.db import get_connection
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT full_name, username FROM pending_payments WHERE user_id=?",
        (customer_id,)
    )
    # Already deleted so use callback info
    conn.close()

    # Save to history
    save_user_history(
        customer_id,
        str(customer_id),
        "unknown",
        plan,
        code,
        purchased_str,
        expires_str
    )

    # Send voucher to customer
    await bot.send_message(
        customer_id,
        f"🎉 Payment Approved!\n\n"
        f"Here is your voucher code:\n\n"
        f"🔑 {code}\n\n"
        f"📦 Plan: {plan}\n"
        f"📅 Purchased: {purchased_at.strftime('%d %b %Y at %I:%M %p')}\n"
        f"⏰ Expires: {expires_at.strftime('%d %b %Y at %I:%M %p')}\n\n"
        f"Thank you for choosing IK Starlink Hub!\n"
        f"Enjoy your internet! 🌐"
    )

    remaining = count_vouchers(plan)
    low_stock_msg = ""
    if remaining <= 5:
        low_stock_msg = (
            f"\n\n⚠️ LOW STOCK ALERT!\n"
            f"Only {remaining} voucher(s) left for {plan}!\n"
            f"Please add more vouchers."
        )

    await callback.message.edit_text(
        f"✅ Voucher sent to customer!\n"
        f"Code: {code}\n"
        f"Plan: {plan}\n"
        f"Purchased: {purchased_str}\n"
        f"Expires: {expires_str}\n"
        f"Remaining stock: {remaining}"
        f"{low_stock_msg}"
    )
    await callback.answer()


# ─── ADMIN: Reject payment ────────────────────────────
@dp.callback_query(F.data.startswith("reject_"))
async def reject_payment(callback: CallbackQuery):
    customer_id = int(callback.data.replace("reject_", ""))
    delete_pending_payment(customer_id)
    await bot.send_message(
        customer_id,
        f"❌ Your payment could not be verified.\n\n"
        f"Please check and try again or contact support."
    )
    await callback.message.edit_text(
        "❌ Payment rejected and customer notified."
    )
    await callback.answer()


# ─── Handle all text and photo messages ───────────────
@dp.message(F.text | F.photo)
async def message_handler(message: Message):
    user_id = message.from_user.id
    a_state = admin_state.get(user_id)
    u_state = user_state.get(user_id)

    # ── Admin: Quick voucher ──
    if a_state and a_state.startswith("adding_voucher:"):
        plan = a_state.split(":")[1]
        code = message.text.strip()
        add_voucher(code, plan)
        remaining = count_vouchers(plan)
        admin_state.pop(user_id, None)
        await message.answer(
            f"✅ Voucher added!\n"
            f"Code: {code}\n"
            f"Plan: {plan}\n"
            f"Total stock for {plan}: {remaining}",
            reply_markup=admin_keyboard()
        )
        return

    # ── Admin: Bulk voucher ──
    if a_state == "bulk_adding":
        lines = message.text.strip().split("\n")
        lines = [l.strip() for l in lines if l.strip()]
        allowed_plans = ["1month", "3months", "6months"]
        results = {}
        errors = []

        for line in lines:
            if ":" not in line:
                continue
            plan_part, codes_part = line.split(":", 1)
            plan = plan_part.strip().lower()
            if plan not in allowed_plans:
                errors.append(f"⚠️ Invalid plan '{plan}' — skipped")
                continue
            codes = [c.strip() for c in codes_part.split(",") if c.strip()]
            if not codes:
                continue
            for code in codes:
                add_voucher(code, plan)
            results[plan] = codes

        admin_state.pop(user_id, None)

        if not results:
            await message.answer(
                "❌ No vouchers were added.\n\n"
                "Format:\n"
                "1month: CODE1, CODE2\n"
                "3months: CODE3\n"
                "6months: CODE4",
                reply_markup=admin_keyboard()
            )
            return

        summary = "✅ Bulk vouchers added!\n\n"
        for plan, codes in results.items():
            remaining = count_vouchers(plan)
            summary += (
                f"📦 {plan}:\n"
                f"Added: {len(codes)} code(s)\n"
                f"Total stock: {remaining}\n\n"
            )
        if errors:
            summary += "⚠️ Issues:\n" + "\n".join(errors)

        await message.answer(summary, reply_markup=admin_keyboard())
        return

    # ── Customer: Payment proof ──
    if u_state and u_state.startswith("awaiting_payment:"):
        plan = u_state.split(":")[1]
        if message.photo:
            full_name = message.from_user.full_name
            username = message.from_user.username or "No username"
            save_pending_payment(user_id, username, full_name, plan)
            user_state.pop(user_id, None)

            await bot.send_message(
                ADMIN_ID,
                f"💰 NEW PAYMENT RECEIVED!\n\n"
                f"👤 Name: {full_name}\n"
                f"🔖 Username: @{username}\n"
                f"🆔 User ID: {user_id}\n"
                f"📦 Plan: {plan}",
                reply_markup=approve_keyboard(user_id)
            )
            await bot.forward_message(
                ADMIN_ID,
                message.chat.id,
                message.message_id
            )
            await message.answer(
                "✅ Payment proof received!\n\n"
                "Our team will verify and send your "
                "voucher shortly. Thank you! 🙏"
            )
        else:
            await message.answer(
                "📸 Please send a screenshot/photo "
                "of your payment receipt."
            )
        return


# ─── main ─────────────────────────────────────────────
async def main():
    create_tables()
    print("Bot is running...")
    asyncio.create_task(check_reminders(bot))
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())