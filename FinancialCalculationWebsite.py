import streamlit as st
import numpy as np
import pandas as pd

st.title("📊 DCF Valuation App")

st.write("""
This app estimates the intrinsic value of a stock using a Discounted Cash Flow (DCF) model.
Users can enter key valuation assumptions, view the projected cash flows, and compare the estimated
intrinsic value per share to the current market price.
""")

st.info("""
In this version, users manually enter the market price and financial statement data.
In a more advanced version, these values could be retrieved automatically from online financial data sources.
""")

# -----------------------------
# User Inputs
# -----------------------------
st.sidebar.header("Inputs")

ticker = st.sidebar.text_input(
    "Stock Ticker",
    value="AAPL",
    help="Enter the ticker symbol of the company being valued, such as AAPL, MSFT, or TSLA."
)

market_price = st.sidebar.number_input(
    "Current Market Price ($)",
    value=100.0,
    help="Enter the current stock price so the app can compare it to the estimated intrinsic value."
)

revenue = st.sidebar.number_input(
    "Current Revenue ($)",
    value=1000.0,
    help="The company's most recent annual revenue. This is the starting point for the revenue forecast."
)

growth = st.sidebar.number_input(
    "Annual Growth Rate (%)",
    value=5.0,
    help="The expected yearly revenue growth rate during the projection period."
) / 100

margin = st.sidebar.number_input(
    "EBIT Margin (%)",
    value=20.0,
    help="EBIT margin estimates operating profit as a percentage of revenue."
) / 100

tax_rate = st.sidebar.number_input(
    "Tax Rate (%)",
    value=25.0,
    help="The company's estimated tax rate applied to operating income."
) / 100

reinvest = st.sidebar.number_input(
    "Reinvestment Rate (%)",
    value=50.0,
    help="The percentage of after-tax operating profit reinvested back into the business."
) / 100

wacc = st.sidebar.number_input(
    "WACC / Discount Rate (%)",
    value=10.0,
    help="The discount rate used to bring future cash flows back to present value."
) / 100

terminal_growth = st.sidebar.number_input(
    "Terminal Growth (%)",
    value=2.5,
    help="The long-term growth rate assumed after the projection period."
) / 100

years = st.sidebar.slider(
    "Projection Years",
    3,
    10,
    5,
    help="The number of years used in the explicit forecast period."
)

debt = st.sidebar.number_input(
    "Debt ($)",
    value=500.0,
    help="Total company debt, which is subtracted from enterprise value to calculate equity value."
)

cash = st.sidebar.number_input(
    "Cash ($)",
    value=100.0,
    help="Cash and equivalents, which are added back when calculating equity value."
)

shares = st.sidebar.number_input(
    "Shares Outstanding",
    value=100.0,
    help="The number of shares outstanding used to calculate intrinsic value per share."
)

# -----------------------------
# Projection
# -----------------------------
revenues = []
ebits = []
nopats = []
reinvestments = []
fcfs = []

rev = revenue

for t in range(years):
    rev = rev * (1 + growth)
    ebit = rev * margin
    nopat = ebit * (1 - tax_rate)
    reinvestment = nopat * reinvest
    fcf = nopat - reinvestment

    revenues.append(rev)
    ebits.append(ebit)
    nopats.append(nopat)
    reinvestments.append(reinvestment)
    fcfs.append(fcf)

# -----------------------------
# Discounting
# -----------------------------
discount_factors = [(1 / (1 + wacc) ** (t + 1)) for t in range(years)]
pv_fcfs = [fcf * df for fcf, df in zip(fcfs, discount_factors)]

# Terminal value
if wacc > terminal_growth:
    terminal_value = fcfs[-1] * (1 + terminal_growth) / (wacc - terminal_growth)
    pv_terminal = terminal_value / ((1 + wacc) ** years)
else:
    terminal_value = 0
    pv_terminal = 0
    st.warning("WACC must be greater than terminal growth rate for the terminal value formula to work.")

# Enterprise value
enterprise_value = sum(pv_fcfs) + pv_terminal

# Equity value
equity_value = enterprise_value - debt + cash

if shares > 0:
    value_per_share = equity_value / shares
