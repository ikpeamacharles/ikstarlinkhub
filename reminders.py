import asyncio
from datetime import datetime, timedelta
from database.db import get_expiring_vouchers, mark_reminder_sent

async def check_reminders(bot):
    while True:
        try:
            now = datetime.now()
            vouchers = get_expiring_vouchers()

            for row in vouchers:
                history_id, user_id, full_name, plan, code, expires_at, sent_3day, sent_1day = row
                expiry = datetime.strptime(expires_at, "%Y-%m-%d %H:%M:%S")
                days_left = (expiry - now).days

                # 3 day reminder
                if days_left <= 3 and days_left > 1 and not sent_3day:
                    try:
                        await bot.send_message(
                            user_id,
                            f"⚠️ Reminder: Your Starlink voucher expires in "
                            f"{days_left} days!\n\n"
                            f"📦 Plan: {plan}\n"
                            f"⏰ Expires: {expiry.strftime('%d %b %Y at %I:%M %p')}\n\n"
                            f"Tap /buy to renew your subscription before "
                            f"it expires! 🔄"
                        )
                        mark_reminder_sent(history_id, "3day")
                    except Exception:
                        pass

                # 1 day reminder
                if days_left <= 1 and days_left >= 0 and not sent_1day:
                    try:
                        await bot.send_message(
                            user_id,
                            f"🚨 URGENT: Your Starlink voucher expires "
                            f"{'today' if days_left == 0 else 'tomorrow'}!\n\n"
                            f"📦 Plan: {plan}\n"
                            f"⏰ Expires: {expiry.strftime('%d %b %Y at %I:%M %p')}\n\n"
                            f"Renew now to avoid losing internet access!\n"
                            f"Tap /buy to renew 🔄"
                        )
                        mark_reminder_sent(history_id, "1day")
                    except Exception:
                        pass

        except Exception as e:
            print(f"Reminder error: {e}")

        # Check every 6 hours
        await asyncio.sleep(21600)