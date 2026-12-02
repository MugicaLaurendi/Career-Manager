from scripts.config import CONFIG


# Loan offers: amount borrowed ($) -> interest (% taken from the reward of each contract)
LOAN_OFFERS = {int(amount): int(rate) for amount, rate in CONFIG["loans"]["offers"].items()}

# Maximum total interest across all current loans (%): the pilot always keeps a share of the contract
MAX_TOTAL_RATE = CONFIG["loans"]["max_total_rate"]

# Down payment (% of the amount borrowed), except for exempt offers
DOWN_PAYMENT_PERCENT = CONFIG["loans"]["down_payment_percent"]
NO_DOWN_PAYMENT_OFFERS = {int(amount) for amount in CONFIG["loans"]["no_down_payment_offers"]}


def get_down_payment(amount):
    """Down payment in dollars required to take out an offer."""

    return 0 if amount in NO_DOWN_PAYMENT_OFFERS else amount * DOWN_PAYMENT_PERCENT // 100


def get_interest(reward, rate_percent):
    """Interest in whole dollars taken from a contract reward."""

    return int(reward) * int(rate_percent) // 100
