# محتوى ملف states.py
from aiogram.fsm.state import State, StatesGroup

class UserStates(StatesGroup):
    waiting_for_confirmation = State() # حالة الانتظار (الإجباري)
    working = State() # حالة العمل الطبيعي