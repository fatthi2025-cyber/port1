import pandas as pd
from dash import Dash, dcc, html, dash_table, no_update
from dash.dependencies import Input, Output, State
import plotly.express as px
import os

# --- 1. تجهيز البيانات ---
app = Dash(__name__, external_stylesheets=[
    "https://cdnjs.cloudflare.com/ajax/libs/font-awesome/4.7.0/css/font-awesome.min.css"
])

# سطر مهم جداً للاستضافة السحابية
server = app.server 

try:
    # استخدام اسم الملف مباشرة (تأكد أن الملف بجانب الكود)
    path = 'Book1.xlsx'
    
    # التأكد من وجود الملف قبل القراءة لتجنب الانهيار
    if not os.path.exists(path):
        raise FileNotFoundError(f"لم يتم العثور على الملف: {path}")

    df = pd.read_excel(path, sheet_name='Static_Data')
    df.columns = [c.strip() for c in df.columns]
    df['Date'] = pd.to_datetime(df['Date'])
    
    months_ar = {
        'January': 'يناير', 'February': 'فبراير', 'March': 'مارس', 'April': 'أبريل',
        'May': 'مايو', 'June': 'يونيو', 'July': 'يوليو', 'August': 'أغسطس',
        'September': 'سبتمبر', 'October': 'أكتوبر', 'November': 'نوفمبر', 'December': 'ديسمبر'
    }
    df['Month_Name'] = df['Date'].dt.month_name().map(months_ar)
    df['Month_Num'] = df['Date'].dt.month
    col_sales = 'Sale_amount_USD_' if 'Sale_amount_USD_' in df.columns else 'Sale_amount_USD'

except Exception as e:
    print(f"خطأ في تحميل الملف: {e}")
    # وضع بيانات فارغة مؤقتاً لتجنب توقف السيرفر عند الرفع
    df = pd.DataFrame(columns=['Month_Name', 'Agent', 'Area', 'Cost_NIS', 'Profit_NIS', 'Month_Num'])

# --- 2. تصميم الواجهة (نفس التصميم السابق) ---
app.layout = html.Div(style={'direction': 'rtl', 'padding': '20px', 'fontFamily': 'Arial'}, children=[
    html.H1("لوحة تحكم التحليل المالي", style={'textAlign': 'center'}),
    
    # الفلاتر
    html.Div([
        dcc.Dropdown(id='month-dp', options=[{'label': m, 'value': m} for m in df['Month_Name'].unique()], multi=True, placeholder="اختر الشهر"),
        dcc.Dropdown(id='agent-dp', options=[{'label': a, 'value': a} for a in df['Agent'].unique()], multi=True, placeholder="اختر الوكيل"),
    ], style={'display': 'flex', 'gap': '20px', 'marginBottom': '20px'}),

    # زر التنزيل
    html.Div([
        html.Button([html.I(className="fa fa-download"), " تنزيل إكسيل"], id="btn-excel"),
        dcc.Download(id="download-xlsx"),
    ], style={'marginBottom': '20px'}),

    # الرسوم والجدول
    dcc.Graph(id='fig-month'),
    dash_table.DataTable(
        id='main-table',
        fill_width=False,
        style_cell={'textAlign': 'center', 'minWidth': '120px'},
        page_size=10
    )
])

# --- 3. الدوال التفاعلية (Callbacks) ---
@app.callback(
    [Output('fig-month', 'figure'), Output('main-table', 'data'), Output('main-table', 'columns')],
    [Input('month-dp', 'value'), Input('agent-dp', 'value')]
)
def update_ui(months, agents):
    dff = df.copy()
    if months: dff = dff[dff['Month_Name'].isin(months)]
    if agents: dff = dff[dff['Agent'].isin(agents)]
    
    fig = px.line(dff.groupby('Month_Name')['Profit_NIS'].sum().reset_index(), x='Month_Name', y='Profit_NIS', title="الأرباح")
    cols = [{"name": i, "id": i} for i in dff.columns if i != 'Month_Num']
    return fig, dff.to_dict('records'), cols

@app.callback(
    Output("download-xlsx", "data"),
    Input("btn-excel", "n_clicks"),
    [State('month-dp', 'value'), State('agent-dp', 'value')],
    prevent_initial_call=True
)
def export(n, m, a):
    dff = df.copy()
    if m: dff = dff[dff['Month_Name'].isin(m)]
    if a: dff = dff[dff['Agent'].isin(a)]
    return dcc.send_data_frame(dff.to_excel, "Data_Report.xlsx", index=False)

if __name__ == '__main__':
    app.run(debug=True)