"""
Interactive Sales Dashboard  (Week 6 - Seaborn + Plotly)
=======================================================
Usage:
    python dashboard.py                 # build everything into ./visualizations
    python dashboard.py --no-plotly     # skip the interactive (Plotly) outputs
    python dashboard.py --no-gif --no-pdf

Outputs (in ./visualizations):
    01_basics.png ... 06_static_dashboard.png   Seaborn / Matplotlib charts
    interactive_*.html, dashboard.html          Plotly interactive charts + combined page
    sales_dashboard_report.pdf                  PDF report
and ./dashboard_demo.gif                        animated preview of the dashboard
"""
import argparse
import io
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
from matplotlib.ticker import FuncFormatter
from scipy import stats

try:
    import plotly.express as px
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    HAS_PLOTLY = True
except ImportError:  # the Seaborn part still works without Plotly
    HAS_PLOTLY = False

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "visualizations")

# ----------------------------------------------------------------------------
# Cohesive colour scheme (used by every chart)
# ----------------------------------------------------------------------------
NAVY, TEAL, AMBER, ORANGE, CORAL = "#1F3A5F", "#2A9D8F", "#E9C46A", "#F4A261", "#E76F51"
PRODUCT_COLORS = {"Laptop": NAVY, "Tablet": TEAL, "Phone": AMBER, "Headphones": ORANGE, "Monitor": CORAL}
REGION_COLORS = {"North": NAVY, "South": TEAL, "East": AMBER, "West": CORAL}
TIERS = ["Bronze", "Silver", "Gold", "Platinum"]
TIER_COLORS = {"Bronze": ORANGE, "Silver": "#9AA5B1", "Gold": AMBER, "Platinum": NAVY}
SEQ_CMAP = LinearSegmentedColormap.from_list("brand", ["#F4F7FB", TEAL, NAVY])
K_FMT = FuncFormatter(lambda v, _: f"${v / 1e3:,.0f}k")
BRAND = "Sales Analytics  |  Week 6 Interactive Dashboard"


# ----------------------------------------------------------------------------
# Data + theme
# ----------------------------------------------------------------------------
def load_data(path=None):
    """Load sales_data.csv and add the calculated columns used by the charts."""
    path = path or os.path.join(BASE, "sales_data.csv")
    df = pd.read_csv(path, parse_dates=["Date"])
    for col in ["Product", "Region", "Customer_ID"]:
        df[col] = df[col].str.strip()
    df["Month"] = df["Date"].dt.to_period("M").astype(str)
    df["Month_Num"] = df["Date"].dt.month
    df["Weekday"] = df["Date"].dt.day_name()
    df["Weekday_Num"] = df["Date"].dt.dayofweek
    df["Day_of_Month"] = df["Date"].dt.day
    df["Week"] = df["Date"].dt.to_period("W").dt.start_time
    df["Order_Size"] = pd.cut(df["Quantity"], bins=[0, 3, 6, np.inf], labels=["Small (1-3)", "Medium (4-6)", "Large (7+)"])
    # customer segmentation by purchase value: bottom 50% / next 30% / next 15% / top 5%
    df["Customer_Tier"] = pd.qcut(df["Total_Sales"], q=[0, .5, .8, .95, 1], labels=TIERS)
    return df


def set_theme():
    sns.set_theme(style="whitegrid", context="notebook", palette=list(PRODUCT_COLORS.values()),
                  rc={"axes.titleweight": "bold", "axes.titlesize": 13, "axes.labelcolor": "#333333",
                      "axes.edgecolor": "#CCCCCC", "grid.color": "#E6E6E6", "axes.spines.top": False,
                      "axes.spines.right": False, "figure.dpi": 100})


def kpis(df):
    top = df.loc[df["Total_Sales"].idxmax()]
    return {"revenue": df["Total_Sales"].sum(), "orders": len(df), "customers": df["Customer_ID"].nunique(),
            "aov": df["Total_Sales"].mean(), "units": int(df["Quantity"].sum()),
            "top_customer": top["Customer_ID"], "top_value": top["Total_Sales"],
            "best_product": df.groupby("Product")["Total_Sales"].sum().idxmax(),
            "best_region": df.groupby("Region")["Total_Sales"].sum().idxmax()}


def product_order(df):
    return df.groupby("Product")["Total_Sales"].sum().sort_values(ascending=False).index.tolist()


def _save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    return path


# ----------------------------------------------------------------------------
# Seaborn charts
# ----------------------------------------------------------------------------
def fig_basics(df):
    """Day 1: basic seaborn plots with custom colours."""
    fig, axes = plt.subplots(1, 3, figsize=(17, 4.8))
    prod = df.groupby("Product", as_index=False)["Total_Sales"].sum().sort_values("Total_Sales", ascending=False)
    sns.barplot(data=prod, x="Product", y="Total_Sales", hue="Product", palette=PRODUCT_COLORS, legend=False, ax=axes[0])
    axes[0].yaxis.set_major_formatter(K_FMT)
    axes[0].set(title="Revenue by Product", xlabel="", ylabel="")
    for c in axes[0].containers:
        axes[0].bar_label(c, labels=[f"${v / 1e6:.2f}M" for v in c.datavalues], padding=3, fontsize=9)
    axes[0].set_ylim(0, prod["Total_Sales"].max() * 1.15)

    monthly = df.groupby("Month", as_index=False)["Total_Sales"].sum()
    sns.lineplot(data=monthly, x="Month", y="Total_Sales", marker="o", markersize=9, linewidth=3, color=NAVY, ax=axes[1])
    axes[1].yaxis.set_major_formatter(K_FMT)
    axes[1].set(title="Monthly Revenue (Apr = 9 days)", xlabel="", ylabel="")

    sns.scatterplot(data=df, x="Price", y="Quantity", hue="Product", palette=PRODUCT_COLORS, s=70, alpha=.8, ax=axes[2])
    axes[2].set(title="Price vs Quantity")
    axes[2].legend(title="", fontsize=8, ncol=5, frameon=False, loc="upper center", bbox_to_anchor=(.5, -.18), columnspacing=1)
    fig.suptitle("Seaborn basics - custom palette and theme", fontweight="bold", y=1.03)
    fig.tight_layout()
    return fig


