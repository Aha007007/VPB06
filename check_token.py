import httpx
import asyncio
from dotenv import load_dotenv
import os

load_dotenv()

async def check_token():
    bot_token = os.getenv("BOT_TOKEN")
    
    if not bot_token or bot_token == "your_bot_token_here":
        print("[ERROR] Token not set. Please replace 'your_bot_token_here' with the real bot token in .env file")
        return False
    
    url = f"https://api.telegram.org/bot{bot_token}/getMe"
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            data = response.json()
            
            if data["ok"]:
                print(f"[OK] Token is valid! Bot info:")
                print(f"   Name: {data['result']['first_name']}")
                print(f"   Username: @{data['result']['username']}")
                print(f"   ID: {data['result']['id']}")
                return True
            else:
                print(f"[ERROR] Error checking token: {data['description']}")
                return False
                
    except Exception as e:
        print(f"[ERROR] Error connecting to Telegram API: {e}")
        return False

if __name__ == "__main__":
    asyncio.run(check_token())