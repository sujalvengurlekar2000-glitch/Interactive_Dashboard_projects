from dash import Dash, html, dcc, Input, Output, State
import pandas as pd
import plotly.express as px
import sqlite3


# CONNECT DATABASE
conn = sqlite3.connect("database.db")


# LOAD DATASET
df = pd.read_csv("indian_retail_sales_dataset.csv")


# STORE DATA INTO DATABASE
df.to_sql(
    "sales_data",
    conn,
    if_exists="replace",
    index=False
)


# LOAD DATA FROM DATABASE
df = pd.read_sql("SELECT * FROM sales_data", conn)


# CLEAN COLUMN SPACES
df.columns = df.columns.str.strip()


# CONVERT DATE COLUMN
df['Order_Date'] = pd.to_datetime(df['Order_Date'])


# CREATE DASH APP
app = Dash(__name__)


# STATIC CHARTS
trend_chart = px.line(
    df,
    x="Order_Date",
    y="Sales",
    title="Sales Trend Over Time"
)

category_chart = px.pie(
    df,
    names="Category",
    values="Sales",
    title="Sales by Category"
)

top_products_chart = px.bar(
    df.groupby("Product_Name")["Sales"]
      .sum()
      .sort_values(ascending=False)
      .head(10)
      .reset_index(),
    x="Sales",
    y="Product_Name",
    title="Top 10 Products by Sales",
    orientation="h"
)

profit_state_chart = px.bar(
    df.groupby("State")["Profit"]
      .sum()
      .sort_values(ascending=False)
      .head(10)
      .reset_index(),
    x="State",
    y="Profit",
    title="Top 10 States by Profit"
)

platform_chart = px.bar(
    df.groupby("Platform")["Sales"]
      .sum()
      .reset_index(),

    x="Platform",
    y="Sales",

    title="Platform-wise Sales Comparison"
)


# DASHBOARD LAYOUT
app.layout = html.Div([

    html.H1(
        "📊 Interactive Sales Dashboard",
        style={'textAlign': 'center'}
    ),

    # KPI CARDS
    html.Div([

        html.Div([
            html.H3("Total Sales"),
            html.H4(id="total_sales_kpi")
        ], style={'width': '30%', 'display': 'inline-block'}),

        html.Div([
            html.H3("Total Profit"),
            html.H4(id="total_profit_kpi")
        ], style={'width': '30%', 'display': 'inline-block'}),

        html.Div([
            html.H3("Total Orders"),
            html.H4(id="total_orders_kpi")
        ], style={'width': '30%', 'display': 'inline-block'})

    ]),

    # CITY FILTER
    dcc.Dropdown(
        options=[{'label': city, 'value': city}
                 for city in df['City'].unique()],
        value=df['City'].iloc[0],
        id="city_filter"
    ),

    # CATEGORY FILTER
    dcc.Dropdown(
        options=[{'label': category, 'value': category}
                 for category in df['Category'].unique()],
        value=df['Category'].iloc[0],
        id="category_filter"
    ),

    # STATE FILTER
    dcc.Dropdown(
        options=[{'label': state, 'value': state}
                 for state in df['State'].unique()],
        value=df['State'].iloc[0],
        id="state_filter"
    ),

    # PLATFORM FILTER
    dcc.Dropdown(
        options=[{'label': platform, 'value': platform}
                 for platform in df['Platform'].unique()],
        value=df['Platform'].iloc[0],
        id="platform_filter"
    ),

    # PAYMENT FILTER
    dcc.Dropdown(
        options=[{'label': payment, 'value': payment}
                 for payment in df['Payment_Mode'].unique()],
        value=df['Payment_Mode'].iloc[0],
        id="payment_filter"
    ),

    # CUSTOMER FILTER
    dcc.Dropdown(
        options=[{'label': customer, 'value': customer}
                 for customer in df['Customer_Type'].unique()],
        value=df['Customer_Type'].iloc[0],
        id="customer_filter"
    ),

    # DATE FILTER
    dcc.DatePickerRange(
        start_date=df['Order_Date'].min(),
        end_date=df['Order_Date'].max(),
        id="date_filter"
    ),

    # MAIN GRAPH
    dcc.Graph(id="sales_chart"),

    # STATIC GRAPHS
    dcc.Graph(figure=trend_chart),
    dcc.Graph(figure=category_chart),
    dcc.Graph(figure=top_products_chart),
    dcc.Graph(figure=profit_state_chart),
    dcc.Graph(figure=platform_chart),

    # DOWNLOAD BUTTON
    html.Button(
        "Download Filtered Data",
        id="download_button"
    ),

    dcc.Download(id="download_data")

])


# CALLBACK FUNCTION
@app.callback(
    Output("sales_chart", "figure"),
    Output("total_sales_kpi", "children"),
    Output("total_profit_kpi", "children"),
    Output("total_orders_kpi", "children"),

    Input("city_filter", "value"),
    Input("category_filter", "value"),
    Input("state_filter", "value"),
    Input("platform_filter", "value"),
    Input("payment_filter", "value"),
    Input("customer_filter", "value"),
    Input("date_filter", "start_date"),
    Input("date_filter", "end_date")
)

def update_chart(
        city,
        category,
        state,
        platform,
        payment,
        customer,
        start_date,
        end_date
):

    filtered_df = df[

        (df['City'] == city) &
        (df['Category'] == category) &
        (df['State'] == state) &
        (df['Platform'] == platform) &
        (df['Payment_Mode'] == payment) &
        (df['Customer_Type'] == customer) &
        (df['Order_Date'] >= start_date) &
        (df['Order_Date'] <= end_date)

    ]

    fig = px.bar(
        filtered_df,
        x="Sub_Category",
        y="Sales",
        title=f"{category} Sales in {city}"
    )

    total_sales = "₹ {:,.0f}".format(filtered_df["Sales"].sum())
    total_profit = "₹ {:,.0f}".format(filtered_df["Profit"].sum())
    total_orders = filtered_df.shape[0]

    return fig, total_sales, total_profit, total_orders


# DOWNLOAD CALLBACK
@app.callback(
    Output("download_data", "data"),
    Input("download_button", "n_clicks"),
    State("city_filter", "value"),
    State("category_filter", "value"),
    State("state_filter", "value"),
    State("date_filter", "start_date"),
    State("date_filter", "end_date"),
    prevent_initial_call=True
)

def download_filtered_data(
        n_clicks,
        city,
        category,
        state,
        start_date,
        end_date
):

    filtered_df = df[

        (df['City'] == city) &
        (df['Category'] == category) &
        (df['State'] == state) &
        (df['Order_Date'] >= start_date) &
        (df['Order_Date'] <= end_date)

    ]

    return dcc.send_data_frame(
        filtered_df.to_csv,
        "filtered_sales_data.csv"
    )


# RUN APP
app.run(debug=True)