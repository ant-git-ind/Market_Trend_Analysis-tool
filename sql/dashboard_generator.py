import json
import shutil
import uuid
from pathlib import Path
from copy import deepcopy
from datetime import datetime

root = Path(r'D:\internship\sql\Power BI Project.pbip).Report')
pages = root / 'definition' / 'pages'

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')

def uid():
    return uuid.uuid4().hex[:20]

def literal(value):
    return {'expr': {'Literal': {'Value': value}}}

def color(value):
    return {'solid': {'color': literal("'" + value + "'")}}

def projection(table, field, kind='column', agg=0):
    source = {'Expression': {'SourceRef': {'Entity': table}}, 'Property': field}
    if kind == 'measure':
        expression = {'Measure': source}
        ref = table + '.' + field
    elif kind == 'aggregate':
        expression = {'Aggregation': {'Expression': {'Column': source}, 'Function': agg}}
        ref = ('Sum' if agg == 0 else 'Average') + '(' + table + '.' + field + ')'
    else:
        expression = {'Column': source}
        ref = table + '.' + field
    return {'field': expression, 'queryRef': ref, 'nativeQueryRef': field}

metadata = read(pages / 'pages.json')
original = pages / metadata['pageOrder'][0]
page_template = read(original / 'page.json')
card_template = next((read(p) for p in original.glob('visuals/*/visual.json') if read(p).get('visual', {}).get('visualType') == 'cardVisual'), None)
if card_template is None:
    raise SystemExit('No card template found. Restore the original report first.')
backup = root.parent / ('report_backup_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
shutil.copytree(root, backup)
print('Backup:', backup)

stage = root.parent / ('report_stage_' + uid())
shutil.copytree(root, stage)
output = stage / 'definition' / 'pages'
for p in output.iterdir():
    if p.is_dir():
        shutil.rmtree(p)

order = []

def page(title):
    name = uid()
    data = deepcopy(page_template)
    data.update(name=name, displayName=title, width=1920, height=1080)
    write(output / name / 'page.json', data)
    order.append(name)
    return name

def visual(page_id, title, typ, fields, x, y, w, h):
    name = uid()
    data = deepcopy(card_template)
    data.pop('filterConfig', None)
    data['name'] = name
    z = len(list((output / page_id).glob('visuals/*')))
    data['position'] = dict(x=x,y=y,z=z*1000,width=w,height=h,tabOrder=z*1000)
    v = data['visual']
    v['visualType'] = typ
    v['query'] = {'queryState': {role: {'projections': items} for role, items in fields.items()}}
    v.pop('objects', None)
    v['visualContainerObjects'] = {
        'title': [{'properties': {'show': literal('true'), 'text': literal("'" + title + "'"), 'fontColor': color('#FFFFFF'), 'fontSize': literal('16D')}}],
        'background': [{'properties': {'show': literal('true'), 'color': color('#192535'), 'transparency': literal('0D')}}]
    }
    write(output / page_id / 'visuals' / name / 'visual.json', data)

s = 'vw_sales_overview'
def col(t,f): return projection(t,f)
def measure(f): return projection(s,f,'measure')
def total(t,f): return projection(t,f,'aggregate')
def avg(t,f): return projection(t,f,'aggregate',1)
def chart(p,title,typ,category,value,x,y,w,h):
    visual(p,title,typ,{'Category':[category],'Y':[value]},x,y,w,h)
def table(p,title,fields,x,y,w,h):
    visual(p,title,'tableEx',{'Values':fields},x,y,w,h)

p = page('Executive Overview')
for i, m in enumerate(['Total Revenue','Total Orders','Total Customers','Average Order Value','Units Sold','Total Freight']):
    visual(p,m,'cardVisual',{'Data':[measure(m)]},24+i*314,24,298,180)
chart(p,'Revenue over time','lineChart',col(s,'purchase_date'),measure('Total Revenue'),24,228,1872,390)
chart(p,'Revenue by category','clusteredBarChart',col(s,'category'),measure('Total Revenue'),24,642,920,410)
chart(p,'Orders by state','clusteredBarChart',col(s,'customer_state'),measure('Total Orders'),968,642,928,410)

p = page('Customer Intelligence'); t='vw_customer_behaviour'
chart(p,'Customers by order frequency','clusteredColumnChart',col(t,'total_orders'),projection(t,'customer_unique_id','aggregate',2),24,24,920,500)
chart(p,'Revenue by customer state','clusteredBarChart',col(s,'customer_state'),measure('Total Revenue'),968,24,928,500)
table(p,'Customer purchasing details',[col(t,'customer_unique_id'),col(t,'total_orders'),col(t,'total_spending'),col(t,'avg_order_value')],24,548,1872,504)

p=page('Product Intelligence'); t='vw_product_behaviour'
chart(p,'Category revenue','clusteredBarChart',col(t,'category'),total(t,'total_revenue'),24,24,920,500)
chart(p,'Category units sold','clusteredBarChart',col(t,'category'),total(t,'units_sold'),968,24,928,500)
table(p,'Product category statistics',[col(t,f) for f in ['category','units_sold','total_orders','total_revenue','average_price','minimum_price','maximum_price']],24,548,1872,504)

p=page('Price Fluctuations'); t='vw_price_fluctuations'
visual(p,'Monthly category average prices','lineChart',{'Category':[col(t,'purchase_month')],'Y':[avg(t,'average_price')],'Series':[col(t,'category')]},24,24,1872,500)
table(p,'Monthly price statistics',[col(t,f) for f in ['category','purchase_month','average_price','minimum_price','maximum_price','price_volatility','units_sold']],24,548,1872,504)

p=page('Delivery Performance'); t='vw_delivery_performance'
chart(p,'Average delivery days by state','clusteredBarChart',col(t,'customer_state'),avg(t,'delivery_days'),24,24,920,500)
chart(p,'Delivery status','clusteredColumnChart',col(t,'delivery_status'),projection(t,'order_id','aggregate',2),968,24,928,500)
chart(p,'Average review score by delivery status','clusteredColumnChart',col(t,'delivery_status'),avg(t,'average_review_score'),24,548,1872,504)

p=page('Payment Intelligence'); t='vw_payment_analysis'
chart(p,'Payment value by method','clusteredBarChart',col(t,'payment_type'),total(t,'total_payment'),24,24,920,500)
chart(p,'Payment transactions by method','clusteredColumnChart',col(t,'payment_type'),total(t,'payment_transactions'),968,24,928,500)
table(p,'Payment statistics',[col(t,f) for f in ['payment_type','payment_transactions','total_orders','total_payment','average_payment','avg_installments']],24,548,1872,504)

metadata['pageOrder']=order
metadata['activePageName']=order[0]
write(output/'pages.json',metadata)
# Check all generated JSON is readable before replacing the report pages.
for f in output.rglob('*.json'):
    read(f)
old = root.parent / ('report_previous_pages_' + uid())
pages.rename(old)
try:
    output.rename(pages)
except Exception:
    old.rename(pages)
    raise
shutil.rmtree(stage)
print('Created',len(order),'pages and',len(list(pages.glob('*/visuals/*/visual.json'))),'visuals.')
print('Original pages also retained at:',old)
print('Open the PBIP project in Power BI Desktop to verify the visuals.')
