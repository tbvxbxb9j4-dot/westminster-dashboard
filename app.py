# =============================================================================
# Money in UK Politics — Interactive Dashboard
# =============================================================================
# This dashboard converts the Section 2 analysis from hw3-sql.ipynb into an
# interactive Dash application.
#
# Data source: sky-westminster-files.db (SQLite)
# Tables used: payments, members, parties, party_donations
#
# Chart types used:
#   - px.bar       (Plotly equivalent of sns.barplot from notebook Cell 39)
#   - px.histogram (from 06_interactivity_plotly.py, Examples B–C)
#
# All SQL logic preserved from 01_northwind_SQL.ipynb patterns:
#   - pd.read_sql_query() with SQLite connection
#   - JOIN, GROUP BY, SUM, COUNT, CASE WHEN, subqueries
# =============================================================================

import sqlite3
import pandas as pd
import plotly.express as px
from dash import Dash, html, dcc, dash_table, Input, Output

# =============================================================================
# 1. DATABASE CONNECTION AND DATA LOADING
# =============================================================================
# Using pd.read_sql_query() as shown in 01_northwind_SQL.ipynb

import os

# Resolve database path relative to wherever app.py lives,
# so it works both locally and on Render.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Check data/ subfolder first, then root folder
if os.path.exists(os.path.join(BASE_DIR, "data", "sky-westminster-files.db")):
    DB_PATH = os.path.join(BASE_DIR, "data", "sky-westminster-files.db")
else:
    DB_PATH = os.path.join(BASE_DIR, "sky-westminster-files.db")

conn = sqlite3.connect(DB_PATH)


# ── Task 2.2 pattern: JOIN + GROUP BY + SUM ──────────────────────────────────
# From 01_northwind_SQL.ipynb Cell 33 (join then GROUP BY + aggregation)
sql_mp_totals = '''
SELECT m.name AS mp_name,
       par.name AS party_name,
       SUM(p.value) AS total_payments
FROM payments p
JOIN members m ON p.member_id = m.id
JOIN parties par ON m.party_id = par.id
GROUP BY m.name, par.name
ORDER BY total_payments DESC
'''
df_mp_totals = pd.read_sql_query(sql_mp_totals, conn)


# ── Task 2.2 detail: all entity–MP payment pairs ─────────────────────────────
sql_mp_detail = '''
SELECT m.name AS mp_name,
       par.name AS party_name,
       p.entity,
       SUM(p.value) AS total_value
FROM payments p
JOIN members m ON p.member_id = m.id
JOIN parties par ON m.party_id = par.id
GROUP BY m.name, par.name, p.entity
ORDER BY total_value DESC
'''
df_mp_detail = pd.read_sql_query(sql_mp_detail, conn)


# ── Task 2.3 pattern: subquery for grand total ───────────────────────────────
# From 01_northwind_SQL.ipynb Cell 33 (subquery approach)
sql_entity_pct = '''
SELECT p.entity,
       m.name AS mp_name,
       SUM(p.value) AS total_donated,
       (SUM(p.value) / (SELECT SUM(value) FROM payments)) * 100 AS pct
FROM payments p
JOIN members m ON p.member_id = m.id
GROUP BY p.entity, m.name
ORDER BY pct DESC
'''
df_entity_pct = pd.read_sql_query(sql_entity_pct, conn)


# ── Task 2.4 pattern: CASE WHEN + COUNT(DISTINCT) ────────────────────────────
# From 01_northwind_SQL.ipynb Cell 19 (CASE WHEN) and 02_duckdb_arrow.ipynb
sql_donor_type = '''
SELECT p.entity,
       COUNT(DISTINCT par.id) AS num_parties,
       SUM(p.value) AS grand_total,
       CASE WHEN COUNT(DISTINCT par.id) = 1 THEN 'Single-party'
            ELSE 'Multi-party'
       END AS donor_type
FROM payments p
JOIN members m ON p.member_id = m.id
JOIN parties par ON m.party_id = par.id
GROUP BY p.entity
ORDER BY grand_total DESC
'''
df_donor_type = pd.read_sql_query(sql_donor_type, conn)


# ── Task 2.5 pattern: GROUP BY two columns + strftime ─────────────────────────
sql_party_yearly = '''
SELECT strftime('%Y', pd.date) AS year,
       p.name AS party_name,
       SUM(pd.value) AS total_donations
FROM party_donations pd
JOIN parties p ON pd.party_id = p.id
WHERE strftime('%Y', pd.date) IN ('2020', '2021', '2022')
GROUP BY year, p.name
ORDER BY year, total_donations DESC
'''
df_party_yearly = pd.read_sql_query(sql_party_yearly, conn)


