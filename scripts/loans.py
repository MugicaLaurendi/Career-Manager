# Loan offers: amount borrowed ($) -> interest (% taken from the reward of each contract)
LOAN_OFFERS = {
    10_000: 5,
    50_000: 10,
    250_000: 15,
    1_000_000: 20,
    5_000_000: 25,
}

# Maximum total interest across all current loans (%): the pilot always keeps a share of the contract
MAX_TOTAL_RATE = 50

# Down payment (% of the amount borrowed), except for exempt offers
DOWN_PAYMENT_PERCENT = 25
NO_DOWN_PAYMENT_OFFERS = {10_000}


def get_down_payment(amount):
    """Down payment in dollars required to take out an offer."""

    return 0 if amount in NO_DOWN_PAYMENT_OFFERS else amount * DOWN_PAYMENT_PERCENT // 100


def get_interest(reward, rate_percent):
    """Interest in whole dollars taken from a contract reward."""

    return int(reward) * int(rate_percent) // 100
