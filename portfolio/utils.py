import requests
from django.core.cache import cache
from django.conf import settings

def get_prices_usd(coin_ids):
    """
    Bulk price lookup for multiple CoinGecko IDs.
    - coin_ids: iterable of strings like ['bitcoin','ethereum','solana']
    - returns: {'bitcoin': 12345.67, 'ethereum': 2345.89, ...}
    Uses per-coin cache for ~PRICES_TTL_SECONDS to avoid API spam.
    """
    # Clean + de-dupe while keeping order
    seen, ordered = set(), []
    for cid in (c.strip() for c in coin_ids if c and c.strip()):
        if cid not in seen:
            seen.add(cid)
            ordered.append(cid)

    result, misses = {}, []
    ttl = getattr(settings, "PRICES_TTL_SECONDS", 60)

    # 1) Try cache first
    for cid in ordered:
        v = cache.get(f"cg:{cid}:usd")
        if v is None:
            misses.append(cid)
        else:
            result[cid] = v

    # 2) Fetch only the misses in one request
    if misses:
        try:
            r = requests.get(
                "https://api.coingecko.com/api/v3/simple/price",
                params={"ids": ",".join(misses), "vs_currencies": "usd"},
                timeout=6,
            )
            r.raise_for_status()
            data = r.json()  # {"bitcoin":{"usd":...}, ...}
            for cid in misses:
                price = float(data.get(cid, {}).get("usd", 0.0))
                cache.set(f"cg:{cid}:usd", price, ttl)
                result[cid] = price
        except Exception:
            # Graceful fallback on errors
            for cid in misses:
                cache.set(f"cg:{cid}:usd", 0.0, ttl)
                result[cid] = 0.0

    # 3) Return in original order
    return {cid: result[cid] for cid in ordered if cid in result}