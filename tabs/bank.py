import altair as alt
import streamlit as st
from scripts.notify import notify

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


def amount_color(amount):
    """CSS of an amount: green for a gain, red for an expense."""
    if amount > 0:
        return "color: green"
    if amount < 0:
        return "color: red"
    return ""


def format_money(amount):
    return f"$ {amount:,}".replace(',', ' ')


def format_signed_money(amount):
    """Money with its sign in front, so that st.metric colors it: "+$ 500", "-$ 1 200"."""
    sign = "-" if amount < 0 else "+"
    return f"{sign}{format_money(abs(amount))}"


def render_wallet(wallet, loans, transactions):

    debt = int(loans["remaining"].sum())
    last_amount = int(transactions["amount"].iloc[0]) if not transactions.empty else None

    col_wallet, col_debt, col_net = st.columns(3)

    with col_wallet:
        st.metric(
            "Wallet",
            f"**{format_money(wallet)}**",
            delta=None if last_amount is None else f"{format_signed_money(last_amount)} (last transaction)",
            border=True,
        )

    with col_debt:
        st.metric(
            "Left to repay",
            format_money(debt),
            delta=f"{len(loans)} loan{'s' if len(loans) > 1 else ''} in progress" if debt > 0 else "No debt",
            delta_color="off",
            delta_arrow="off",
            border=True,
        )

    with col_net:
        st.metric(
            "Net balance",
            format_money(wallet - debt),
            help="Wallet minus the principal left to repay.",
            border=True,
        )


TOOLTIP = [
    alt.Tooltip("date:T", title="Date", format="%Y-%m-%d %H:%M"),
    alt.Tooltip("category:N", title="Category"),
    alt.Tooltip("description:N", title="Description"),
    alt.Tooltip("amount:Q", title="Amount ($)", format=",d"),
    alt.Tooltip("balance:Q", title="Balance ($)", format=",d"),
]


def last_movements(transactions, count):
    """The last transactions in chronological order, with their position for the x axis."""
    # The transactions come newest first
    movements = transactions.head(count).iloc[::-1].reset_index(drop=True)
    movements["order"] = movements.index
    return movements


def render_movements_chart(transactions, count=20):
    """Bar chart of the last bank movements, oldest on the left: green for a gain, red for an expense."""

    st.subheader("Bank movements")

    if transactions.empty:
        st.write("ⓘ  No transaction yet.")
        return

    movements = last_movements(transactions, count)
    movements["type"] = movements["amount"].map(lambda amount: "Gain" if amount >= 0 else "Expense")

    chart = (
        alt.Chart(movements)
        .mark_bar()
        .encode(
            x=alt.X("order:O", axis=None),
            y=alt.Y("amount:Q", title=None, axis=alt.Axis(format="~s")),
            color=alt.Color("type:N", scale=alt.Scale(domain=["Gain", "Expense"], range=["#2e9e4f", "#d64545"]), legend=None),
            tooltip=TOOLTIP,
        )
        .properties(height=250)
    )
    st.altair_chart(chart, width="stretch")
    st.caption(f"Last {len(movements)} transactions, oldest on the left.")


def render_wallet_chart(transactions, count=100):
    """Line of the wallet balance after each transaction."""

    st.subheader("Wallet evolution")

    if transactions.empty:
        st.write("ⓘ  No transaction yet.")
        return

    movements = last_movements(transactions, count)

    # The axis goes exactly from the lowest to the highest balance (not from 0)
    low, high = int(movements["balance"].min()), int(movements["balance"].max())
    scale = alt.Scale(domain=[low, high], nice=False) if low < high else alt.Scale(zero=False)

    chart = (
        alt.Chart(movements)
        .mark_line(point=True)
        .encode(
            # One step per transaction, whatever the time between them
            x=alt.X("order:O", title=None, axis=alt.Axis(labels=False, ticks=False)),
            y=alt.Y("balance:Q", title=None, scale=scale, axis=alt.Axis(format="~s")),
            tooltip=TOOLTIP,
        )
        .properties(height=250)
    )
    st.altair_chart(chart, width="stretch")
    st.caption(f"Wallet after each of the last {len(movements)} transactions, oldest on the left.")


def render_new_loan(user_id, loans):

    st.subheader("New loan")

    total_rate = int(loans["rate_percent"].sum())
    st.markdown(f"**Share of contracts taken by the bank:** {total_rate} % (max {MAX_TOTAL_RATE} %)")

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
        st.markdown(f"**Down payment ({DOWN_PAYMENT_PERCENT} %):** {format_money(down_payment)}")
    else:
        st.markdown("**Down payment:** none")
    st.markdown(f"**Amount to repay:** {format_money(amount - down_payment)}")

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
        # Several $ in the same text would be interpreted as a LaTeX formula
        st.info(f"You are about to borrow **{format_money(amount)}**.{down_payment_text} The bank will take **{rate} %** of each completed contract as interest until you have repaid the full loan.".replace("$", "\\$"), icon="ℹ️")
        col_1, col_2 = st.columns(2)
        with col_1:
            if st.button("Confirm", type="primary", width="stretch", key="loan_confirm"):
                refused = take_loan(user_id, amount)
                if refused is None:
                    notify(f"{format_money(amount - down_payment)} added to your wallet", icon="🏦")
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
    # The key changes with the remaining principal: after a repayment, the suggested amount is recomputed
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
            notify(f"{format_money(repaid)} repaid", icon="🏦")
            st.rerun()


def render(user_id):

    loans = get_loans(user_id)
    user_intels = get_user_intels(user_id)

    transactions = get_bank_transactions(user_id)

    render_wallet(int(user_intels['wallet'].iloc[0]), loans, transactions)

    col_movements, col_evolution = st.columns(2)

    with col_movements:
        with st.container(border=True, height="stretch"):
            render_movements_chart(transactions)

    with col_evolution:
        with st.container(border=True, height="stretch"):
            render_wallet_chart(transactions)

    col_new_loan, col_loans = st.columns([1, 2])

    with col_new_loan:
        with st.container(border=True, height="stretch"):
            render_new_loan(user_id, loans)

    with col_loans:
        with st.container(border=True, height="stretch"):
            render_loans(user_id, loans)

    with st.container(border=True):

        st.subheader("Transaction history")

        if transactions.empty:
            st.write("ⓘ  No transaction yet.")
        else:
            styled = transactions.style.apply(lambda column: column.map(amount_color), subset=["amount"])
            st.dataframe(styled, hide_index=True, column_config={
                "date": st.column_config.DatetimeColumn("Date", format="YYYY-MM-DD HH:mm"),
                "category": st.column_config.TextColumn("Category"),
                "description": st.column_config.TextColumn("Description"),
                "amount": st.column_config.NumberColumn("Amount", format="$ %,d"),
                "balance": st.column_config.NumberColumn("Balance", format="$ %,d"),
            })
