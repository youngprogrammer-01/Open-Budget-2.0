from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from state import MyForm, AdminForm
from funktion import check_phone, normalize_phone
from sayt import vote

# Demo in-memory storage (use DB in production)
ADMIN_IDS: set[int] = set()
ADMIN_PHONES: set[str] = set()  # normalize_phone() format, e.g. +998991112233
ADMIN_IDS.add(6470924459)
ADMIN_PHONES.add("+998330437375")
TOTAL_VOTES = 0
TODAY_VOTES = 0
ADMIN_TASKS: dict[int, int] = {}  # admin_msg_id -> user_id

router = Router()

@router.message(Command("whoami"))
async def whoami(message: types.Message):
    await message.answer(f"Sizning user_id: {message.from_user.id}")

@router.message(Command("isadmin"))
async def isadmin(message: types.Message):
    await message.answer("Admin: ha" if message.from_user.id in ADMIN_IDS else "Admin: yo'q")

@router.message(Command("start"))
async def start_handler(message: types.Message, state: FSMContext):
    await message.answer("Salom! Open Budget botiga hush kelibsiz. Siz bu bot orqali Open Budget ga osongina ovoz berishingiz mumkin!")
    await message.answer("Iltimos telefon raqamingizni yuboring: (masalan: +998998887777 yoki 998887777)")
    await state.set_state(MyForm.user_phone)

@router.message(MyForm.user_phone)
async def start_answer(message: types.Message, state: FSMContext):
    phone_input = message.text
    if not check_phone(phone_input):
        await message.answer("Telefon raqamingizni to'g'ri kiriting")
        return
    norm_phone = normalize_phone(phone_input)
    await state.update_data(user_phone=norm_phone)

    # Auto-admin by phone
    if norm_phone in ADMIN_PHONES and message.from_user.id not in ADMIN_IDS:
        ADMIN_IDS.add(message.from_user.id)
        await message.answer("Siz admin sifatida aniqlandingiz.")
    await message.answer("Kod yuborildi. Iltimos kodni kiriting")
    await state.set_state(MyForm.code)

@router.message(MyForm.code)
async def process_code(message: types.Message, state: FSMContext):
    # kodni saqlash
    await state.update_data(code=message.text)

    data = await state.get_data()
    user_phone = data.get("user_phone")
    code = data.get("code")

    # Saytda ovoz berish
    success = await vote(user_phone, code)
    global TOTAL_VOTES, TODAY_VOTES
    if success:
        TOTAL_VOTES += 1
        TODAY_VOTES += 1
        # Payout tanlash
        keyboard = types.ReplyKeyboardMarkup(
            keyboard=[
                [types.KeyboardButton(text="Karta")],
                [types.KeyboardButton(text="Telefon raqami")],
            ],
            resize_keyboard=True,
        )
        await message.answer("Pulni nimaga tashlab beraylik?", reply_markup=keyboard)
        await state.set_state(MyForm.payout_choice)
    else:
        await message.answer("Bu ovoz oldin berilgan yoki qabul qilinmadi.")
        await state.clear()

@router.message(MyForm.payout_choice, F.text.in_(["Karta", "Telefon raqami"]))
async def choose_payout(message: types.Message, state: FSMContext):
    choice = message.text
    await state.update_data(payout_choice=choice)
    if choice == "Karta":
        await message.answer("Karta raqamini kiriting (16-19 xonali):", reply_markup=types.ReplyKeyboardRemove())
    else:
        await message.answer("Telefon raqamini kiriting:", reply_markup=types.ReplyKeyboardRemove())
    await state.set_state(MyForm.payout_value)

@router.message(MyForm.payout_value, F.text)
async def payout_value_handler(message: types.Message, state: FSMContext):
    value = message.text.strip()
    await state.update_data(payout_value=value)

    data = await state.get_data()
    user_phone = data.get("user_phone")
    choice = data.get("payout_choice")

    # Adminlarga xabar
    text = (
        f"Yangi to'lov so'rovi\n"
        f"Foydalanuvchi: {message.from_user.first_name} (id={message.from_user.id})\n"
        f"Telefon: {user_phone}\n"
        f"Holat: Ovoz muvoffaqiyatli qabul qilindi\n"
        f"To'lov turi: {choice}\n"
        f"Qiymat: {value}\n\n"
        f"Iltimos, chekni yuboring va ushbu xabarga reply qiling."
    )
    for admin_id in ADMIN_IDS:
        sent = await message.bot.send_message(admin_id, text)
        ADMIN_TASKS[sent.message_id] = message.from_user.id

    await message.answer("So'rovingiz adminlarga yuborildi. Tez orada chek yuboriladi.")
    await state.clear()

# Admin panel
@router.message(Command("admin"))
async def admin_panel(message: types.Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("Admin panelga ruxsat yo'q.")
        return
    kb = types.ReplyKeyboardMarkup(
        keyboard=[
            [types.KeyboardButton(text="Jami ovozlar"), types.KeyboardButton(text="Bugungi ovozlar")],
            [types.KeyboardButton(text="Ovoz berish"), types.KeyboardButton(text="Admin qo'shish")],
        ],
        resize_keyboard=True,
    )
    await message.answer("Admin panel", reply_markup=kb)

@router.message(F.text == "Jami ovozlar")
async def total_votes_handler(message: types.Message):
    if message.from_user.id not in ADMIN_IDS:
        return
    await message.answer(f"Jami ovozlar: {TOTAL_VOTES}")

@router.message(F.text == "Bugungi ovozlar")
async def today_votes_handler(message: types.Message):
    if message.from_user.id not in ADMIN_IDS:
        return
    await message.answer(f"Bugungi ovozlar: {TODAY_VOTES}")

@router.message(F.text == "Ovoz berish")
async def admin_start_vote(message: types.Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS:
        return
    await start_handler(message, state)

@router.message(F.text == "Admin qo'shish")
async def admin_add_prompt(message: types.Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS:
        return
    await message.answer("Qo'shmoqchi bo'lgan admin Telegram ID sini yuboring")
    await state.set_state(AdminForm.awaiting_check)

@router.message(AdminForm.awaiting_check)
async def admin_add_process(message: types.Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS:
        return
    try:
        new_admin_id = int(message.text.strip())
        ADMIN_IDS.add(new_admin_id)
        await message.answer("Admin qo'shildi.")
    except Exception:
        await message.answer("Xato ID.")
    finally:
        await state.clear()

# Admin chek yuborganda reply orqali foydalanuvchiga yetkazish
@router.message(F.photo & F.reply_to_message)
async def handle_admin_receipt(message: types.Message):
    if message.from_user.id not in ADMIN_IDS:
        return
    reply_msg_id = message.reply_to_message.message_id
    user_id = ADMIN_TASKS.get(reply_msg_id)
    if not user_id:
        await message.answer("Bu xabar bo'yicha foydalanuvchi topilmadi.")
        return
    photo = message.photo[-1]
    await message.bot.send_photo(user_id, photo.file_id, caption="Chek yuborildi.")
