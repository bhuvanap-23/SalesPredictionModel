from pathlib import Path
import json
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from engine import evaluate

st.set_page_config(
    page_title="FreshPrice • Pricing dashboard", page_icon=":material/sell:", layout="wide"
)
ROOT = Path(__file__).parent / "data"


@st.cache_data
def load():
    return (
        pd.read_csv(ROOT / "grid.csv"),
        pd.read_csv(ROOT / "history.csv"),
        json.loads((ROOT / "metrics.json").read_text()),
    )


grid, hist, metrics = load()
from datetime import date, timedelta


def html(text):
    st.markdown(text, unsafe_allow_html=True)


html("<style>" + (ROOT.parent / "style.css").read_text() + "</style>")
paths = {
    "store": "M3 10v11h18V10M2 10l2-7h16l2 7M2 10q3 5 6 0 4 5 8 0 3 5 6 0M9 21v-6h6v6",
    "box": "M3 7l9-5 9 5v10l-9 5-9-5z M3 7l9 5 9-5M12 12v10 M7.5 4.5l9 5",
    "sliders": "M3 7h5m6 0h7M3 17h9m6 0h3M8 7a3 3 0 1 0 6 0 3 3 0 1 0-6 0M12 17a3 3 0 1 0 6 0 3 3 0 1 0-6 0",
    "profit": "M3 18l7-7 4 4 7-9M14 6h7v7",
    "leaf": "M5 18Q-1 4 21 3Q22 24 5 18ZM3 21l12-12",
    "rate": "M12 3a9 9 0 1 0 9 9h-9zM16 2v6h6a8 8 0 0 0-6-6Z",
    "tag": "M3 3h9l10 10-9 9L3 12zM8 7a1 1 0 1 0 0 2 1 1 0 1 0 0-2",
    "calc": "M5 3h14v18H5z M8 7h8M9 12h.1M15 12h.1M9 16h.1M15 16h.1",
}


def icon(name, n=18):
    return f'<svg width="{n}" height="{n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="{paths[name]}"/></svg>'


def label(name, title):
    html(f'<div class="section">{icon(name)}{title}</div>')


def reset():
    for k in list(st.session_state):
        del st.session_state[k]


with st.sidebar:
    html(
        """<div class="brand"><svg width="36" height="36" viewBox="0 0 36 36"><rect width="36" height="36" rx="11" fill="#345370"/><path d="M8 23 Q6 9 28 7 Q29 28 13 26 L23 13Z" fill="#dce8f4"/><path d="M8 29L21 16" stroke="white" stroke-width="2"/></svg><span>Fresh<em>Price</em></span></div>"""
    )
    label("store", "Product and store")
    p = st.selectbox(
        "Product",
        [41, 122, 554, 127, 631, 6, 638, 4],
        format_func=lambda x: f"Product {x:03}",
        key="input44",
    )
    s = st.selectbox(
        "Store",
        sorted(grid[grid.product_id == p].store_id.unique().tolist()),
        format_func=lambda x: f"Store {x:03}",
        key="input45",
    )
    label("box", "Batch details")
    stock = st.number_input("Units on hand", 0, 100000, 240, 10, key="input47")
    days = st.slider("Days left to sell", 1, 7, 2, key="input48")
    a, b = st.columns(2)
    price = a.number_input("List price ($)", 0.10, 1000.0, 5.0, 0.25, key="input50")
    cost = b.number_input("Unit cost ($)", 0.0, 1000.0, 2.0, 0.25, key="input51")
    label("sliders", "Pricing rules")
    cap = st.slider("Maximum discount (%)", 0, 40, 40, 5, key="input53")
    penalty = st.slider(
        "Waste penalty ($ / unit)",
        0.0,
        10.0,
        1.0,
        0.25,
        help="Zero maximizes profit. Raise this to prioritize fewer leftovers. This is a preference, not a cash expense.",
        key="input54",
    )
    with st.expander("Unit conversion"):
        scale = st.number_input(
            "Units per normalized sale", 1, 10000, 100, 5, key="input56"
        )
        st.caption(
            "Assumed conversion for the simulation. The source does not disclose physical quantities."
        )
    st.button("Reset scenario", width="stretch", on_click=reset)
g = grid[(grid.product_id == p) & (grid.store_id == s)]
t, daily, best = evaluate(g, stock, days, price, cost, scale, penalty, cap)
r = t.loc[best]
base = t.loc[0]
saved = int(base.waste - r.waste)