def fig_distributions(df):
    """Day 2: box plot + violin plot with statistical annotations."""
    order = product_order(df)
    fig, axes = plt.subplots(1, 2, figsize=(16, 5.5))

    ax = axes[0]
    sns.boxplot(data=df, x="Product", y="Total_Sales", order=order, hue="Product", palette=PRODUCT_COLORS,
                legend=False, width=.6, fliersize=0, ax=ax)
    sns.stripplot(data=df, x="Product", y="Total_Sales", order=order, color="#333333", size=3.5, alpha=.5, jitter=.2, ax=ax)
    med = df.groupby("Product")["Total_Sales"].median()
    for i, p in enumerate(order):
        ax.text(i, med[p], f"{med[p] / 1e3:.0f}k", ha="center", va="center", fontsize=9, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#999999", alpha=.9))
    _, p_prod = stats.kruskal(*[g["Total_Sales"].values for _, g in df.groupby("Product")])
    ax.set(title=f"Sales Distribution by Product\n(boxes = quartiles, labels = median; Kruskal-Wallis p = {p_prod:.2f})",
           xlabel="", ylabel="Order value")
    ax.yaxis.set_major_formatter(K_FMT)

    ax = axes[1]
    reg_order = df.groupby("Region")["Total_Sales"].sum().sort_values(ascending=False).index.tolist()
    sns.violinplot(data=df, x="Region", y="Total_Sales", order=reg_order, hue="Region", palette=REGION_COLORS,
                   inner="quartile", cut=0, legend=False, linewidth=1, ax=ax)
    mean = df.groupby("Region")["Total_Sales"].mean()
    ax.scatter(range(len(reg_order)), [mean[r] for r in reg_order], marker="D", color="white", edgecolor="black", zorder=5, label="Mean")
    ax.legend(frameon=False, loc="upper right")
    _, p_reg = stats.kruskal(*[g["Total_Sales"].values for _, g in df.groupby("Region")])
    ax.set(title=f"Sales Distribution by Region\n(violin = density, lines = quartiles; Kruskal-Wallis p = {p_reg:.2f})",
           xlabel="", ylabel="")
    ax.yaxis.set_major_formatter(K_FMT)
    fig.tight_layout()
    return fig


def fig_heatmaps(df):
    """Day 3: correlation heatmap + custom region x product heatmap."""
    cols = ["Quantity", "Price", "Total_Sales", "Month_Num", "Weekday_Num", "Day_of_Month"]
    corr = df[cols].corr()
    mask = np.triu(np.ones_like(corr, dtype=bool), k=1)
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    sns.heatmap(corr, mask=mask, annot=True, fmt=".2f", cmap=sns.diverging_palette(220, 20, as_cmap=True), vmin=-1, vmax=1,
                square=True, linewidths=.5, cbar_kws={"shrink": .8, "label": "Pearson r"}, ax=axes[0])
    axes[0].set_title("Correlation Matrix (numeric features)")
    pivot = df.pivot_table(values="Total_Sales", index="Region", columns="Product", aggfunc="sum", fill_value=0)
    pivot = pivot[product_order(df)]
    sns.heatmap(pivot / 1e3, annot=True, fmt=",.0f", cmap=SEQ_CMAP, linewidths=.5, cbar_kws={"label": "Revenue ($ thousands)"}, ax=axes[1])
    axes[1].set(title="Revenue Heatmap: Region x Product", xlabel="", ylabel="")
    fig.tight_layout()
    return fig


def fig_grid(df):
    """Day 4: 2x2 subplot grid with one coordinated theme."""
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    order = product_order(df)
    sns.boxplot(data=df, x="Product", y="Price", order=order, hue="Product", palette=PRODUCT_COLORS, legend=False, ax=axes[0, 0])
    axes[0, 0].set(title="Unit Price by Product", xlabel="", ylabel="Price")
    sns.histplot(data=df, x="Total_Sales", bins=15, kde=True, color=NAVY, ax=axes[0, 1])
    axes[0, 1].axvline(df["Total_Sales"].median(), color=CORAL, ls="--", lw=2, label=f"Median ${df['Total_Sales'].median() / 1e3:,.0f}k")
    axes[0, 1].legend(frameon=False)
    axes[0, 1].set(title="Order Value Distribution", xlabel="Order value", ylabel="Orders")
    axes[0, 1].xaxis.set_major_formatter(K_FMT)
    sns.violinplot(data=df, x="Order_Size", y="Total_Sales", hue="Order_Size", palette=[TEAL, AMBER, CORAL], legend=False, cut=0, inner="box", ax=axes[1, 0])
    axes[1, 0].set(title="Order Value by Order Size", xlabel="", ylabel="")
    axes[1, 0].yaxis.set_major_formatter(K_FMT)
    weekly = df.groupby("Week", as_index=False)["Total_Sales"].sum()
    sns.lineplot(data=weekly, x="Week", y="Total_Sales", marker="o", color=TEAL, linewidth=2.5, ax=axes[1, 1])
    axes[1, 1].yaxis.set_major_formatter(K_FMT)
    axes[1, 1].tick_params(axis="x", rotation=30)
    axes[1, 1].set(title="Weekly Revenue", xlabel="", ylabel="")
    fig.suptitle("2 x 2 Dashboard Grid", fontsize=17, fontweight="bold", y=1.0)
    fig.tight_layout()
    return fig


def fig_pairplot(df):
    g = sns.pairplot(df[["Quantity", "Price", "Total_Sales", "Product"]], hue="Product", palette=PRODUCT_COLORS,
                     corner=True, height=2.3, diag_kind="kde", plot_kws=dict(alpha=.7, s=35))
    g.figure.suptitle("Pair Plot of Numeric Features by Product", y=1.02, fontweight="bold")
    return g.figure


def fig_static_dashboard(df):
    """Day 6: all Seaborn charts combined into one branded dashboard image."""
    k = kpis(df)
    fig = plt.figure(figsize=(19, 12.5))
    gs = fig.add_gridspec(3, 3, height_ratios=[.42, 1, 1], hspace=.42, wspace=.25)
    ax = fig.add_subplot(gs[0, :])
    ax.axis("off")
    ax.add_patch(Rectangle((0, 0), 1, 1, transform=ax.transAxes, color=NAVY))
    ax.text(.015, .8, "INTERACTIVE SALES DASHBOARD", color="white", fontsize=22, fontweight="bold", transform=ax.transAxes, va="center")
    ax.text(.985, .8, f"{df['Date'].min():%d %b %Y} - {df['Date'].max():%d %b %Y}", color=AMBER, fontsize=13, ha="right", va="center", transform=ax.transAxes)
    cards = [("Total revenue", f"${k['revenue'] / 1e6:,.2f}M"), ("Orders", f"{k['orders']}"), ("Avg order value", f"${k['aov'] / 1e3:,.0f}k"),
             ("Units sold", f"{k['units']}"), ("Best product", k["best_product"]), ("Best region", k["best_region"])]
    for i, (lab, val) in enumerate(cards):
        x = .085 + i * .165
        ax.text(x, .42, val, color="white", fontsize=20, fontweight="bold", ha="center", transform=ax.transAxes)
        ax.text(x, .12, lab, color="#C9D6E8", fontsize=11, ha="center", transform=ax.transAxes)

    order = product_order(df)
    monthly = df.groupby("Month", as_index=False)["Total_Sales"].sum()
    ax = fig.add_subplot(gs[1, 0])
    sns.barplot(data=monthly, x="Month", y="Total_Sales", color=NAVY, ax=ax)
    ax.bar_label(ax.containers[0], labels=[f"${v / 1e6:.2f}M" for v in monthly["Total_Sales"]], padding=3, fontsize=9)
    ax.set(title="Monthly Revenue (Apr = 9 days)", xlabel="", ylabel="")
    ax.yaxis.set_major_formatter(K_FMT)
    ax.set_ylim(0, monthly["Total_Sales"].max() * 1.15)

    ax = fig.add_subplot(gs[1, 1])
    daily = df.groupby("Date")["Total_Sales"].sum()
    ax.plot(daily.index, daily.values, color="#C8D0DA", marker="o", ms=3, lw=1, label="Daily")
    ax.plot(daily.index, daily.rolling(7).mean(), color=TEAL, lw=3, label="7-day average")
    ax.legend(frameon=False)
    ax.yaxis.set_major_formatter(K_FMT)
    ax.tick_params(axis="x", rotation=30)
    ax.set_title("Daily Revenue Trend")

    ax = fig.add_subplot(gs[1, 2])
    sns.boxplot(data=df, x="Product", y="Total_Sales", order=order, hue="Product", palette=PRODUCT_COLORS, legend=False, width=.6, ax=ax)
    ax.set(title="Order Value Distribution by Product", xlabel="", ylabel="")
    ax.yaxis.set_major_formatter(K_FMT)

    ax = fig.add_subplot(gs[2, 0])
    reg_order = df.groupby("Region")["Total_Sales"].sum().sort_values(ascending=False).index.tolist()
    sns.violinplot(data=df, x="Region", y="Total_Sales", order=reg_order, hue="Region", palette=REGION_COLORS, inner="quartile", cut=0, legend=False, ax=ax)
    ax.set(title="Order Value Distribution by Region", xlabel="", ylabel="")
    ax.yaxis.set_major_formatter(K_FMT)

    ax = fig.add_subplot(gs[2, 1])
    pivot = df.pivot_table(values="Total_Sales", index="Region", columns="Product", aggfunc="sum", fill_value=0)[order]
    sns.heatmap(pivot / 1e3, annot=True, fmt=",.0f", cmap=SEQ_CMAP, linewidths=.5, cbar=False, ax=ax)
    ax.set(title="Revenue ($k): Region x Product", xlabel="", ylabel="")

    ax = fig.add_subplot(gs[2, 2])
    tier = df.groupby("Customer_Tier", observed=True)["Total_Sales"].sum().reindex(TIERS)
    ax.pie(tier, labels=[f"{t}\n{v / tier.sum():.0%}" for t, v in tier.items()], colors=[TIER_COLORS[t] for t in TIERS], startangle=90,
           counterclock=False, wedgeprops=dict(width=.42, edgecolor="white", linewidth=2), textprops=dict(fontsize=10))
    ax.set_title("Revenue by Customer Tier")
    fig.text(.5, .035, BRAND, ha="center", color="#888888", fontsize=10)
    return fig


# ----------------------------------------------------------------------------
# Plotly interactive charts
# ----------------------------------------------------------------------------
def _style(fig, title, height=460):
    fig.update_layout(template="plotly_white", height=height, margin=dict(l=50, r=30, t=70, b=50),
                      title=dict(text=title, x=0.02, font=dict(size=19, color=NAVY)),
                      font=dict(family="Segoe UI, Arial, sans-serif", color="#333333"),
                      hoverlabel=dict(bgcolor="white", font_size=13), colorway=list(PRODUCT_COLORS.values()))
    return fig


def plotly_trend(df):
    """Line chart with hover, range slider and range-selector buttons."""
    daily = df.groupby("Date", as_index=False).agg(Revenue=("Total_Sales", "sum"), Orders=("Total_Sales", "count"))
    daily["Rolling_7d"] = daily["Revenue"].rolling(7, min_periods=1).mean()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=daily["Date"], y=daily["Revenue"], mode="lines+markers", name="Daily revenue",
                             line=dict(color="#B8C4D4", width=1.5), marker=dict(size=5), customdata=daily["Orders"],
                             hovertemplate="%{x|%d %b %Y}<br>Revenue: $%{y:,.0f}<br>Orders: %{customdata}<extra></extra>"))
    fig.add_trace(go.Scatter(x=daily["Date"], y=daily["Rolling_7d"], mode="lines", name="7-day average",
                             line=dict(color=NAVY, width=4), hovertemplate="%{x|%d %b}<br>7-day avg: $%{y:,.0f}<extra></extra>"))
    fig.update_xaxes(rangeslider_visible=True, rangeselector=dict(buttons=[
        dict(count=1, label="1m", step="month", stepmode="backward"),
        dict(count=2, label="2m", step="month", stepmode="backward"),
        dict(step="all", label="All")]))
    fig.update_yaxes(title_text="Revenue ($)", tickformat=",.0f")
    return _style(fig, "Sales Trend - drag the slider or use the range buttons", 520)


