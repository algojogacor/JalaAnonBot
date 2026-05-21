import logging
from aiogram import Router, html
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from src.database.users import get_user, create_user
from src.services.ai import extract_profile_data

logger = logging.getLogger(__name__)

router = Router()

class Onboarding(StatesGroup):
    age = State()
    gender = State()
    hobbies = State()
    bio = State()

@router.message(CommandStart())
async def command_start_handler(message: Message, state: FSMContext) -> None:
    """
    Handle the /start command. Check if the user exists in Turso.
    If yes, greet them. If no, begin onboarding.
    """
    telegram_id = message.from_user.id
    user = await get_user(telegram_id)
    
    if user:
        # User already exists
        await message.answer(
            f"Welcome back, {html.bold(message.from_user.full_name)}!\n\n"
            f"You are ready to find a partner. Use /next to start searching.",
            reply_markup=ReplyKeyboardRemove()
        )
    else:
        # New user -> Start Onboarding
        await message.answer(
            f"Hello, {html.bold(message.from_user.full_name)}! Welcome to JalaBot. 🎣\n\n"
            f"Before we match you with someone, let's set up your profile.\n"
            f"First, how old are you?"
        )
        await state.set_state(Onboarding.age)

@router.message(Onboarding.age)
async def process_age(message: Message, state: FSMContext) -> None:
    """Process the user's age and ask for gender."""
    await state.update_data(age=message.text)
    
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Male"), KeyboardButton(text="Female")],
            [KeyboardButton(text="Other"), KeyboardButton(text="Prefer not to say")]
        ],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    
    await message.answer("Got it. What is your gender?", reply_markup=kb)
    await state.set_state(Onboarding.gender)

@router.message(Onboarding.gender)
async def process_gender(message: Message, state: FSMContext) -> None:
    """Process the user's gender and ask for hobbies."""
    await state.update_data(gender=message.text)
    
    await message.answer(
        "Awesome! Now, what are your hobbies? (e.g., Reading, Gaming, Traveling)",
        reply_markup=ReplyKeyboardRemove()
    )
    await state.set_state(Onboarding.hobbies)

@router.message(Onboarding.hobbies)
async def process_hobbies(message: Message, state: FSMContext) -> None:
    """Process the user's hobbies and ask for a bio."""
    await state.update_data(hobbies=message.text)
    
    await message.answer(
        "Great! Lastly, write a short bio about yourself. This helps us match you better."
    )
    await state.set_state(Onboarding.bio)

@router.message(Onboarding.bio)
async def process_bio(message: Message, state: FSMContext) -> None:
    """Process the user's bio, extract data with Gemini, and save to Turso."""
    await state.update_data(bio=message.text)
    data = await state.get_data()
    
    await message.answer("Processing your profile... Please wait a moment ⏳")
    
    # Extract and structure data using Gemini
    telegram_id = message.from_user.id
    structured_data = await extract_profile_data(
        age=data.get('age', ''),
        gender=data.get('gender', ''),
        hobbies=data.get('hobbies', ''),
        bio=data.get('bio', '')
    )
    
    if structured_data:
        # Fallback values if extraction missed something
        final_age = structured_data.get('age') or 0
        final_gender = structured_data.get('gender', data.get('gender'))
        final_hobbies = structured_data.get('hobbies', data.get('hobbies'))
        final_bio = structured_data.get('bio', data.get('bio'))
        final_interests = structured_data.get('interests', 'General')
        
        # Ensure age is an integer
        if isinstance(final_age, str) and final_age.isdigit():
            final_age = int(final_age)
        elif not isinstance(final_age, int):
            final_age = 0
            
        # Save to database
        success = await create_user(
            telegram_id=telegram_id,
            age=final_age,
            gender=final_gender,
            bio=final_bio,
            hobbies=final_hobbies,
            interests=final_interests
        )
        
        if success:
            await message.answer(
                f"Profile complete! 🎉\n\n"
                f"Here's what we saved:\n"
                f"👤 Age: {final_age}\n"
                f"⚧ Gender: {final_gender}\n"
                f"🎨 Hobbies: {final_hobbies}\n"
                f"💡 Interests: {final_interests}\n\n"
                f"Type /next to find a partner!"
            )
            await state.clear()
        else:
            await message.answer("There was an error saving your profile to the database. Please try /start again later.")
            await state.clear()
    else:
        # Gemini failed or returned None
        await message.answer(
            "Our AI is currently taking a nap and couldn't process your profile. "
            "Please try /start again in a few moments."
        )
        await state.clear()
