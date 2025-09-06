from django.db import models
from decimal import Decimal
from django.conf import settings

# Create your models here.

class Coin(models.Model):
    symbol = models.CharField(max_length=20, unique=True)      # e.g. "btc"
    name = models.CharField(max_length=100)                    # e.g. "Bitcoin"
    coingecko_id = models.CharField(max_length=100, unique=True)  # e.g. "bitcoin"

    def __str__(self):
        return f"{self.symbol.upper()} - {self.name}"
    
class Holding(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="holdings",
    )
    coin = models.ForeignKey(
        "portfolio.Coin",
        on_delete=models.CASCADE,
        related_name="holdings",
    )
    # How much of the coin the user owns
    amount = models.DecimalField(
        max_digits=20, decimal_places=8, default=Decimal("0")
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # Ensure one row per (user, coin)
        constraints = [
            models.UniqueConstraint(
                fields=["user", "coin"], name="unique_user_coin"
            ),
            models.CheckConstraint(
                check=models.Q(amount__gte=0),
                name="holding_amount_nonnegative",
            ),
        ]
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["coin"]),
        ]

    def __str__(self):
        return f"{self.user} — {self.coin.symbol.upper()} ({self.amount})"