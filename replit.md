# Telegram VPN Sales Bot

## Overview
This is a Telegram bot built with Python and aiogram that facilitates VPN subscription sales. The bot is written in Persian and provides:
- Free trial VPN configurations
- Subscription purchase with multiple plans (1-month and 3-month options)
- Payment processing via bank transfer
- Admin panel for managing test requests and subscription fulfillment
- **Automatic user creation in Marzban panel**

## Project Structure
- `bot.py` - Main bot application with all handlers and logic
- `requirements.txt` - Python dependencies (aiogram, aiohttp, requests, pillow)
- `.gitignore` - Git ignore rules for Python projects

## Configuration

### Environment Variables
The bot uses the following environment variables (with fallback defaults for testing):

- `BOT_TOKEN` - Telegram Bot API token (required for production)
- `ADMIN_ID` - Telegram user ID of the admin who receives requests
- `CARD_NAME` - Bank card holder name for payments
- `CARD_NUMBER` - Bank card number for payments
- `PANEL_URL` - Marzban panel URL (without /dashboard)
- `PANEL_USERNAME` - Marzban panel admin username
- `PANEL_PASSWORD` - Marzban panel admin password (stored as secret)

### Default Values
The code includes default values for testing, but you should set proper environment variables for production use.

## Features

### User Features
1. **Get Test VPN** (`🧪 دریافت تست`) - Request a free trial configuration (1 day, 1GB)
2. **Purchase Subscription** (`💳 خرید اشتراک`) - Buy VPN subscription with various plans:
   - 1-month plans with different data limits (30GB-60GB)
   - 1-month unlimited plans (single/multi-user)
   - 3-month plans with different data limits (60GB-150GB)
3. **Renew Subscription** (`🔄 تمدید اشتراک`) - Extend existing subscription

### Admin Commands
- `/approvetest` - Approve test request and automatically create user in panel (1 day, 1GB)
- `/approve` - Approve purchase and automatically create user in panel with selected plan
- `/approverenew` - Approve renewal and extend user subscription in panel
- `/reject` - Reject any request (test or purchase)
- `/rejecttest` - Reject test request specifically
- `/msg <text>` - Send custom message to last user

### Payment Flow
1. User selects subscription plan
2. Bot displays payment information (card details)
3. User uploads payment receipt (photo) - **only accepted after package selection**
4. Admin receives receipt with user info and plan details
5. Admin approves using `/approve` or `/approverenew` command
6. **Bot automatically creates/extends user in Marzban panel and sends subscription link**

## Recent Changes (December 3, 2025)
- Added Marzban panel integration for automatic user creation
- Photo handler now only accepts receipts after package selection
- Admin can now approve with single command - bot handles user creation automatically
- Added `/approvetest`, `/approve`, `/approverenew`, `/reject` commands
- Added panel environment variables for secure credential storage
- Subscription links are automatically sent to users after approval

## Technical Stack
- **Language**: Python 3.11
- **Framework**: aiogram 3.22.0 (async Telegram bot framework)
- **Dependencies**: aiohttp, requests, pillow
- **Panel**: Marzban VPN management panel
- **Deployment**: Replit with console-based workflow (Reserved VM recommended for 24/7 operation)

## Running the Bot
The bot runs automatically via the configured workflow. It uses long polling to receive updates from Telegram.

For 24/7 operation, publish with "Reserved VM" deployment type.

## User Preferences
None specified yet.

## Notes
- This is a backend-only bot application (no web frontend)
- The bot uses Telegram's long polling mechanism
- All text is in Persian language
- Payment is processed manually via bank transfer verification
- User creation in panel is automatic after admin approval
