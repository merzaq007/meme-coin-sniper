import os
import asyncio
import json
import websockets
import requests
from datetime import datetime

BIRDEYE_API_KEY = os.getenv("BIRDEYE_API_KEY")
HELIUS_API_KEY = os.getenv("HELIUS_API_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

MIN_LIQ_SOL = 7.0

async def send_telegram_message(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": text}
    try:
        requests.post(url, json=payload)
    except Exception as e:
        print(f"[ERROR] Failed to send Telegram message: {e}")

def get_liquidity(mint_address):
    try:
        url = f"https://public-api.birdeye.so/defi/token_liquidity?address={mint_address}"
        headers = {"X-API-KEY": BIRDEYE_API_KEY, "accept": "application/json"}
        r = requests.get(url, headers=headers)
        data = r.json()
        if "data" in data and data["data"]:
            return float(data["data"]["value"] / data["data"]["price"])
    except Exception as e:
        print(f"[ERROR] Liquidity check failed: {e}")
    return 0.0

async def main():
    print(f"[INFO] Starting Helius -> Birdeye -> Telegram sniper (liquidity >= {MIN_LIQ_SOL} SOL)")
    ws_url = f"wss://mainnet.helius-rpc.com/?api-key={HELIUS_API_KEY}"
    async with websockets.connect(ws_url) as ws:
        subscribe_msg = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "logsSubscribe",
            "params": [
                {"mentions": []},  # Listen to all logs
                {"commitment": "finalized"}
            ]
        }
        await ws.send(json.dumps(subscribe_msg))
        print("[INFO] Subscribed to Helius token events.")

        while True:
            try:
                msg = await ws.recv()
                data = json.loads(msg)

                if "params" in data and "result" in data["params"]:
                    logs = data["params"]["result"]["value"]["logs"]
                    for log in logs:
                        if "initialize_pool" in log.lower():
                            mint_address = "DetectedMintAddressHere"  # Extract logic can be added
                            liquidity = get_liquidity(mint_address)
                            if liquidity >= MIN_LIQ_SOL:
                                message = f"🚀 New token detected!\nMint: {mint_address}\nLiquidity: {liquidity} SOL"
                                print(message)
                                await send_telegram_message(message)

            except Exception as e:
                print(f"[ERROR] {e}")
                await asyncio.sleep(2)

if __name__ == "__main__":
    asyncio.run(main())
