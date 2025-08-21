# Admin Bot

A Telegram bot for managing free and VIP channels using Aiogram 3.

## Features

- Two channel types: free (auto-accept with delay) and VIP (token-based access)
- Admin panel for managing VIP rates and generating tokens
- Configurable rates with different durations and costs
- Token generation with expiration dates
- Automatic expiration monitoring and reminder system
- User status tracking

## Prerequisites

- Python 3.9+
- Telegram Bot API Token
- Two Telegram channels (free and VIP)

## Installation

1. Clone this repository:
   ```
   git clone https://github.com/yourusername/adminfinal.git
   cd adminfinal
   ```

2. Create and activate a virtual environment:
   ```
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

4. Create a `.env` file from the example:
   ```
   cp .env.example .env
   ```

5. Edit the `.env` file with your settings:
   - Add your Telegram Bot Token
   - Add your channel IDs
   - Add admin user IDs

## Usage

### Starting the Bot

```
python -m admin_bot
```

### Admin Commands

- `/rates` - List all VIP rates
- `/addrate <name> <duration_days> <cost>` - Add a new VIP rate
- `/deleterate <rate_id>` - Delete a VIP rate
- `/generatetoken <rate_id> [custom_duration_days]` - Generate a VIP access token
- `/tokens` - List all unused VIP tokens

### User Commands

- `/start` - Start the bot and get help
- `/status` - Check membership status
- `/submittoken <token>` - Submit a VIP access token
- `/help` - Show help message

## Development

### Running Tests

```
pytest
```

### Linting

```
flake8 admin_bot/
mypy admin_bot/
black admin_bot/
isort admin_bot/
```

## Project Structure

```
admin_bot/
├── config/          # Configuration settings
├── data/            # Database and models
├── handlers/        # Bot command handlers
├── services/        # Business logic services
├── tasks/           # Background tasks
└── utils/           # Utility classes and functions
```

## License

This project is licensed under the MIT License - see the LICENSE file for details.