# ── Party donations raw (for histogram) ───────────────────────────────────────
sql_party_donations_raw = '''
SELECT pd.value,
       p.name AS party_name,
       strftime('%Y', pd.date) AS year
FROM party_donations pd
JOIN parties p ON pd.party_id = p.id
WHERE strftime('%Y', pd.date) IN ('2020', '2021', '2022')
'''
df_party_donations_raw = pd.read_sql_query(sql_party_donations_raw, conn)

conn.close()


# =============================================================================
# 2. PARTY COLOUR PALETTE
# =============================================================================
# Taken directly from notebook Cell 39 (party_palette dictionary)
# The parties table has a 'background' column with hex colour codes.

party_palette = {
    "Alba Party": "#0015ff",
    "Alliance": "#C0C0C0",
    "Conservative": "#0000ff",
    "Democratic Unionist Party": "#800000",
    "Green Party": "#78b82a",
    "Independent": "#C0C0C0",
    "Labour": "#ff0000",
    "Liberal Democrats": "#f8a428",
    "Plaid Cymru": "#3f8428",
    "Scottish National Party": "#fcf28f",
    "Sinn Féin": "#99CC00",
    "Social Democratic & Labour Party": "#CCFFCC",
}


# =============================================================================
# 3. DASH APP SETUP
# =============================================================================

app = Dash(__name__)
server = app.server  # for gunicorn deployment


# =============================================================================
# 4. LAYOUT — Three tabs matching the action plan
# =============================================================================

app.layout = html.Div([

    # ── Title ─────────────────────────────────────────────────────────────────
    html.H1("Money in UK Politics",
            style={"textAlign": "center", "marginBottom": "5px",
                   "fontFamily": "Arial, sans-serif"}),
    html.P("Exploring the flow of money through Westminster",
           style={"textAlign": "center", "color": "#666",
                  "marginBottom": "20px", "fontFamily": "Arial, sans-serif"}),

    # ── Tabs ──────────────────────────────────────────────────────────────────
    dcc.Tabs(id="tabs", value="tab-1", children=[
        dcc.Tab(label="MP Payments", value="tab-1"),
        dcc.Tab(label="Donor Analysis", value="tab-2"),
        dcc.Tab(label="Party Donations by Year", value="tab-3"),
    ]),

    html.Div(id="tab-content", style={"padding": "20px"}),

])


# =============================================================================
# 5. CALLBACKS
# =============================================================================

# ── Tab switching ─────────────────────────────────────────────────────────────
@app.callback(
    Output("tab-content", "children"),
    Input("tabs", "value")
)
def render_tab(tab):
    if tab == "tab-1":
        return tab1_layout()
    elif tab == "tab-2":
        return tab2_layout()
    elif tab == "tab-3":
        return tab3_layout()


# ─────────────────────────────────────────────────────────────────────────────
# TAB 1: MP Payments Overview
# ─────────────────────────────────────────────────────────────────────────────

def tab1_layout():
    return html.Div([
        html.H2("Which MPs Receive the Most Money?"),

        html.Label("Number of MPs to display:"),
        dcc.Dropdown(
            id="top-n-dropdown",
            options=[
                {"label": "Top 10", "value": 10},
                {"label": "Top 20", "value": 20},
                {"label": "Top 50", "value": 50},
            ],
            value=20,
            clearable=False,
            style={"width": "200px", "marginBottom": "20px"}
        ),

        dcc.Graph(id="mp-bar-chart"),

        html.H3("All MP–Entity Payment Pairs", style={"marginTop": "30px"}),
        dash_table.DataTable(
            id="mp-detail-table",
            columns=[
                {"name": "MP", "id": "mp_name"},
                {"name": "Party", "id": "party_name"},
                {"name": "Entity", "id": "entity"},
                {"name": "Total (£)", "id": "total_value", "type": "numeric",
                 "format": dash_table.FormatTemplate.money(0)},
            ],
            data=df_mp_detail.to_dict("records"),
            page_size=15,
            sort_action="native",
            filter_action="native",
            style_table={"overflowX": "auto"},
            style_cell={"textAlign": "left", "padding": "8px",
                        "fontFamily": "Arial, sans-serif", "fontSize": "13px"},
            style_header={"fontWeight": "bold", "backgroundColor": "#f0f0f0"},
        ),
    ])


