import pdfplumber
import asyncio
import os
import re
import random

from aiogram import Bot, Dispatcher, F
from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery
)

TOKEN = "8725975307:AAGfTirDw87MlXcvSa7CthoNFOWyqFwiYdc"

bot = Bot(token=TOKEN)
dp = Dispatcher()

user_data = {}
user_score = {}


@dp.message(F.text == "/start")
async def start(message: Message):
    await message.answer("Salom 👋 PDF yuboring 📄")


def extract_text_from_pdf(path):
    text = ""
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text


def parse_tests(text):
    blocks = re.split(r'\n(?=\d+\.\s)', text)

    tests = []
    manual_mode = False

    for b in blocks:
        b = b.strip()
        if not b:
            continue

        answer = None
        match = re.search(r'Answer:\s*([A-D])', b)
        if match:
            answer = match.group(1)

        lines = b.split("\n")
        clean = []

        for line in lines:
            line = line.strip()

            if line.startswith("Answer:"):
                continue

            if answer and line.startswith(answer + ")"):
                line = "$" + line

            clean.append(line)

        if answer is None:
            manual_mode = True

        tests.append("\n".join(clean))

    return tests, manual_mode

def clean_test(text):
    return text.replace("$", "")


@dp.message(F.document)
async def handle_pdf(message: Message):
    doc = message.document

    if not doc.file_name.endswith(".pdf"):
        await message.answer("Faqat PDF ❗")
        return

    file = await bot.get_file(doc.file_id)
    path = file.file_path

    os.makedirs("files", exist_ok=True)
    save_path = f"files/{doc.file_name}"

    await bot.download_file(path, save_path)

    text = extract_text_from_pdf(save_path)
    text = text.replace("S)", "C)")
    tests, _ = parse_tests(text)

    random.shuffle(tests)

    user_data[message.from_user.id] = {
        "tests": tests,
        "index": 0
    }

    user_score[message.from_user.id] = 0

    first = clean_test(tests[0])

    await message.answer(
        f"1. {first}\n\nA / B / C / D yuboring"
    )


@dp.message(F.text.in_(["A", "B", "C", "D"]))
async def check_answer(message: Message):
    user_id = message.from_user.id

    data = user_data.get(user_id)
    if not data:
        return

    index = data["index"]
    tests = data["tests"]

    if index >= len(tests):
        score = user_score.get(user_id, 0)
        total = len(tests)
        await message.answer(f"🏁 Tugadi\n\n{score}/{total}")
        return

    test = tests[index]
    ans = message.text.strip().upper()

    # correct letter marked with leading $ in parse_tests
    correct_letter = None
    for line in test.splitlines():
        if line.startswith("$"):
            m = re.match(r'\$?\s*([A-D])\)', line.strip())
            if m:
                correct_letter = m.group(1)
            else:
                cleaned = clean_test(line).strip()
                if cleaned and cleaned[0].upper() in "ABCD":
                    correct_letter = cleaned[0].upper()
            break

    user_score.setdefault(user_id, 0)
    if correct_letter and ans == correct_letter:
        user_score[user_id] += 1
        await message.answer("✔ Tog'ri")
    else:
        if correct_letter:
            await message.answer(f"❌ Noto'g'ri\nTog'ri javob: {correct_letter}")
        else:
            await message.answer("❌ Noto'g'ri\nTog'ri javob topilmadi")

    user_data[user_id]["index"] += 1
    new_index = user_data[user_id]["index"]

    if new_index < len(tests):
        await message.answer(f"{new_index+1}. {clean_test(tests[new_index])}\nA / B / C / D")
    else:
        score = user_score.get(user_id, 0)
        total = len(tests)
        await message.answer(f"🏁 Tugadi\n\n{score}/{total}")

async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())