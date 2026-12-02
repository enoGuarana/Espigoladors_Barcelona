import csv
import hashlib
import io
import json
import uuid
from datetime import date, timedelta
import pandas as pd
import streamlit as st
import domain
import storage

st.set_page_config(page_title=domain.TITLE, page_icon='🌱', layout='wide')
st.title(domain.TITLE)
st.write(domain.INTRO)
demo = st.sidebar.toggle('Explorar demonstração', value=False)
st.sidebar.caption('Uso local · SQLite. Uso compartilhado exige autenticação, controle de acesso e backups.')
if demo:
    st.warning('DEMONSTRAÇÃO — dados fictícios, sem impacto real atribuído à organização. Edição desativada.')
    rows = [dict(row, id=f'demo-{i}') for i, row in enumerate(domain.DEMO)]
else:
    rows = storage.records()
    st.caption('Fonte: registros locais informados pelo operador. Dados não auditados pela organização.')

dashboard, entry, exchange = st.tabs(['Visão de impacto', 'Registrar / corrigir', 'Importar / exportar'])
with dashboard:
    left, right = st.columns(2)
    start = left.date_input('De', date.today() - timedelta(days=29))
    end = right.date_input('Até', date.today())
    selected = st.multiselect('Locais / oficinas', sorted({r['location'] for r in rows}))
    categories = st.multiselect('Tipos / temas', sorted({r['category'] for r in rows}))
    statuses = st.multiselect('Etapas', sorted({r['status'] for r in rows})) if any('status' in r for r in rows) else []
    scope = [r for r in rows if (not selected or r['location'] in selected) and (not categories or r['category'] in categories) and (not statuses or r.get('status') in statuses)]
    if start > end:
        st.error('A data inicial deve ser anterior ou igual à final.')
        filtered = []
    else:
        filtered = [r for r in scope if start.isoformat() <= r['date'] <= end.isoformat()]
    for col, (label, value) in zip(st.columns(4), domain.metrics(filtered)):
        col.metric(label, value)
    st.caption(f'{len(filtered)} registros no período selecionado.')
    st.info(domain.METHOD)
    if filtered:
        daily = pd.DataFrame({'Data': r['date'], domain.MEASURE_LABEL: domain.measure(r)} for r in filtered)
        st.bar_chart(daily.groupby('Data', as_index=False).sum(), x='Data', y=domain.MEASURE_LABEL)
        st.dataframe(pd.DataFrame(filtered).drop(columns=['id', 'updated_at'], errors='ignore'), hide_index=True)
        if not domain.IMAGE_WORKFLOW:
            duration = (end-start).days + 1
            prev_start, prev_end = start-timedelta(days=duration), start-timedelta(days=1)
            previous = [r for r in scope if prev_start.isoformat() <= r['date'] <= prev_end.isoformat()]
            baseline = sum(domain.measure(r) for r in previous)
            current = sum(domain.measure(r) for r in filtered)
            st.caption(f'Variação sobre os {duration} dias anteriores: {(current-baseline)/baseline:+.1%}' if baseline else 'Variação indisponível: período anterior sem base positiva registrada.')
        if hasattr(domain, 'map_rows'):
            st.map(pd.DataFrame(domain.map_rows(filtered)), latitude='lat', longitude='lon')
    else:
        st.info('Nenhum registro neste período. Cadastre uma operação ou ajuste os filtros.')