@app.callback(
    Output("mp-bar-chart", "figure"),
    Input("top-n-dropdown", "value")
)
def update_mp_bar(top_n):
    """
    Horizontal bar chart of top MPs by total payments, colour-coded by party.
    px.bar is the Plotly equivalent of sns.barplot used in notebook Cell 39.
    """
    plot_df = df_mp_totals.head(top_n).iloc[::-1]  # reverse for horizontal

    fig = px.bar(
        data_frame=plot_df,
        x="total_payments",
        y="mp_name",
        color="party_name",
        color_discrete_map=party_palette,
        orientation="h",
        hover_name="mp_name",  # from 06_interactivity_plotly.py Example C
        title=f"Top {top_n} MPs by Total Payments Received (£)",
        template="plotly_white",  # from 06_interactivity_plotly.py Example A
    )

    # .update_layout() pattern from 06_interactivity_plotly.py Example B
    fig.update_layout(
        yaxis_title=None,
        xaxis_title="Total Payments (£)",
        legend_title="Party",
        height=max(500, top_n * 30),
        margin=dict(l=200),  # extra left margin so MP names aren't cut off
        font=dict(size=14),
    )

    # .update_traces() pattern from 06_interactivity_plotly.py Example B
    fig.update_traces(marker_line_width=0.5, marker_line_color="white")

    return fig


# ─────────────────────────────────────────────────────────────────────────────
# TAB 2: Donor Analysis
# ─────────────────────────────────────────────────────────────────────────────

def tab2_layout():
    return html.Div([
        html.H2("Donor Analysis"),

        # ── Donor type summary ────────────────────────────────────────────────
        html.Div([
            html.Div([
                html.H3("Single vs Multi-Party Donors"),

                html.Label("Filter by donor type:"),
                dcc.Dropdown(
                    id="donor-type-dropdown",
                    options=[
                        {"label": "All", "value": "All"},
                        {"label": "Single-party", "value": "Single-party"},
                        {"label": "Multi-party", "value": "Multi-party"},
                    ],
                    value="All",
                    clearable=False,
                    style={"width": "200px", "marginBottom": "20px"}
                ),

                dcc.Graph(id="donor-type-bar"),
                dcc.Graph(id="top-entities-bar"),
            ]),
        ]),

        # ── Big donor threshold ───────────────────────────────────────────────
        html.Div([
            html.H3("Entities Exceeding a % of All Donations",
                     style={"marginTop": "30px"}),
            html.Label("Adjust % threshold:"),
            dcc.Slider(
                id="pct-slider",
                min=1, max=10, step=0.5, value=5,
                marks={i: f"{i}%" for i in range(1, 11)},
            ),
            dash_table.DataTable(
                id="big-donor-table",
                columns=[
                    {"name": "Entity", "id": "entity"},
                    {"name": "MP", "id": "mp_name"},
                    {"name": "Total Donated (£)", "id": "total_donated",
                     "type": "numeric",
                     "format": dash_table.FormatTemplate.money(0)},
                    {"name": "% of All Payments", "id": "pct",
                     "type": "numeric",
                     "format": {"specifier": ".2f"}},
                ],
                data=[],
                page_size=15,
                sort_action="native",
                style_table={"overflowX": "auto"},
                style_cell={"textAlign": "left", "padding": "8px",
                            "fontFamily": "Arial, sans-serif",
                            "fontSize": "13px"},
                style_header={"fontWeight": "bold",
                              "backgroundColor": "#f0f0f0"},
            ),
        ]),
    ])


@app.callback(
    Output("donor-type-bar", "figure"),
    Input("donor-type-dropdown", "value")
)
def update_donor_type_bar(dtype):
    """
    Bar chart showing count of single-party vs multi-party donors.
    """
    if dtype == "All":
        plot_df = df_donor_type
    else:
        plot_df = df_donor_type[df_donor_type["donor_type"] == dtype]

    counts = plot_df["donor_type"].value_counts().reset_index()
    counts.columns = ["donor_type", "count"]

    fig = px.bar(
        data_frame=counts,
        x="donor_type",
        y="count",
        color="donor_type",
        color_discrete_map={
            "Single-party": "#4771b2",
            "Multi-party": "#cf3759",
        },
        title="Number of Entities by Donor Type",
        template="plotly_white",
    )

    fig.update_layout(
        showlegend=False,
        xaxis_title=None,
        yaxis_title="Number of Entities",
    )
    fig.update_traces(marker_line_width=1, marker_line_color="white")

    return fig


@app.callback(
    Output("top-entities-bar", "figure"),
    Input("donor-type-dropdown", "value")
)
def update_top_entities_bar(dtype):
    """
    Top 20 entities by total donated, coloured by donor type.
    """
    if dtype == "All":
        plot_df = df_donor_type.head(20)
    else:
        plot_df = (df_donor_type[df_donor_type["donor_type"] == dtype]
                   .head(20))

    plot_df = plot_df.iloc[::-1]  # reverse for horizontal layout

    fig = px.bar(
        data_frame=plot_df,
        x="grand_total",
        y="entity",
        color="donor_type",
        color_discrete_map={
            "Single-party": "#4771b2",
            "Multi-party": "#cf3759",
        },
        orientation="h",
        hover_name="entity",
        title=f"Top 20 Entities by Total Donated (£) — {dtype}",
        template="plotly_white",
    )

    fig.update_layout(
        yaxis_title=None,
        xaxis_title="Total Donated (£)",
        legend_title="Donor Type",
        height=550,
    )
    fig.update_traces(marker_line_width=0.5, marker_line_color="white")

    return fig