else:
    value_per_share = 0
    st.warning("Shares outstanding must be greater than zero.")

# Market comparison
difference = value_per_share - market_price

if market_price > 0:
    percent_difference = difference / market_price
else:
    percent_difference = 0
    st.warning("Market price must be greater than zero for percentage comparison.")

# -----------------------------
# Output
# -----------------------------
st.header(f"📈 Valuation Results for {ticker.upper()}")

st.metric("Enterprise Value", f"${enterprise_value:,.2f}")
st.metric("Equity Value", f"${equity_value:,.2f}")
st.metric("Estimated Intrinsic Value per Share", f"${value_per_share:,.2f}")
st.metric("Current Market Price", f"${market_price:,.2f}")

if value_per_share > market_price:
    st.success(
        f"Based on this DCF model, {ticker.upper()} appears undervalued by "
        f"${difference:,.2f} per share, or {percent_difference:.2%}."
    )
elif value_per_share < market_price:
    st.error(
        f"Based on this DCF model, {ticker.upper()} appears overvalued by "
        f"${abs(difference):,.2f} per share, or {abs(percent_difference):.2%}."
    )
else:
    st.info(f"Based on this DCF model, {ticker.upper()} appears fairly valued.")

# -----------------------------
# Explanation Section
# -----------------------------
st.header("🧠 How the DCF Model Works")

st.write("""
A Discounted Cash Flow model estimates what a company is worth today based on the cash flows
it is expected to generate in the future.

The model follows these steps:
""")

st.markdown("""
1. **Project revenue** using the expected annual growth rate.
2. **Estimate EBIT** by applying the EBIT margin to projected revenue.
3. **Calculate NOPAT** by subtracting taxes from EBIT.
4. **Estimate Free Cash Flow** by subtracting reinvestment from NOPAT.
5. **Discount future Free Cash Flows** back to today's value using WACC.
6. **Calculate Terminal Value** to estimate the company's value after the projection period.
7. **Calculate Enterprise Value** by adding discounted cash flows and discounted terminal value.
8. **Calculate Equity Value** by subtracting debt and adding cash.
9. **Divide by shares outstanding** to estimate intrinsic value per share.
""")

# -----------------------------
# Key Intermediate Results
# -----------------------------
st.header("🔍 Key Intermediate Results")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Terminal Value", f"${terminal_value:,.2f}")

with col2:
    st.metric("PV of Terminal Value", f"${pv_terminal:,.2f}")

with col3:
    st.metric("Sum of PV of FCFs", f"${sum(pv_fcfs):,.2f}")

# -----------------------------
# Data Table
# -----------------------------
df = pd.DataFrame({
    "Year": np.arange(1, years + 1),
    "Revenue": revenues,
    "EBIT": ebits,
    "NOPAT": nopats,
    "Reinvestment": reinvestments,
    "FCF": fcfs,
    "Discount Factor": discount_factors,
    "PV of FCF": pv_fcfs
})

st.subheader("Projection Table")
st.dataframe(df)

# -----------------------------
# Chart
# -----------------------------
st.subheader("FCF Projection")
st.line_chart(df.set_index("Year")["FCF"])

st.subheader("Revenue Projection")
st.line_chart(df.set_index("Year")["Revenue"])

# -----------------------------
# Assumption Summary
# -----------------------------
st.header("📋 Assumption Summary")

assumptions = pd.DataFrame({
    "Input": [
        "Ticker",
        "Market Price",
        "Current Revenue",
        "Growth Rate",
        "EBIT Margin",
        "Tax Rate",
        "Reinvestment Rate",
        "WACC",
        "Terminal Growth",
        "Projection Years",
        "Debt",
        "Cash",
        "Shares Outstanding"
    ],
    "Value": [
        ticker.upper(),
        f"${market_price:,.2f}",
        f"${revenue:,.2f}",
        f"{growth:.2%}",
        f"{margin:.2%}",
        f"{tax_rate:.2%}",
        f"{reinvest:.2%}",
        f"{wacc:.2%}",
        f"{terminal_growth:.2%}",
        str(years),
        f"${debt:,.2f}",
        f"${cash:,.2f}",
        f"{shares:,.2f}"
    ]
})

st.dataframe(assumptions)