with entry:
    choices = {'Novo registro': None}
    choices.update({f"{r['date']} · {r['location']} · {r['id'][:8]}": r for r in rows})
    chosen = st.selectbox('Operação', list(choices), disabled=demo)
    existing = choices[chosen]
    token_key = 'save-token-' + (existing['id'] if existing else 'new')
    if token_key not in st.session_state:
        st.session_state[token_key] = str(uuid.uuid4())
    with st.form('operation-' + chosen + st.session_state[token_key]):
        values = {}
        for key, label, kind, options in domain.FIELDS:
            value = existing.get(key) if existing else None
            if kind == 'date':
                values[key] = st.date_input(label, date.fromisoformat(value) if value else date.today()).isoformat()
            elif kind == 'number':
                values[key] = st.number_input(label, min_value=float(options[0]), max_value=float(options[1]), value=float(value if value is not None else max(0,options[0])))
            elif kind == 'select':
                values[key] = st.selectbox(label, options, index=options.index(value) if value else 0)
            else:
                values[key] = st.text_input(label, value=value or '', max_chars=200)
        submitted = st.form_submit_button('Salvar operação', disabled=demo, type='primary')
        if submitted:
            try:
                count = storage.save_batch([(existing['id'] if existing else st.session_state[token_key], values)], replace=bool(existing))
                st.session_state['saved'] = 'Operação salva.' if count else 'Este registro já foi salvo. Selecione-o para corrigir ou clique em Iniciar outro registro.'
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    notice = st.session_state.pop('saved', None)
    if notice:
        st.success(notice)
    if not existing and not demo and st.button('Iniciar outro registro'):
        st.session_state[token_key] = str(uuid.uuid4())
        st.rerun()
    if domain.IMAGE_WORKFLOW and existing and not demo:
        st.subheader('Desenho e resultado')
        st.caption('Envie desenhos sem nomes ou outros identificadores pessoais. Nenhum arquivo é enviado a serviços de IA.')
        consent = st.checkbox('Tenho autorização para armazenar este desenho e resultado neste dispositivo.')
        role = st.radio('Tipo de arquivo', ['original', 'resultado'], horizontal=True)
        upload = st.file_uploader('Imagem (até 8 MB)', type=['png', 'jpg', 'jpeg'])
        if st.button('Guardar imagem', disabled=not consent or upload is None):
            try:
                storage.save_image(existing['id'], role, upload.getvalue())
                st.success('Imagem armazenada localmente, sem metadados EXIF.')
            except ValueError as exc:
                st.error(str(exc))
        for col, image_role in zip(st.columns(2), ['original', 'resultado']):
            content = storage.get_image(existing['id'], image_role)
            if content:
                col.image(content, caption=image_role.capitalize())
            else:
                col.info(f'{image_role.capitalize()}: ainda não enviado.')

with exchange:
    st.download_button('Baixar registros do período (CSV)', storage.export_csv(filtered), file_name='operacoes.csv', mime='text/csv')
    st.caption('CSV considera os filtros atuais. Faça também backup de data/operations.sqlite3; no atelier, ele contém as imagens.')
    if not domain.IMAGE_WORKFLOW:
        st.download_button('Baixar modelo vazio', storage.export_csv([]), file_name='modelo.csv', mime='text/csv')
        uploaded = st.file_uploader('Importar CSV no formato do modelo', type=['csv'], disabled=demo)
        if uploaded and not demo:
            try:
                if uploaded.size > 2_000_000:
                    raise ValueError('CSV deve ter até 2 MB.')
                raw = list(csv.DictReader(io.StringIO(uploaded.getvalue().decode('utf-8-sig'))))
                if not raw or len(raw) > 5000:
                    raise ValueError('O lote deve conter entre 1 e 5000 linhas.')
                checked = []
                for i, row in enumerate(raw, 2):
                    try:
                        checked.append(storage.validate(row))
                    except ValueError as exc:
                        raise ValueError(f'Linha {i}: {exc}') from exc
                st.dataframe(checked, hide_index=True)
                st.caption('Importações repetidas com dados idênticos são ignoradas. Revise antes de confirmar.')
                if st.button('Confirmar importação', type='primary'):
                    items = [(hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest(), row) for row in checked]
                    count = storage.save_batch(items)
                    st.session_state['saved'] = f'{count} registros importados; {len(items)-count} duplicados ignorados.'
                    st.rerun()
            except (ValueError, UnicodeError, csv.Error) as exc:
                st.error(str(exc))