def plotly_region_dropdown(df):
    """Bar chart whose region is chosen from a dropdown menu."""
    order = product_order(df)
    regions = ["All regions"] + sorted(df["Region"].unique())
    fig = go.Figure()
    for i, reg in enumerate(regions):
        sub = df if reg == "All regions" else df[df["Region"] == reg]
        rev = sub.groupby("Product")["Total_Sales"].sum().reindex(order).fillna(0)
        fig.add_trace(go.Bar(x=rev.index, y=rev.values, name=reg, visible=(i == 0),
                             marker_color=[PRODUCT_COLORS[p] for p in rev.index],
                             hovertemplate="%{x}<br>Revenue: $%{y:,.0f}<extra>" + reg + "</extra>"))
    buttons = [dict(label=reg, method="update",
                    args=[{"visible": [j == i for j in range(len(regions))]},
                          {"title.text": f"Product revenue - {reg}"}]) for i, reg in enumerate(regions)]
    fig.update_layout(updatemenus=[dict(buttons=buttons, direction="down", x=0.0, y=1.18, xanchor="left", showactive=True)])
    fig.update_yaxes(title_text="Revenue ($)", tickformat=",.0f")
    return _style(fig, "Product revenue - All regions", 480)


def plotly_animation(df):
    """Animated bar chart: cumulative revenue per region, week by week."""
    weekly = df.pivot_table(values="Total_Sales", index="Week", columns="Region", aggfunc="sum", fill_value=0).sort_index()
    cum = weekly.cumsum().reset_index().melt(id_vars="Week", var_name="Region", value_name="Cumulative revenue")
    cum["Week starting"] = cum["Week"].dt.strftime("%d %b %Y")
    fig = px.bar(cum, x="Region", y="Cumulative revenue", color="Region", color_discrete_map=REGION_COLORS,
                 animation_frame="Week starting", range_y=[0, cum["Cumulative revenue"].max() * 1.1], text_auto=".3s")
    fig.update_yaxes(tickformat=",.0f")
    return _style(fig, "Cumulative revenue by region - press Play", 500)


