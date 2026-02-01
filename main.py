import threading
import logging
from flask import Flask
import database as db
from bot import create_bot

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is running!"

@app.route('/health')
def health():
    return {"status": "healthy"}, 200

def run_flask():
    app.run(host='0.0.0.0', port=5000, threaded=True)

def main():
    logger.info("Initializing database...")
    db.init_db()
    
    logger.info("Starting Flask server...")
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    
    logger.info("Creating bot...")
    bot_app = create_bot()
    
    if bot_app:
        logger.info("Starting bot with polling...")
        bot_app.run_polling(drop_pending_updates=True)
    else:
        logger.error("Failed to create bot. Check your TELEGRAM_BOT_TOKEN.")
        import time
        while True:
            time.sleep(60)

if __name__ == "__main__":
    main()