@app.callback(
    Output("big-donor-table", "data"),
    Input("pct-slider", "value")
)
def update_big_donor_table(threshold):
    """
    Filter entity–MP pairs that exceed the chosen % threshold.
    Mirrors Task 2.3 with HAVING pct > threshold.
    """
    filtered = df_entity_pct[df_entity_pct["pct"] > threshold]
    return filtered.to_dict("records")


# ─────────────────────────────────────────────────────────────────────────────
# TAB 3: Party Donations by Year
# ─────────────────────────────────────────────────────────────────────────────

def tab3_layout():
    return html.Div([
        html.H2("Party Donations by Year (2020–2022)"),

        html.Label("Filter by year:"),
        dcc.Dropdown(
            id="year-dropdown",
            options=[
                {"label": "All Years", "value": "All"},
                {"label": "2020", "value": "2020"},
                {"label": "2021", "value": "2021"},
                {"label": "2022", "value": "2022"},
            ],
            value="All",
            clearable=False,
            style={"width": "200px", "marginBottom": "20px"}
        ),

        dcc.Graph(id="party-yearly-bar"),

        html.H3("Distribution of Individual Donation Amounts",
                 style={"marginTop": "30px"}),
        dcc.Graph(id="donation-histogram"),
    ])


@app.callback(
    Output("party-yearly-bar", "figure"),
    Input("year-dropdown", "value")
)
def update_party_yearly_bar(year):
    """
    Grouped bar chart of donations by party per year.
    This is the Plotly equivalent of the sns.barplot in notebook Cell 39,
    using the same party_palette colour mapping.
    """
    if year == "All":
        plot_df = df_party_yearly.copy()
    else:
        plot_df = df_party_yearly[df_party_yearly["year"] == year].copy()

    plot_df["year"] = plot_df["year"].astype(str)

    # Party order by total (same logic as notebook Cell 39)
    party_order = (
        plot_df.groupby("party_name")["total_donations"].sum()
        .sort_values(ascending=False)
        .index.tolist()
    )

    fig = px.bar(
        data_frame=plot_df,
        x="year",
        y="total_donations",
        color="party_name",
        color_discrete_map=party_palette,
        category_orders={"party_name": party_order},
        barmode="group",
        title="Conservatives have captured the majority of political donations",
        template="plotly_white",
    )

    fig.update_layout(
        xaxis_title=None,
        yaxis_title="Total Donations (£)",
        legend_title="Party",
        height=550,
        font=dict(size=14),
    )
    fig.update_traces(marker_line_width=1, marker_line_color="white")

    return fig


@app.callback(
    Output("donation-histogram", "figure"),
    Input("year-dropdown", "value")
)
def update_donation_histogram(year):
    """
    Histogram of individual donation amounts, faceted by party.
    Follows the px.histogram + facet_col pattern from
    06_interactivity_plotly.py Example B.
    """
    if year == "All":
        plot_df = df_party_donations_raw.copy()
    else:
        plot_df = df_party_donations_raw[
            df_party_donations_raw["year"] == year
        ].copy()

    # Cap at £100K to focus on the bulk of donations — the vast majority
    # are under £100K and the long tail to £500K left most of the chart empty
    plot_df = plot_df[plot_df["value"] <= 100_000]

    # Top 3 parties by total donations only
    top3 = (
        plot_df.groupby("party_name")["value"].sum()
        .sort_values(ascending=False)
        .head(3)
        .index.tolist()
    )
    plot_df = plot_df[plot_df["party_name"].isin(top3)]

    fig = px.histogram(
        data_frame=plot_df,
        x="value",
        color="party_name",
        color_discrete_map=party_palette,
        facet_col="party_name",
        facet_col_wrap=3,
        nbins=30,
        category_orders={"party_name": top3},
        title="Distribution of Individual Donations — Top 3 Parties (capped at £100K)",
        template="plotly_white",
    )

    # .update_layout() and .update_traces() from 06_interactivity_plotly.py
    fig.update_layout(
        showlegend=False,  # redundant due to facet titles
        yaxis_title="Count",
        xaxis_title="Donation Amount (£)",
        height=500,
        font=dict(size=14),
    )
    fig.update_traces(marker_line_width=1, marker_line_color="white")

    return fig


# =============================================================================
# 6. RUN THE APP
# =============================================================================

if __name__ == "__main__":
    app.run(debug=True)
