from aiogram.fsm.state import StatesGroup, State

class MyForm(StatesGroup):
    user_phone = State()
    code = State()
    payout_choice = State()  # karta yoki telefon
    payout_value = State()   # karta raqami yoki telefon raqami


class AdminForm(StatesGroup):
    awaiting_check = State()  # admin tekshiruv uchun chek yuborayotganda (ixtiyoriy)