def plotly_treemap(df):
    fig = px.treemap(df, path=[px.Constant("All sales"), "Region", "Product"], values="Total_Sales", color="Total_Sales",
                     color_continuous_scale=[[0, "#E8EEF6"], [.5, TEAL], [1, NAVY]])
    fig.update_traces(hovertemplate="<b>%{label}</b><br>Revenue: $%{value:,.0f}<extra></extra>")
    fig.update_coloraxes(showscale=False)
    return _style(fig, "Revenue treemap: Region > Product (click to drill down)", 500)


def plotly_bubble(df):
    fig = px.scatter(df, x="Price", y="Quantity", size="Total_Sales", color="Product", color_discrete_map=PRODUCT_COLORS,
                     hover_name="Customer_ID", hover_data={"Region": True, "Customer_Tier": True, "Total_Sales": ":,.0f", "Price": ":,.0f"},
                     size_max=38, opacity=.8)
    return _style(fig, "Customer orders: price vs quantity (bubble size = order value)", 500)


def plotly_segments(df):
    fig = px.sunburst(df, path=["Customer_Tier", "Product"], values="Total_Sales", color="Customer_Tier", color_discrete_map=TIER_COLORS)
    fig.update_traces(hovertemplate="<b>%{label}</b><br>Revenue: $%{value:,.0f}<extra></extra>")
    return _style(fig, "Customer segmentation: tier > product mix", 520)


