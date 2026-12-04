from datetime import date
TITLE = 'Espigoladors · Food recovery'
INTRO = 'From collection to destination: record recovered food and track delivery.'
FIELDS = [('date','Collection date','date',None), ('location','School or source','text',None), ('category','Food type','text',None), ('weight','Recovered weight (kg)','number',(0.01,100000)), ('delivered','Delivered weight (kg)','number',(0,100000)), ('destination','Recipient organization','text',None)]
METHOD = 'Recovered = sum of collected weights. Delivery rate = delivered / recovered. Balance = recovered − delivered: a value to review, not confirmed stock. No meal or emissions estimates.'
IMAGE_WORKFLOW = False
def validate_business(row):
    if row['date'] > date.today().isoformat():
        raise ValueError('Completed collections cannot have future dates.')
    if row['delivered'] > row['weight']:
        raise ValueError('Delivered weight cannot exceed recovered weight.')
def metrics(rows):
    weight = sum(r['weight'] for r in rows)
    delivered = sum(r['delivered'] for r in rows)
    return [('Recovered', f'{weight:.1f} kg'), ('Delivered', f'{delivered:.1f} kg'), ('Delivery rate', f'{delivered/weight:.0%}' if weight else '—'), ('Balance to review', f'{weight-delivered:.1f} kg')]
def measure(row):
    return row['weight']
MEASURE_LABEL = 'Recovered food (kg)'
DEMO = [dict(date=date.today().isoformat(), location='Demo source', category='Fruit', weight=30.0, delivered=24.0, destination='Example association')]

# Normalize historic Portuguese enum values when reading legacy SQLite/CSV data.
LEGACY_VALUES = {}
