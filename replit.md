# FreeplanBot - Telegram Anime Bot

## Overview
A Telegram bot for sharing dubbed anime content with channel verification, language selection, dubbed audio selection, and auto-delete features.

## Project Structure
- `main.py` - Entry point with Flask web server for keep-alive
- `bot.py` - Telegram bot logic with all handlers
- `database.py` - PostgreSQL database operations
- `config.py` - Configuration from environment variables

## Environment Variables Required
- `TELEGRAM_BOT_TOKEN` - Your Telegram bot token from @BotFather
- `ADMIN_IDS` - Comma-separated list of admin Telegram user IDs
- `REQUIRED_CHANNELS` - Comma-separated list of channel usernames (e.g., @channel1,@channel2)

## Features
- Force join channel verification
- User interface language: English, Hindi, Japanese
- Dubbed audio selection: English (ENG), Hindi (HIN), Japanese (JPN)
- Content browsing: Platform → Anime → Season → Episode → Dubbed Language → Quality
- Quality options: 480p, 720p, HD, Full HD
- Auto-delete videos after 20 minutes
- Admin panel with Upload button (visible only to admins)

## User Flow
1. /start → Join required channels → Verify membership
2. Select UI language (English, Hindi, Japanese)
3. Select Audio Language (ENG, HIN, JPN)
4. Browse: Anime → Season → Episode
5. Select quality (480p, 720p, HD, Full HD)
6. Receive video (filtered by selected audio language, auto-deleted after 20 minutes)

## Admin Flow
1. Click "Upload Video" button (or use /upload command)
2. Send video file
3. Enter Anime name (or create new)
4. Enter video title
5. Enter season number
6. Enter episode number
7. Select dubbed language (ENG, HIN, JPN)
(Quality defaults to HD)

## Database
Uses PostgreSQL with tables:
- users - User data and preferences
- platforms - Streaming platforms
- anime - Anime titles
- seasons - Anime seasons
- episodes - Episode details
- videos - Video files with dubbed_language and quality
- pending_messages - Messages scheduled for auto-delete
- admin_states - Admin upload workflow state

## Running the Bot
The bot uses long polling and includes a Flask web server on port 5000 for health checks and keep-alive pings.