def plotly_box(df):
    fig = px.box(df, x="Product", y="Total_Sales", color="Product", color_discrete_map=PRODUCT_COLORS, points="all",
                 category_orders={"Product": product_order(df)}, hover_data=["Customer_ID", "Region"])
    fig.update_yaxes(title_text="Order value ($)", tickformat=",.0f")
    fig.update_layout(showlegend=False)
    return _style(fig, "Order value distribution by product (hover on any point)", 480)


def plotly_dashboard(df):
    """Day 6: combine KPI indicators and multiple chart types in one layout."""
    k = kpis(df)
    order = product_order(df)
    specs = [[{"type": "indicator"}] * 4,
             [{"type": "xy", "colspan": 3}, None, None, {"type": "domain"}],
             [{"type": "xy", "colspan": 2}, None, {"type": "xy", "colspan": 2}, None],
             [{"type": "xy", "colspan": 2}, None, {"type": "xy", "colspan": 2}, None]]
    fig = make_subplots(rows=4, cols=4, specs=specs, vertical_spacing=.09, horizontal_spacing=.07, row_heights=[.12, .3, .29, .29],
                        subplot_titles=("", "", "", "", "Daily revenue & 7-day average", "Revenue by customer tier",
                                        "Revenue by product", "Revenue heatmap: region x product",
                                        "Order value distribution by product", "Price vs quantity"))
    for col, (label, val, prefix) in enumerate([("Total revenue", k["revenue"], "$"), ("Orders", k["orders"], ""),
                                                ("Avg order value", k["aov"], "$"), ("Units sold", k["units"], "")], start=1):
        fig.add_trace(go.Indicator(mode="number", value=val, title={"text": label, "font": {"size": 14}},
                                   number={"prefix": prefix, "valueformat": ",.0f", "font": {"color": NAVY, "size": 34}}), row=1, col=col)

    daily = df.groupby("Date")["Total_Sales"].sum().reset_index()
    fig.add_trace(go.Scatter(x=daily["Date"], y=daily["Total_Sales"], mode="lines+markers", name="Daily", line=dict(color="#B8C4D4", width=1.5),
                             marker=dict(size=4), hovertemplate="%{x|%d %b}<br>$%{y:,.0f}<extra>Daily</extra>"), row=2, col=1)
    fig.add_trace(go.Scatter(x=daily["Date"], y=daily["Total_Sales"].rolling(7, min_periods=1).mean(), mode="lines", name="7-day average",
                             line=dict(color=NAVY, width=3.5), hovertemplate="%{x|%d %b}<br>$%{y:,.0f}<extra>7-day avg</extra>"), row=2, col=1)

    tier = df.groupby("Customer_Tier", observed=True)["Total_Sales"].sum().reindex(TIERS)
    fig.add_trace(go.Pie(labels=tier.index.tolist(), values=tier.values, hole=.55, sort=False, textinfo="percent",
                         marker=dict(colors=[TIER_COLORS[t] for t in TIERS]), hovertemplate="%{label}<br>$%{value:,.0f}<extra></extra>",
                         showlegend=False), row=2, col=4)

    rev = df.groupby("Product")["Total_Sales"].sum().reindex(order)
    fig.add_trace(go.Bar(x=rev.index, y=rev.values, marker_color=[PRODUCT_COLORS[p] for p in rev.index], showlegend=False,
                         text=[f"${v / 1e6:.2f}M" for v in rev.values], textposition="outside",
                         hovertemplate="%{x}<br>$%{y:,.0f}<extra></extra>"), row=3, col=1)

    piv = df.pivot_table(values="Total_Sales", index="Region", columns="Product", aggfunc="sum", fill_value=0)[order]
    fig.add_trace(go.Heatmap(z=piv.values, x=piv.columns.tolist(), y=piv.index.tolist(), colorscale=[[0, "#F4F7FB"], [.5, TEAL], [1, NAVY]],
                             text=np.round(piv.values / 1e3).astype(int), texttemplate="%{text}k", showscale=False,
                             hovertemplate="%{y} / %{x}<br>$%{z:,.0f}<extra></extra>"), row=3, col=3)

    for p in order:
        sub = df[df["Product"] == p]
        fig.add_trace(go.Box(y=sub["Total_Sales"], name=p, marker_color=PRODUCT_COLORS[p], showlegend=False, boxpoints="outliers"), row=4, col=1)
    for p in order:
        sub = df[df["Product"] == p]
        fig.add_trace(go.Scatter(x=sub["Price"], y=sub["Quantity"], mode="markers", name=p, text=sub["Customer_ID"],
                                 marker=dict(color=PRODUCT_COLORS[p], opacity=.8, size=(sub["Total_Sales"] / df["Total_Sales"].max() * 24 + 6)),
                                 hovertemplate="%{text}<br>Price $%{x:,.0f} x %{y}<extra>" + p + "</extra>"), row=4, col=3)

    fig.update_yaxes(tickformat=",.0f", row=2, col=1)
    fig.update_yaxes(tickformat=",.0f", range=[0, rev.max() * 1.2], row=3, col=1)
    fig.update_yaxes(tickformat=",.0f", row=4, col=1)
    fig.update_xaxes(title_text="Price ($)", row=4, col=3)
    fig.update_yaxes(title_text="Quantity", row=4, col=3)
    fig.update_layout(legend=dict(orientation="h", y=-0.04, x=0.5, xanchor="center", title_text="Product  "))
    return _style(fig, "Sales Dashboard Overview", 1300)