def cash(x):
    return f"-${abs(x):,.2f}" if x < 0 else f"${x:,.2f}"


def delta(x):
    return ("+" if x > 0 else "") + cash(x)


start = date(2024, 6, 26)
end = start + timedelta(days - 1)
window = (
    start.strftime("%b %d")
    + ((" – " + end.strftime("%b %d")) if days > 1 else "")
    + ", 2024"
)
html(f"""<div class="top"><div><div class="headline">Pricing dashboard</div>
<div class="meta">Product {p:03}<i></i>Store {s:03}<i></i>{window}</div></div>
<div class="badge">{icon('calc',16)} Batch simulation</div></div>""")
if stock == 0:
    st.info("Increase units on hand to compare pricing strategies.")
if cost > price:
    st.warning(
        "Unit cost exceeds list price. Selling the entire batch at full price would still result in a loss."
    )
action = (
    "No stock to price"
    if not stock
    else ("Keep the list price" if not best else f"Apply a {best}% discount")
)
duration = "1 day" if days == 1 else f"{days} days"
detail = (
    f"Expected to sell <b>{r.sold:,} of {stock:,}</b> units in <b>{duration}</b>."
    if stock
    else "Enter a positive inventory to see a recommendation."
)
price_display = (
    f'<div class="prices"><div>List price<strong>{cash(price)}</strong></div><span aria-hidden="true">→</span><div>New price<strong>{cash(r.price)}</strong></div></div>'
    if stock and best else f'<div class="prices"><div>List price<strong>{cash(price)}</strong></div></div>' if stock else ""
)
html(
    f"""<div class="hero"><div>
<div class="tag">{icon('tag',17)} Recommended price</div>
<div class="action">{action}</div><div class="detail">{detail}</div></div>{price_display}</div>"""
)


def gain(amount, text):
    cls = "good" if amount > 0 else "bad" if amount < 0 else ""
    return f'<span class="{cls}">{text}</span>'


def tile(symbol, title, value, note, fg, bg):
    return f'<div class="kpi"><div class="klabel"><span class="icon" style="color:{fg};background:{bg}">{icon(symbol)}</span>{title}</div><div class="num">{value}</div><div class="note">{note}</div></div>'


profit_change = r.profit - base.profit
cards = [
    tile(
        "profit",
        "Batch profit",
        cash(r.profit),
        gain(profit_change, delta(profit_change)) + " vs. list price",
        "#315a82",
        "#dfeaf3",
    ),
    tile(
        "box",
        "Units sold",
        f"{r.sold:,}",
        gain(saved, f"{saved:+,}") + " vs. list price",
        "#4b6286",
        "#e1e7f1",
    ),
    tile(
        "leaf",
        "Units wasted",
        f"{r.waste:,}",
        gain(saved, f"{-saved:+,}") + " vs. list price",
        "#805e77",
        "#f0e6ed",
    ),
    tile(
        "rate",
        "Sell-through",
        f"{r.sold/stock:.1%}" if stock else "—",
        f"{cash(r.revenue)} revenue",
        "#635d89",
        "#e9e8f2",
    ),
]
html('<div class="kpis">' + "".join(cards) + "</div>")


def chart(fig, money=False, legend=False, height=235):
    fig.update_layout(
        height=height,
        margin=dict(l=5, r=12, t=15, b=6),
        plot_bgcolor="#f4f6f8",
        paper_bgcolor="#f4f6f8",
        font=dict(color="#516172", size=12),
        hovermode="x unified",
        showlegend=legend,
        legend=dict(orientation="h", y=1.02, yanchor="bottom"),
        bargap=0.32,
        barcornerradius=5,
    )
    fig.update_xaxes(showgrid=False, fixedrange=True, automargin=True)
    fig.update_yaxes(
        gridcolor="#d8e0e6",
        griddash="dot",
        zerolinecolor="#b9c6d1",
        rangemode="tozero",
        tickprefix="$" if money else "",
        fixedrange=True,
        automargin=True,
        nticks=6,
    )
    st.plotly_chart(fig, config={"displayModeBar": False}, width="stretch", theme=None)


def heading(name, subtitle):
    html(f'<div class="ctitle">{name}</div><div class="fine">{subtitle}</div>')


