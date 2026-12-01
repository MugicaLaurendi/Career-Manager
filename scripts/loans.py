# Offres de prêt : montant emprunté ($) -> intérêts (% prélevé sur la récompense de chaque contrat)
LOAN_OFFERS = {
    10_000: 5,
    50_000: 10,
    250_000: 15,
    1_000_000: 20,
    5_000_000: 25,
}

# Total maximal des intérêts de tous les prêts en cours (%) : il reste toujours une part du contrat au pilote
MAX_TOTAL_RATE = 50

# Apport personnel (% du montant emprunté), sauf pour les offres qui en sont dispensées
DOWN_PAYMENT_PERCENT = 25
NO_DOWN_PAYMENT_OFFERS = {10_000}


def get_down_payment(amount):
    """Apport en dollars à verser pour souscrire une offre."""

    return 0 if amount in NO_DOWN_PAYMENT_OFFERS else amount * DOWN_PAYMENT_PERCENT // 100


def get_interest(reward, rate_percent):
    """Intérêts en dollars entiers prélevés sur la récompense d'un contrat."""

    return int(reward) * int(rate_percent) // 100