def plotly_figures(df):
    return {"dashboard": plotly_dashboard(df), "trend": plotly_trend(df), "region_dropdown": plotly_region_dropdown(df),
            "animation": plotly_animation(df), "treemap": plotly_treemap(df), "bubble": plotly_bubble(df),
            "segments": plotly_segments(df), "box": plotly_box(df)}


def export_html(df, figs):
    """Write each Plotly chart as HTML + one combined, branded dashboard page."""
    os.makedirs(OUT, exist_ok=True)
    for name, fig in figs.items():
        fig.write_html(os.path.join(OUT, f"interactive_{name}.html"), include_plotlyjs="cdn")
    k = kpis(df)
    cards = "".join(f'<div class="card"><div class="v">{v}</div><div class="l">{l}</div></div>' for l, v in [
        ("Total revenue", f"${k['revenue'] / 1e6:,.2f}M"), ("Orders", k["orders"]), ("Avg order value", f"${k['aov'] / 1e3:,.0f}k"),
        ("Best product", k["best_product"]), ("Best region", k["best_region"])])
    captions = {"dashboard": "Overview", "trend": "Trend explorer", "region_dropdown": "Region filter (dropdown)", "animation": "Animated cumulative revenue",
                "treemap": "Treemap drill-down", "bubble": "Customer orders", "segments": "Customer segmentation", "box": "Distribution by product"}
    body, first = [], True
    for name, fig in figs.items():
        body.append(f'<section><h2>{captions[name]}</h2>' + fig.to_html(full_html=False, include_plotlyjs="cdn" if first else False) + "</section>")
        first = False
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Interactive Sales Dashboard</title>
<style>body{{margin:0;font-family:Segoe UI,Arial,sans-serif;background:#F4F7FB;color:#333}}
header{{background:{NAVY};color:#fff;padding:22px 40px}}header h1{{margin:0;font-size:28px}}header p{{margin:4px 0 0;color:{AMBER}}}
.cards{{display:flex;gap:16px;padding:20px 40px;flex-wrap:wrap}}.card{{background:#fff;border-radius:10px;padding:16px 26px;box-shadow:0 1px 4px #0002;min-width:150px}}
.v{{font-size:26px;font-weight:700;color:{NAVY}}}.l{{color:#777;font-size:13px}}
section{{background:#fff;margin:0 40px 24px;padding:8px 16px;border-radius:10px;box-shadow:0 1px 4px #0002}}
section h2{{color:{NAVY};border-left:5px solid {TEAL};padding-left:10px}}footer{{text-align:center;color:#888;padding:20px}}</style></head>
<body><header><h1>Interactive Sales Dashboard</h1><p>{df['Date'].min():%d %b %Y} - {df['Date'].max():%d %b %Y} | hover, zoom, filter and animate every chart</p></header>
<div class="cards">{cards}</div>{''.join(body)}<footer>{BRAND}</footer></body></html>"""
    with open(os.path.join(OUT, "dashboard.html"), "w", encoding="utf-8") as f:
        f.write(html)


# ----------------------------------------------------------------------------
# Demo GIF (animated preview rendered with matplotlib + Pillow)
# ----------------------------------------------------------------------------
def export_demo_gif(df, path=None, n_anim=36):
    from PIL import Image
    path = path or os.path.join(BASE, "dashboard_demo.gif")
    k = kpis(df)
    order = product_order(df)
    daily = df.groupby("Date")["Total_Sales"].sum().cumsum()
    prod = df.groupby("Product")["Total_Sales"].sum().reindex(order)
    reg = df.groupby("Region")["Total_Sales"].sum().sort_values()
    tier = df.groupby("Customer_Tier", observed=True)["Total_Sales"].sum().reindex(TIERS)

    def frame(t, caption):
        fig = plt.figure(figsize=(9.6, 5.4), dpi=100, facecolor="white")
        gs = fig.add_gridspec(2, 2, left=.07, right=.97, top=.78, bottom=.09, hspace=.5, wspace=.3)
        hd = fig.add_axes([0, .86, 1, .14]); hd.axis("off")
        hd.add_patch(Rectangle((0, 0), 1, 1, transform=hd.transAxes, color=NAVY))
        hd.text(.02, .5, "Interactive Sales Dashboard", color="white", fontsize=17, fontweight="bold", va="center")
        hd.text(.98, .5, f"Revenue ${k['revenue'] * t / 1e6:,.2f}M   |   Orders {int(round(k['orders'] * t))}", color=AMBER, fontsize=12, ha="right", va="center")
        ax = fig.add_subplot(gs[0, 0]); n = max(2, int(len(daily) * t))
        ax.plot(daily.index[:n], daily.values[:n], color=NAVY, lw=3); ax.set_xlim(daily.index[0], daily.index[-1]); ax.set_ylim(0, daily.max() * 1.05)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v / 1e6:.0f}M")); ax.tick_params(labelsize=7); ax.tick_params(axis="x", rotation=25); ax.set_title("Cumulative revenue", fontsize=10)
        ax = fig.add_subplot(gs[0, 1]); ax.bar(prod.index, prod.values * t, color=[PRODUCT_COLORS[p] for p in prod.index])
        ax.set_ylim(0, prod.max() * 1.05); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v / 1e6:.0f}M")); ax.tick_params(labelsize=7); ax.set_title("Revenue by product", fontsize=10)
        ax = fig.add_subplot(gs[1, 0]); ax.barh(reg.index, reg.values * t, color=[REGION_COLORS[r] for r in reg.index])
        ax.set_xlim(0, reg.max() * 1.05); ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v / 1e6:.1f}M")); ax.tick_params(labelsize=8); ax.set_title("Revenue by region", fontsize=10)
        ax = fig.add_subplot(gs[1, 1]); ax.pie(tier.values * max(t, .001), colors=[TIER_COLORS[x] for x in TIERS], startangle=90, counterclock=False,
                                               wedgeprops=dict(width=.42, edgecolor="white"), labels=TIERS if t > .95 else None, textprops=dict(fontsize=8))
        ax.set_title("Customer tiers", fontsize=10)
        fig.text(.5, .02, caption, ha="center", fontsize=9, color="#666666")
        buf = io.BytesIO(); fig.savefig(buf, format="png"); plt.close(fig); buf.seek(0)
        return Image.open(buf).convert("RGB")

    frames, durations = [], []
    for i in range(n_anim):
        t = (1 - np.cos(np.pi * (i + 1) / n_anim)) / 2
        frames.append(frame(t, "Building the dashboard...")); durations.append(70)
    frames.append(frame(1, "Open visualizations/dashboard.html for hover, dropdown, slider and animation")); durations.append(2500)
    frames = [f.quantize(colors=128, method=Image.Quantize.MEDIANCUT) for f in frames]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)
    return path


# ----------------------------------------------------------------------------
# PDF report
# ----------------------------------------------------------------------------
def insights(df):
    k = kpis(df)
    prod = df.groupby("Product")["Total_Sales"].sum().sort_values(ascending=False)
    reg = df.groupby("Region")["Total_Sales"].agg(["sum", "mean"]).sort_values("sum", ascending=False)
    monthly = df.groupby("Month")["Total_Sales"].sum()
    days = df.groupby("Month")["Date"].nunique()
    per_day = (monthly / days)
    corr = df[["Quantity", "Price", "Total_Sales"]].corr()
    _, p_prod = stats.kruskal(*[g["Total_Sales"].values for _, g in df.groupby("Product")])
    _, p_reg = stats.kruskal(*[g["Total_Sales"].values for _, g in df.groupby("Region")])
    top10 = df.nlargest(10, "Total_Sales")["Total_Sales"].sum() / k["revenue"]
    tier = df.groupby("Customer_Tier", observed=True)["Total_Sales"].sum()
    return [
        f"Revenue totals ${k['revenue']:,.0f} from {k['orders']} orders (average ${k['aov']:,.0f}). {prod.index[0]} is the top product with {prod.iloc[0] / k['revenue']:.1%} of revenue.",
        f"{reg.index[0]} and {reg.index[1]} generate {reg['sum'].iloc[:2].sum() / k['revenue']:.0%} of revenue; {reg['mean'].idxmin()} has the lowest average order (${reg['mean'].min():,.0f}).",
        f"Daily revenue is highest in {per_day.idxmax()} (${per_day.max():,.0f}/day) and lowest in {per_day.idxmin()} (${per_day.min():,.0f}/day). The last month is partial, so per-day values are compared.",
        f"Order value is driven mostly by quantity (r = {corr.loc['Quantity', 'Total_Sales']:.2f}) and price (r = {corr.loc['Price', 'Total_Sales']:.2f}); price and quantity are almost uncorrelated (r = {corr.loc['Price', 'Quantity']:.2f}).",
        f"Order values {'differ significantly' if p_reg < .05 else 'do not differ significantly'} by region (Kruskal-Wallis p = {p_reg:.2f}; {reg['mean'].idxmin()} is lowest) and "
        f"{'differ significantly' if p_prod < .05 else 'do not differ significantly'} by product (p = {p_prod:.2f}). With only 100 orders, treat these tests as indicative.",
        f"The top 10 orders make up {top10:.1%} of revenue; the Gold and Platinum tiers (20% of customers) bring {(tier['Gold'] + tier['Platinum']) / tier.sum():.0%} of revenue.",
    ]


def export_pdf_report(df, path=None):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Image as RLImage, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from PIL import Image as PILImage
    path = path or os.path.join(OUT, "sales_dashboard_report.pdf")
    ss = getSampleStyleSheet()
    navy = colors.HexColor(NAVY)
    H1 = ParagraphStyle("H1", parent=ss["Heading1"], textColor=navy, fontSize=16, spaceAfter=6)
    B = ParagraphStyle("B", parent=ss["BodyText"], fontSize=10, leading=14.5, spaceAfter=5)
    BL = ParagraphStyle("BL", parent=B, leftIndent=14, bulletIndent=2)
    W = A4[0] - 4 * cm

    def img(name, w=W):
        p = os.path.join(OUT, name)
        iw, ih = PILImage.open(p).size
        return RLImage(p, width=w, height=w * ih / iw)

    k = kpis(df)
    S = [Spacer(1, 2.5 * cm), Paragraph("INTERACTIVE SALES DASHBOARD", ParagraphStyle("T", parent=ss["Title"], textColor=navy, fontSize=26, leading=32)),
         Paragraph("Sales trends, customer segmentation and product performance", ParagraphStyle("S", parent=B, alignment=1, fontSize=13)),
         Spacer(1, .8 * cm), Paragraph(f"Week 6 Project - Data Visualization with Seaborn and Plotly<br/>Data period: {df['Date'].min():%d %B %Y} - {df['Date'].max():%d %B %Y}",
                                        ParagraphStyle("C", parent=B, alignment=1, fontSize=11, leading=17)), Spacer(1, 1 * cm)]
    t = Table([["Total revenue", "Orders", "Avg order value", "Units sold"],
               [f"${k['revenue']:,.0f}", f"{k['orders']}", f"${k['aov']:,.0f}", f"{k['units']}"],
               ["Best product", "Best region", "Top customer", "Top order"],
               [k["best_product"], k["best_region"], k["top_customer"], f"${k['top_value']:,.0f}"]], colWidths=[W / 4] * 4)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), navy), ("BACKGROUND", (0, 2), (-1, 2), navy), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                           ("TEXTCOLOR", (0, 2), (-1, 2), colors.white), ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                           ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#E8EEF6")), ("BACKGROUND", (0, 3), (-1, 3), colors.HexColor("#E8EEF6")),
                           ("GRID", (0, 0), (-1, -1), .5, colors.white), ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 9)]))
    S += [t, PageBreak(), Paragraph("1. Key Insights", H1)]
    S += [Paragraph(x, BL, bulletText="\u2022") for x in insights(df)]
    S += [Paragraph("2. Dashboard Overview", H1), img("06_static_dashboard.png"), PageBreak(),
          Paragraph("3. Statistical Visualizations", H1), img("02_distributions.png"), Spacer(1, 8), img("03_heatmaps.png"), PageBreak(),
          Paragraph("4. Multi-plot Grid", H1), img("04_grid.png", W * .85), PageBreak(),
          Paragraph("5. Interactive Features (Plotly)", H1),
          Paragraph("The interactive version is delivered as <b>visualizations/dashboard.html</b> (open in any browser). It includes hover tooltips on every chart, a date range slider with "
                    "1m / 2m / All buttons, a region dropdown for product revenue, an animated cumulative-revenue bar chart per region (press Play), a drill-down treemap, a customer "
                    "segmentation sunburst and a bubble chart of individual orders. Individual charts are saved as <i>interactive_*.html</i>.", B),
          Paragraph("6. Design Notes & Limitations", H1)]
    S += [Paragraph(x, BL, bulletText="\u2022") for x in [
        "One cohesive palette (navy, teal, amber, orange, coral) is used consistently: each product and region keeps the same colour in every chart.",
        "The dataset has one order per customer, so segmentation uses order-value tiers (Bronze / Silver / Gold / Platinum) rather than purchase-frequency (RFM) segments.",
        "Only about 14 weeks of data (1 Jan - 9 Apr 2024) are available, and April is a partial month; trends should be treated as indicative.",
        "Currency is not stated in the data and is shown as $."]]

    def footer(c, doc):
        c.saveState(); c.setFont("Helvetica", 8); c.setFillColor(colors.grey)
        c.drawString(2 * cm, 1.2 * cm, BRAND); c.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}"); c.restoreState()
    SimpleDocTemplate(path, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=2 * cm,
                      title="Interactive Sales Dashboard Report").build(S, onLaterPages=footer)
    return path


# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Build the Interactive Sales Dashboard")
    ap.add_argument("--data", default=None, help="path to sales_data.csv")
    ap.add_argument("--no-plotly", action="store_true")
    ap.add_argument("--no-gif", action="store_true")
    ap.add_argument("--no-pdf", action="store_true")
    a = ap.parse_args()

    set_theme()
    df = load_data(a.data)
    print(f"Loaded {len(df)} rows, {df['Date'].min():%Y-%m-%d} to {df['Date'].max():%Y-%m-%d}")

    for name, fn in [("01_basics.png", fig_basics), ("02_distributions.png", fig_distributions), ("03_heatmaps.png", fig_heatmaps),
                     ("04_grid.png", fig_grid), ("05_pairplot.png", fig_pairplot), ("06_static_dashboard.png", fig_static_dashboard)]:
        fig = fn(df)
        print("saved", _save(fig, name))
        plt.close(fig)

    if a.no_plotly:
        print("Plotly outputs skipped (--no-plotly)")
    elif not HAS_PLOTLY:
        print("Plotly is not installed -> run: pip install plotly   (interactive HTML skipped)")
    else:
        export_html(df, plotly_figures(df))
        print("saved interactive HTML files + visualizations/dashboard.html")
    if not a.no_gif:
        print("saved", export_demo_gif(df))
    if not a.no_pdf:
        print("saved", export_pdf_report(df))


if __name__ == "__main__":
    main()
