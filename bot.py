import logging
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, 
    MessageHandler, filters, ContextTypes
)
from telegram.constants import ChatMemberStatus
import config
import database as db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TEXTS = {
    "en": {
        "welcome": "Welcome! Please join our required channels first.",
        "verify": "Verify Membership",
        "join_channels": "Please join all channels first:",
        "verification_failed": "You haven't joined all channels. Please join and try again.",
        "verification_success": "Verification successful! Please select your language.",
        "select_language": "Select your preferred language:",
        "language_saved": "Language saved! Now select a platform:",
        "select_platform": "Select a platform:",
        "select_anime": "Select an anime:",
        "select_season": "Select a season:",
        "select_episode": "Select an episode:",
        "select_dubbed": "Select Dubbed Language:",
        "select_quality": "Select video quality:",
        "no_video": "Sorry, this video is not available yet.",
        "video_sent": "Here's your video! It will be deleted in 20 minutes.",
        "back": "🔙 Back",
        "no_content": "No content available yet.",
        "admin_send_video": "Send a video file to upload.",
        "admin_video_received": "Video received! Enter the video title:",
        "admin_enter_platform": "Enter platform name (or select existing):",
        "admin_enter_anime": "Enter anime name:",
        "admin_enter_season": "Enter season number:",
        "admin_enter_episode": "Enter episode number:",
        "admin_select_dubbed": "Select dubbed language for this video:",
        "admin_select_quality": "Select video quality:",
        "admin_video_saved": "Video saved successfully!",
        "admin_only": "This command is for admins only.",
        "retry": "Retry Verification"
    }
}

def get_text(lang, key):
    return TEXTS.get(lang, TEXTS["en"]).get(key, TEXTS["en"].get(key, key))

async def check_channel_membership(bot, user_id, channel):
    try:
        member = await bot.get_chat_member(chat_id=channel, user_id=user_id)
        return member.status in [
            ChatMemberStatus.MEMBER, 
            ChatMemberStatus.ADMINISTRATOR, 
            ChatMemberStatus.OWNER
        ]
    except Exception as e:
        logger.error(f"Error checking membership for {channel}: {e}")
        return None

