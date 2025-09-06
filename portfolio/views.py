# portfolio/views.py
import re
from decimal import Decimal, InvalidOperation
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from .models import Coin, Holding
from .utils import get_prices_usd

@login_required
def dashboard(request):
    # -------- POST: add / edit / delete --------
    if request.method == "POST":
        action = request.POST.get("action")

        if action == "add":
            coin_id = request.POST.get("coin_id")
            amount_str = (request.POST.get("amount") or "").strip()

            coin = get_object_or_404(Coin, pk=coin_id)
            try:
                amount = Decimal(amount_str)
            except (InvalidOperation, TypeError):
                messages.error(request, "Please enter a valid number.")
                return redirect("dashboard")
            if amount <= 0:
                messages.error(request, "Amount must be greater than 0.")
                return redirect("dashboard")

            holding, created = Holding.objects.get_or_create(
                user=request.user, coin=coin, defaults={"amount": amount}
            )
            if not created:
                holding.amount = holding.amount + amount
                holding.save(update_fields=["amount"])

            messages.success(request, f"Added {amount} {coin.symbol.upper()} to your portfolio.")
            return redirect("dashboard")

        elif action == "edit":
            holding_id = request.POST.get("holding_id")
            holding = get_object_or_404(Holding, pk=holding_id, user=request.user)

            amount_change_str = (request.POST.get("amount_change") or "").strip()
            new_amount_str = (request.POST.get("new_amount") or "").strip()

            try:
                if amount_change_str:
                    delta = Decimal(amount_change_str)
                    new_amount = holding.amount + delta
                elif new_amount_str:
                    new_amount = Decimal(new_amount_str)
                else:
                    messages.error(request, "Enter an amount to change or set a new amount.")
                    return redirect("dashboard")
            except (InvalidOperation, TypeError):
                messages.error(request, "Please enter a valid number.")
                return redirect("dashboard")

            if new_amount < 0:
                messages.error(request, "Amount cannot be negative.")
                return redirect("dashboard")

            symbol = holding.coin.symbol.upper()
            if new_amount == 0:
                holding.delete()
                messages.success(request, f"Removed {symbol} from your portfolio.")
            else:
                holding.amount = new_amount
                holding.save(update_fields=["amount"])
                messages.success(request, f"Updated {symbol} to {new_amount}.")

            return redirect("dashboard")

        elif action == "delete":
            holding_id = request.POST.get("holding_id")
            holding = get_object_or_404(Holding, pk=holding_id, user=request.user)
            symbol = holding.coin.symbol.upper()
            holding.delete()
            messages.success(request, f"Deleted {symbol} from your portfolio.")
            return redirect("dashboard")

    # -------- GET: search results + holdings display --------
    raw_q = (request.GET.get("q") or "").strip()
    search_results, not_found = [], []

    if raw_q:
        terms = [t for t in re.split(r"[,\s]+", raw_q) if t]
        coins = []
        for t in terms:
            coin = (
                Coin.objects.filter(symbol__iexact=t).first()
                or Coin.objects.filter(name__iexact=t).first()
                or Coin.objects.filter(symbol__istartswith=t).first()
                or Coin.objects.filter(name__istartswith=t).first()
            )
            if coin:
                coins.append(coin)
            else:
                not_found.append(t)

        # De-dup (keep order)
        seen, unique_coins = set(), []
        for c in coins:
            if c.id not in seen:
                seen.add(c.id)
                unique_coins.append(c)

        # Prices for search results (cached)
        ids = [c.coingecko_id for c in unique_coins]
        price_map = get_prices_usd(ids)

        for c in unique_coins:
            search_results.append({
                "coin_id": c.id,
                "symbol": c.symbol.upper(),
                "name": c.name,
                "price_usd": price_map.get(c.coingecko_id, 0.0),
            })

    # User holdings (with prices + totals)
    holdings_qs = (
        Holding.objects.filter(user=request.user)
        .select_related("coin")
        .order_by("coin__symbol")
    )
    holding_ids = [h.coin.coingecko_id for h in holdings_qs]
    holding_price_map = get_prices_usd(holding_ids)

    rows = []
    total_value = Decimal("0")
    for h in holdings_qs:
        price = Decimal(str(holding_price_map.get(h.coin.coingecko_id, 0.0)))
        value = (price * h.amount).quantize(Decimal("0.01"))
        total_value += value
        rows.append({
            "holding_id": h.id,
            "symbol": h.coin.symbol.upper(),
            "name": h.coin.name,
            "amount": h.amount,
            "price": price,
            "value": value,
        })

    ctx = {
        "search_results": search_results,
        "not_found": not_found,
        "prices_ttl": getattr(settings, "PRICES_TTL_SECONDS", 60),
        "holdings": rows,
        "total_value": total_value,
    }
    return render(request, "dashboard/index.html", ctx)
