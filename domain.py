from datetime import date
TITLE = 'Espigoladors · Resgate alimentar'
INTRO = 'Da coleta ao destino: registre o alimento recuperado e acompanhe a entrega.'
FIELDS = [('date','Data da coleta','date',None), ('location','Escola ou origem','text',None), ('category','Alimento','text',None), ('weight','Peso recuperado (kg)','number',(0.01,100000)), ('delivered','Peso entregue (kg)','number',(0,100000)), ('destination','Organização destinatária','text',None)]
METHOD = 'Recuperados = soma dos pesos. Taxa de entrega = entregues ÷ recuperados. Saldo = recuperados − entregues: volume a conferir, não estoque confirmado. Sem estimativas de refeições ou emissões.'
IMAGE_WORKFLOW = False
def validate_business(row):
    if row['date'] > date.today().isoformat():
        raise ValueError('Coletas realizadas não podem ter data futura.')
    if row['delivered'] > row['weight']:
        raise ValueError('O peso entregue não pode superar o recuperado.')
def metrics(rows):
    weight = sum(r['weight'] for r in rows)
    delivered = sum(r['delivered'] for r in rows)
    return [('Recuperados', f'{weight:.1f} kg'), ('Entregues', f'{delivered:.1f} kg'), ('Taxa de entrega', f'{delivered/weight:.0%}' if weight else '—'), ('Saldo a conferir', f'{weight-delivered:.1f} kg')]
def measure(row):
    return row['weight']
MEASURE_LABEL = 'Alimentos recuperados (kg)'
DEMO = [dict(date=date.today().isoformat(), location='Origem de demonstração', category='Frutas', weight=30.0, delivered=24.0, destination='Associação de exemplo')]
