import streamlit as st

from scripts.database_requests import (
    get_bank_transactions,
    get_loans,
    get_user_intels,
    repay_loan,
    take_loan,
)
from scripts.loans import DOWN_PAYMENT_PERCENT, LOAN_OFFERS, MAX_TOTAL_RATE, get_down_payment

REFUSALS = {
    "rate": "This loan would exceed the maximum share. Repay another loan first.",
    "down_payment": "You don't have enough money for the down payment.",
}


def format_money(amount):
    return f"$ {amount:,}".replace(',', ' ')


def render_new_loan(user_id, loans):

    st.subheader("New loan")

    total_rate = int(loans["rate_percent"].sum())
    st.markdown(f"**Share of contracts taken by the bank :** {total_rate} % (max {MAX_TOTAL_RATE} %)")

    amount = st.selectbox(
        "Loan offer",
        list(LOAN_OFFERS),
        format_func=lambda value: f"{format_money(value)} - {LOAN_OFFERS[value]} % of each contract",
        key="loan_offer",
    )
    rate = LOAN_OFFERS[amount]
    down_payment = get_down_payment(amount)
    wallet = int(get_user_intels(user_id)['wallet'].iloc[0])

    if down_payment > 0:
        st.markdown(f"**Down payment ({DOWN_PAYMENT_PERCENT} %) :** {format_money(down_payment)}")
    else:
        st.markdown("**Down payment :** none")
    st.markdown(f"**Amount to repay :** {format_money(amount - down_payment)}")

    refusal = None
    if total_rate + rate > MAX_TOTAL_RATE:
        refusal = "rate"
    elif down_payment > 0 and wallet < down_payment:
        refusal = "down_payment"
    if refusal:
        st.warning(REFUSALS[refusal])

    @st.dialog("Confirm the loan", width="medium")
    def confirm_loan():
        down_payment_text = f" A down payment of **{format_money(down_payment)}** will be taken from your wallet and deducted from the amount to repay." if down_payment > 0 else ""
        # Plusieurs $ dans un même texte seraient interprétés comme une formule LaTeX
        st.info(f"You are about to borrow **{format_money(amount)}**.{down_payment_text} The bank will take **{rate} %** of each completed contract as interest until you have repaid the full loan.".replace("$", "\\$"), icon="ℹ️")
        col_1, col_2 = st.columns(2)
        with col_1:
            if st.button("Confirm", type="primary", width="stretch", key="loan_confirm"):
                refused = take_loan(user_id, amount)
                if refused is None:
                    st.toast(f"{format_money(amount - down_payment)} added to your wallet", icon="🏦")
                    st.rerun()
                else:
                    st.warning(REFUSALS[refused])
        with col_2:
            if st.button("Decline", type="secondary", width="stretch", key="loan_decline"):
                st.rerun()

    if st.button(f"Borrow {format_money(amount)}", type="primary", disabled=refusal is not None, key="loan_borrow"):
        confirm_loan()


def render_loans(user_id, loans):

    st.subheader("Current loans")

    if loans.empty:
        st.write("ⓘ  You have no loan to repay.")
        return

    st.dataframe(loans, hide_index=True, column_config={
        "id": st.column_config.NumberColumn("Loan", format="#%d"),
        "start_date": st.column_config.DateColumn("Start date"),
        "amount": st.column_config.NumberColumn("Amount", format="$ %,d"),
        "remaining": st.column_config.NumberColumn("Left to repay", format="$ %,d"),
        "rate_percent": st.column_config.NumberColumn("Share of contracts", format="%d %%"),
        "interest_paid": st.column_config.NumberColumn("Interest paid", format="$ %,d"),
    })

    remaining_by_id = {int(row.id): int(row.remaining) for row in loans.itertuples()}
    wallet = int(get_user_intels(user_id)['wallet'].iloc[0])

    col_1, col_2, col_3 = st.columns([1, 1, 1], vertical_alignment="bottom")

    with col_1:
        loan_id = st.selectbox("Loan to repay", list(remaining_by_id), format_func=lambda value: f"#{value}")

    remaining = remaining_by_id[loan_id]
    # La clé change avec le capital restant : après un remboursement, le montant proposé est recalculé
    key = f"{loan_id}_{remaining}"

    with col_2:
        amount = st.number_input("Amount to repay ($)", min_value=0, max_value=remaining,
                                 value=max(min(remaining, wallet), 0), step=1000, key=f"repay_amount_{key}")

    with col_3:
        clicked = st.button(f"Repay {format_money(amount)}", type="primary", disabled=amount <= 0, key=f"repay_button_{key}")

    if clicked:
        repaid = repay_loan(user_id, loan_id, amount)
        if repaid is None:
            st.warning("You don't have enough money to repay this amount.")
        else:
            st.toast(f"{format_money(repaid)} repaid", icon="🏦")
            st.rerun()


def render(user_id):

    loans = get_loans(user_id)

    col_new_loan, col_loans = st.columns([1, 2])

    with col_new_loan:
        with st.container(border=True, height="stretch"):
            render_new_loan(user_id, loans)

    with col_loans:
        with st.container(border=True, height="stretch"):
            render_loans(user_id, loans)

    with st.container(border=True):

        st.subheader("Transaction history")

        transactions = get_bank_transactions(user_id)
        if transactions.empty:
            st.write("ⓘ  No transaction yet.")
        else:
            st.dataframe(transactions, hide_index=True, column_config={
                "date": st.column_config.DatetimeColumn("Date", format="YYYY-MM-DD HH:mm"),
                "category": st.column_config.TextColumn("Category"),
                "description": st.column_config.TextColumn("Description"),
                "amount": st.column_config.NumberColumn("Amount", format="$ %,d"),
                "balance": st.column_config.NumberColumn("Balance", format="$ %,d"),
            })