compare, forecast, about = st.tabs(
    ["Pricing options", "Demand forecast", "Model report"]
)
with compare:
    a, b = st.columns(2, gap="medium")
    labels = [f"{i}%" for i in t.index]
    accent = "#345370"
    gray = "#c6cbd0"
    for col, metric, title in [
        (a, "profit", "Profit by discount"),
        (b, "waste", "Unsold units at expiry"),
    ]:
        with col, st.container(key="chart_" + metric):
            html(
                f'<div class="ctitle">{title}</div><div class="chartkey"><span class="dot"></span>{best}% recommended · {cash(r.profit) if metric=="profit" else str(r.waste)+" units"}</div>'
            )
            colors = [
                (
                    accent
                    if i == best
                    else (
                        ("#9caebf" if metric == "profit" else "#786893")
                        if t.loc[i, "eligible"]
                        else gray
                    )
                )
                for i in t.index
            ]
            fig = go.Figure()
            if metric == "profit":
                fig.add_bar(
                    x=labels,
                    y=t.profit,
                    marker_color=colors,
                    name="Profit",
                    hovertemplate="$%{y:,.2f}<extra></extra>",
                )
            else:
                fig.add_scatter(
                    x=labels,
                    y=t.waste,
                    mode="lines+markers",
                    line=dict(width=3, color="#786893"),
                    fill="tozeroy",
                    fillcolor="rgba(181,159,192,.12)",
                    name="Waste",
                    marker=dict(
                        size=[14 if i == best else 8 for i in t.index],
                        color=colors,
                        line=dict(width=1.5, color="#f4f6f8"),
                    ),
                    cliponaxis=False,
                    hovertemplate="%{y:,} units<extra></extra>",
                )
            fig.update_xaxes(type="category", tickangle=0)
            chart(fig, money=metric == "profit")
    if not t.eligible.all():
        st.caption(
            "Gray marks discounts excluded because fewer than 50 observations support them."
        )
    with st.container(key="compare"):
        heading(
            "Compare a custom discount",
            "Move the slider to see how your choice compares with the recommended price.",
        )
        choices = list(map(int, t.index))
        custom = st.select_slider(
            "What-if discount",
            options=choices,
            value=choices[min(len(choices) - 1, choices.index(best) + 2)],
            format_func=lambda i: f"{i}%",
            disabled=len(choices) == 1,
        )
        x = t.loc[custom]
        if custom == best:
            st.caption("This matches the recommendation.")
        else:
            html(
                f'<div class="summary">At <b>{custom}% off</b> ({cash(x.price)} per unit), expect <b>{x.sold:,} sales</b>. Compared with {best}% off, profit changes by {gain(x.profit-r.profit,delta(x.profit-r.profit))} and waste by {gain(r.waste-x.waste,f"{x.waste-r.waste:+,} units")}.</div>'
            )
        if not x.eligible:
            st.warning(
                "Limited historical support. Treat this discount as exploratory only."
            )
    heading(
        "All pricing options",
        "Score = batch profit − waste penalty × unsold units. The highest eligible score wins.",
    )
    rows = []
    for i, row in t.iterrows():
        cls = "chosen" if i == best else "excluded" if not row.eligible else ""
        flag = (
            "Recommended"
            if i == best
            else "Limited data" if not row.eligible else "Custom" if i == custom else ""
        )
        cells = [
            f"{i}% <small>{flag}</small>",
            cash(row.price),
            f"{row.demand:,}",
            f"{row.sold:,}",
            f"{row.waste:,}",
            cash(row.revenue),
            cash(row.profit),
            f"{row.score:,.2f}",
        ]
        rows.append(
            f'<tr class="{cls}">'
            + "".join("<td>" + v + "</td>" for v in cells)
            + "</tr>"
        )
    heads = "".join(
        f"<th>{item}</th>"
        for item in [
            "Discount",
            "Price",
            "Demand",
            "Sold",
            "Waste",
            "Revenue",
            "Profit",
            "Score",
        ]
    )
    html(
        '<div class="panel"><table><thead><tr>'
        + heads
        + "</tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table></div>"
    )
    display = t.rename_axis("discount_pct").reset_index()
    display["chosen"] = display.discount_pct == best
    export = display.assign(
        product=p,
        store=s,
        inventory=stock,
        days=days,
        list_price=price,
        unit_cost=cost,
        units_per_normalized_sale=scale,
        waste_penalty=penalty,
        scenario="simulation",
    )
    st.download_button(
        "Download comparison CSV",
        export.to_csv(index=False),
        f"pricing-{p}-{s}.csv",
        "text/csv",
        icon=":material/download:",
    )
