import aiohttp
import logging
from config import DEXSCREENER_API_URL

# Konfigurer logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def fetch_token_data(token_address, blockchain):
    """
    Henter token-data fra DexScreener.
    """
    url = f"{DEXSCREENER_API_URL}/latest/token/pairs/{blockchain}/{token_address}"
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status != 200:
                    logger.error(f"Kunne ikke hente data for {token_address}")
                    return None
                
                data = await response.json()
                
                # Sjekk om vi fikk treff
                if 'pairs' in data and data['pairs']:
                    # Returner det første paret (vanligvis det med høyest likviditet)
                    return data['pairs'][0]
                
                return None
    except Exception as e:
        logger.error(f"Feil ved skanning av {token_address}: {e}")
        return None

def analyze_token_metrics(token_data):
    """
    Enkel analyse av rådata for å sjekke om kriterier er møtt.
    """
    if not token_data:
        return None

    # Eksempel på uthenting av data
    price = float(token_data.get('priceUsd', 0))
    liquidity = float(token_data.get('liquidity', {}).get('usd', 0))
    volume = float(token_data.get('volume', {}).get('h24', 0))
    
    metrics = {
        "price": price,
        "liquidity": liquidity,
        "volume": volume,
        "market_cap": float(token_data.get('fdv', 0))
    }
    
    return metrics