async def validate_channels(bot):
    valid_channels = []
    for channel in config.REQUIRED_CHANNELS:
        try:
            chat = await bot.get_chat(chat_id=channel)
            valid_channels.append(channel)
        except Exception as e:
            logger.warning(f"Channel {channel} not accessible: {e}")
    return valid_channels

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db.get_or_create_user(user.id, user.username)
    
    if not config.REQUIRED_CHANNELS:
        await show_language_selection(update, context)
        return
    
    valid_channels = await validate_channels(context.bot)
    
    if not valid_channels:
        await show_language_selection(update, context)
        return
    
    keyboard = []
    for i, channel in enumerate(valid_channels):
        channel_name = channel.replace("@", "")
        keyboard.append([InlineKeyboardButton(f"Join Channel {i+1}", url=f"https://t.me/{channel_name}")])
    
    keyboard.append([InlineKeyboardButton("Verify Membership", callback_data="verify")])
    
    await update.message.reply_text(
        get_text("en", "welcome"),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def verify_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    user = db.get_or_create_user(user_id)
    lang = user.get('language', 'en')
    
    valid_channels = await validate_channels(context.bot)
    
    if not valid_channels:
        db.update_user_verified(user_id, True)
        await show_language_selection(update, context, is_callback=True)
        return
    
    all_verified = True
    for channel in valid_channels:
        result = await check_channel_membership(context.bot, user_id, channel)
        if result is None:
            continue
        if not result:
            all_verified = False
            break
    
    if all_verified:
        db.update_user_verified(user_id, True)
        await show_language_selection(update, context, is_callback=True)
    else:
        keyboard = []
        for i, channel in enumerate(valid_channels):
            channel_name = channel.replace("@", "")
            keyboard.append([InlineKeyboardButton(f"Join Channel {i+1}", url=f"https://t.me/{channel_name}")])
        keyboard.append([InlineKeyboardButton(get_text(lang, "retry"), callback_data="verify")])
        
        await query.edit_message_text(
            get_text(lang, "verification_failed"),
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

async def show_language_selection(update: Update, context: ContextTypes.DEFAULT_TYPE, is_callback=False):
    keyboard = []
    row = []
    for code, name in config.LANGUAGES.items():
        row.append(InlineKeyboardButton(name, callback_data=f"lang_{code}"))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    
    text = get_text("en", "select_language")
    markup = InlineKeyboardMarkup(keyboard)
    
    if is_callback:
        await update.callback_query.edit_message_text(text, reply_markup=markup)
    else:
        await update.message.reply_text(text, reply_markup=markup)

async def language_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    lang_code = query.data.replace("lang_", "")
    user_id = query.from_user.id
    db.update_user_language(user_id, lang_code)
    
    await show_audio_language_selection(update, context, lang_code)

async def show_audio_language_selection(update: Update, context: ContextTypes.DEFAULT_TYPE, lang="en"):
    keyboard = []
    for code, name in config.DUBBED_LANGUAGES.items():
        keyboard.append([InlineKeyboardButton(name, callback_data=f"audio_{code}")])
    keyboard.append([InlineKeyboardButton(get_text(lang, "back"), callback_data="back_language")])
    
    await update.callback_query.edit_message_text(
        "Select Audio Language:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def audio_language_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    audio_code = query.data.replace("audio_", "")
    context.user_data['selected_audio'] = audio_code
    user = db.get_or_create_user(query.from_user.id)
    lang = user.get('language', 'en')
    
    await show_platforms(update, context, lang)

async def show_platforms(update: Update, context: ContextTypes.DEFAULT_TYPE, lang="en"):
    user_id = update.callback_query.from_user.id
    platforms = db.get_platforms()
    
    keyboard = []
    
    if user_id in config.ADMIN_IDS:
        keyboard.append([InlineKeyboardButton("📤 Upload Video", callback_data="admin_start_upload")])
        keyboard.append([InlineKeyboardButton("🗑️ Delete Anime", callback_data="admin_delete_list")])
    
    if not platforms:
        if not keyboard:
            await update.callback_query.edit_message_text(get_text(lang, "no_content"))
            return
        await update.callback_query.edit_message_text(
            get_text(lang, "no_content") + "\n\nAdmin: Use the button below to upload content.",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    for platform in platforms:
        keyboard.append([InlineKeyboardButton(platform['name'], callback_data=f"platform_{platform['id']}")])
    
    await update.callback_query.edit_message_text(
        get_text(lang, "select_platform"),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def platform_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    platform_id = int(query.data.replace("platform_", ""))
    user = db.get_or_create_user(query.from_user.id)
    lang = user.get('language', 'en')
    
    anime_list = db.get_anime_by_platform(platform_id)
    
    if not anime_list:
        await query.edit_message_text(get_text(lang, "no_content"))
        return
    
    keyboard = []
    for anime in anime_list:
        keyboard.append([InlineKeyboardButton(anime['name'], callback_data=f"anime_{anime['id']}")])
    keyboard.append([InlineKeyboardButton(get_text(lang, "back"), callback_data="back_audio")])
    
    await query.edit_message_text(
        get_text(lang, "select_anime"),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def anime_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    anime_id = int(query.data.replace("anime_", ""))
    user = db.get_or_create_user(query.from_user.id)
    lang = user.get('language', 'en')
    
    seasons = db.get_seasons_by_anime(anime_id)
    
    if not seasons:
        await query.edit_message_text(get_text(lang, "no_content"))
        return
    
    keyboard = []
    for season in seasons:
        keyboard.append([InlineKeyboardButton(season['name'], callback_data=f"season_{season['id']}")])
    keyboard.append([InlineKeyboardButton(get_text(lang, "back"), callback_data=f"back_anime_{anime_id}")])
    
    await query.edit_message_text(
        get_text(lang, "select_season"),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def season_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    season_id = int(query.data.replace("season_", ""))
    user = db.get_or_create_user(query.from_user.id)
    lang = user.get('language', 'en')
    
    episodes = db.get_episodes_by_season(season_id)
    
    if not episodes:
        await query.edit_message_text(get_text(lang, "no_content"))
        return
    
    keyboard = []
    for episode in episodes:
        keyboard.append([InlineKeyboardButton(episode['name'], callback_data=f"episode_{episode['id']}")])
    keyboard.append([InlineKeyboardButton(get_text(lang, "back"), callback_data=f"back_season_{season_id}")])
    
    await query.edit_message_text(
        get_text(lang, "select_episode"),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def episode_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    episode_id = int(query.data.replace("episode_", ""))
    context.user_data['selected_episode'] = episode_id
    user = db.get_or_create_user(query.from_user.id)
    lang = user.get('language', 'en')
    
    keyboard = []
    for quality in config.QUALITY_OPTIONS:
        keyboard.append([InlineKeyboardButton(quality, callback_data=f"quality_{quality}")])
    keyboard.append([InlineKeyboardButton(get_text(lang, "back"), callback_data=f"back_episode_{episode_id}")])
    
    await query.edit_message_text(
        get_text(lang, "select_quality"),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def quality_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    quality = query.data.replace("quality_", "")
    episode_id = context.user_data.get('selected_episode')
    dubbed_lang = context.user_data.get('selected_audio', 'ENG')
    user = db.get_or_create_user(query.from_user.id)
    lang = user.get('language', 'en')
    
    if not episode_id:
        await query.edit_message_text("Session expired. Please /start again.")
        return
    
    video = db.get_video(episode_id, dubbed_lang, quality)
    
    if not video:
        await query.edit_message_text(get_text(lang, "no_video"))
        return
    
    delete_time = datetime.now() + timedelta(minutes=config.AUTO_DELETE_MINUTES)
    
    sent_msg = await context.bot.send_video(
        chat_id=query.message.chat_id,
        video=video['file_id'],
        caption=f"{video.get('title', 'Video')} - {quality}\n\n⚠️ This video will be deleted in 20 minutes."
    )
    
    db.add_pending_message(query.message.chat_id, sent_msg.message_id, delete_time)
    
    await query.edit_message_text(get_text(lang, "video_sent"))

async def back_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    data = query.data
    user = db.get_or_create_user(query.from_user.id)
    lang = user.get('language', 'en')
    
    if data == "back_platforms":
        await show_platforms(update, context, lang)
    elif data == "back_language":
        await show_language_selection(update, context, is_callback=True)
    elif data == "back_audio":
        await show_audio_language_selection(update, context, lang)

async def admin_upload(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if user_id not in config.ADMIN_IDS:
        await update.message.reply_text(get_text("en", "admin_only"))
        return
    
    db.set_admin_state(user_id, "waiting_video", {})
    await update.message.reply_text(get_text("en", "admin_send_video"))

async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if user_id not in config.ADMIN_IDS:
        return
    
    admin_state = db.get_admin_state(user_id)
    
    if not admin_state or admin_state.get('state') != 'waiting_video':
        return
    
    video = update.message.video
    if not video:
        return
    
    file_id = video.file_id
    
    data = {'file_id': file_id}
    db.set_admin_state(user_id, "waiting_anime_name", data)
    await update.message.reply_text("Enter Anime name:")

async def handle_admin_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if user_id not in config.ADMIN_IDS:
        return
    
    admin_state = db.get_admin_state(user_id)
    
    if not admin_state:
        return
    
    state = admin_state.get('state')
    data = admin_state.get('data', {})
    text = update.message.text
    
    if state == "waiting_anime_name":
        platform = db.get_or_create_platform("Default")
        anime = db.get_or_create_anime(text, platform['id'])
        data['anime_id'] = anime['id']
        data['anime_name'] = text
        db.set_admin_state(user_id, "waiting_title", data)
        await update.message.reply_text("Enter video title:")
    
    elif state == "waiting_title":
        data['title'] = text
        db.set_admin_state(user_id, "waiting_season", data)
        await update.message.reply_text("Enter Season number:")
    
    elif state == "waiting_season":
        try:
            season_num = int(text)
            season = db.get_or_create_season(f"Season {season_num}", season_num, data['anime_id'])
            data['season_id'] = season['id']
            db.set_admin_state(user_id, "waiting_episode", data)
            await update.message.reply_text(get_text("en", "admin_enter_episode"))
        except ValueError:
            await update.message.reply_text("Please enter a valid number.")
    
    elif state == "waiting_episode":
        try:
            episode_num = int(text)
            episode = db.get_or_create_episode(f"Episode {episode_num}", episode_num, data['season_id'])
            data['episode_id'] = episode['id']
            db.set_admin_state(user_id, "waiting_dubbed", data)
            
            keyboard = [[InlineKeyboardButton(name, callback_data=f"admin_dubbed_{code}")] for code, name in config.DUBBED_LANGUAGES.items()]
            await update.message.reply_text(
                get_text("en", "admin_select_dubbed"),
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        except ValueError:
            await update.message.reply_text("Please enter a valid number.")

async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    
    if user_id not in config.ADMIN_IDS:
        return
    
    data_str = query.data
    
    if data_str == "admin_start_upload":
        db.set_admin_state(user_id, "waiting_video", {})
        await query.edit_message_text(get_text("en", "admin_send_video"))
        return
    
    if data_str == "admin_delete_list":
        anime_list = db.get_all_anime()
        if not anime_list:
            await query.edit_message_text("No anime to delete.")
            return
        keyboard = [[InlineKeyboardButton(f"🗑️ {a['name']}", callback_data=f"admin_delete_{a['id']}")] for a in anime_list]
        keyboard.append([InlineKeyboardButton("🔙 Back", callback_data="admin_back_menu")])
        await query.edit_message_text(
            "Select anime to delete:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    if data_str.startswith("admin_delete_"):
        anime_id = int(data_str.replace("admin_delete_", ""))
        db.delete_anime(anime_id)
        await query.edit_message_text("Anime deleted successfully!")
        return
    
    if data_str == "admin_back_menu":
        user = db.get_or_create_user(user_id)
        lang = user.get('language', 'en')
        await show_platforms(update, context, lang)
        return
    
    admin_state = db.get_admin_state(user_id)
    
    if not admin_state:
        return
    
    data = admin_state.get('data', {})
    
    if data_str.startswith("admin_platform_"):
        platform_id = int(data_str.replace("admin_platform_", ""))
        data['platform_id'] = platform_id
        db.set_admin_state(user_id, "waiting_anime", data)
        
        anime_list = db.get_anime_by_platform(platform_id)
        keyboard = [[InlineKeyboardButton(a['name'], callback_data=f"admin_anime_{a['id']}")] for a in anime_list]
        keyboard.append([InlineKeyboardButton("+ New Anime", callback_data="admin_new_anime")])
        
        await query.edit_message_text(
            get_text("en", "admin_enter_anime"),
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    
    elif data_str == "admin_new_platform":
        db.set_admin_state(user_id, "waiting_new_platform", data)
        await query.edit_message_text("Enter new platform name:")
    
    elif data_str.startswith("admin_anime_"):
        anime_id = int(data_str.replace("admin_anime_", ""))
        data['anime_id'] = anime_id
        db.set_admin_state(user_id, "waiting_season", data)
        await query.edit_message_text(get_text("en", "admin_enter_season"))
    
    elif data_str == "admin_new_anime":
        db.set_admin_state(user_id, "waiting_new_anime", data)
        await query.edit_message_text("Enter new anime name:")
    
    elif data_str.startswith("admin_dubbed_"):
        dubbed_lang = data_str.replace("admin_dubbed_", "")
        title = data.get('title', data.get('anime_name', 'Video'))
        
        db.save_video(
            data['episode_id'],
            dubbed_lang,
            "HD",
            data['file_id'],
            title
        )
        
        db.clear_admin_state(user_id)
        await query.edit_message_text("Video saved successfully!")

async def delete_expired_messages(context: ContextTypes.DEFAULT_TYPE):
    expired = db.get_expired_messages()
    
    for msg in expired:
        try:
            await context.bot.delete_message(
                chat_id=msg['chat_id'],
                message_id=msg['message_id']
            )
        except Exception as e:
            logger.error(f"Error deleting message: {e}")
        
        db.delete_pending_message(msg['id'])

def create_bot():
    if not config.BOT_TOKEN:
        logger.error("No bot token provided!")
        return None
    
    app = Application.builder().token(config.BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("upload", admin_upload))
    
    app.add_handler(CallbackQueryHandler(verify_callback, pattern="^verify$"))
    app.add_handler(CallbackQueryHandler(language_callback, pattern="^lang_"))
    app.add_handler(CallbackQueryHandler(audio_language_callback, pattern="^audio_"))
    app.add_handler(CallbackQueryHandler(platform_callback, pattern="^platform_"))
    app.add_handler(CallbackQueryHandler(anime_callback, pattern="^anime_"))
    app.add_handler(CallbackQueryHandler(season_callback, pattern="^season_"))
    app.add_handler(CallbackQueryHandler(episode_callback, pattern="^episode_"))
    app.add_handler(CallbackQueryHandler(quality_callback, pattern="^quality_"))
    app.add_handler(CallbackQueryHandler(back_callback, pattern="^back_"))
    app.add_handler(CallbackQueryHandler(admin_callback, pattern="^admin_"))
    
    app.add_handler(MessageHandler(filters.VIDEO, handle_video))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_admin_text))
    
    job_queue = app.job_queue
    job_queue.run_repeating(delete_expired_messages, interval=60, first=10)
    
    return app