with forecast:
    with st.container(key="demand"):
        heading(
            "Daily demand before the inventory limit",
            "Predicted units at each selected discount. The sales estimate is capped by available stock.",
        )
        fig = go.Figure()
        for i, c in zip(
            dict.fromkeys([0, best, custom]), ["#91a6b8", "#345370", "#906f8d"]
        ):
            fig.add_bar(
                x=[
                    (start + timedelta(int(d) - 1)).strftime("%a, %b %d")
                    for d in daily.index
                ],
                y=daily[i],
                name=f"{i}% off",
                marker_color=c,
                hovertemplate="%{y:.1f} units<extra></extra>",
            )
        chart(fig, legend=True, height=310)
        st.dataframe(
            daily.rename(columns=lambda x: f"{x}% off").rename_axis("Day").round(1),
            width="stretch",
        )
    h = hist[(hist.product_id == p) & (hist.store_id == s)]
    with st.container(key="history"):
        heading(
            "Sales history",
            "90 days of observed sales in normalized units. Mauve points mark days with stockouts.",
        )
        fig = go.Figure(
            go.Scatter(
                x=h.dt,
                y=h.sale_amount,
                name="Sales",
                mode="lines",
                line_color="#345370",
                fill="tozeroy",
                fillcolor="#e0e9f2",
            )
        )
        z = h[h.stock_hour6_22_cnt > 0]
        fig.add_scatter(
            x=z.dt,
            y=z.sale_amount,
            name="Stockout day",
            mode="markers",
            marker_color="#875985",
        )
        chart(fig, height=285)
        st.caption(
            f"{len(z)} days with stockouts were excluded from the training targets for this profile."
        )
with about:
    heading(
        "LightGBM validation",
        "Forecast error on the held-out week. Lower values indicate more accurate predictions.",
    )
    metrics_cards = [
        tile(
            "rate",
            "Model WAPE",
            f"{metrics['wape']:.2%}",
            "LightGBM",
            "#315a82",
            "#dfeaf3",
        ),
        tile(
            "rate",
            "Baseline WAPE",
            f"{metrics['baseline']:.2%}",
            "7-day average",
            "#4b6286",
            "#e1e7f1",
        ),
        tile(
            "box",
            "Test records",
            f"{metrics['rows']:,}",
            "Eligible observations",
            "#805e77",
            "#f0e6ed",
        ),
        tile("store", "Store profiles", "40", "5 per product", "#635d89", "#e9e8f2"),
    ]
    html('<div class="kpis">' + "".join(metrics_cards) + "</div>")
    st.write(
        f"Trained on a sample of {metrics['train']:,} daily records from March 28 to June 25, 2024. Evaluated on {metrics['rows']:,} eligible records from June 26 to July 2 using recorded discounts."
    )
    st.table(
        pd.DataFrame(
            [
                {
                    "Scope": name,
                    "Model WAPE": f"{m['wape']:.2%}",
                    "7-day mean WAPE": f"{m['baseline']:.2%}",
                    "MAE (normalized)": round(m["mae"], 3),
                }
                for name, m in [
                    ("All 8 products", metrics),
                    (f"Product {p}", metrics["products"][str(p)]),
                ]
            ]
        )
    )
    st.markdown("""
**Reading the results**  
Lower errors are better. WAPE divides total absolute error by total observed sales. The model uses prior in-stock sales, historical discounts, weekday, forecast horizon, product and proposed markdown. Each forecast uses the same June 25 cutoff.

**How the recommendation works**  
The planner tests one fixed discount for the batch in 5-point increments. Profit equals revenue minus the purchase cost of the entire batch. Score equals profit minus the selected penalty times leftover units. The highest score wins, with ties favoring smaller discounts. Nearby rows count in-stock product observations across stores rounded to the nearest 5% discount.

**Limits**  
Sales are normalized. Conversion, shelf life, inventory, costs and prices are assumptions. All leftovers count as waste. Historical discounts are observational and cannot prove a discount caused extra sales. This tool uses point estimates and does not measure actual waste savings.

[FreshRetailNet-50K · Dingdong Limited](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · Filtered and transformed for this simulation.
""")
html(
    '<div class="fine">FreshPrice &nbsp; · &nbsp; FreshRetailNet-50K sales history &nbsp; · &nbsp; Inventory, prices, unit conversion and waste are simulated.</div>'
)
