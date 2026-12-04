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
demo = st.sidebar.toggle('Explore demo', value=False)
st.sidebar.caption('Local use · SQLite. Shared use requires authentication, access control and backups.')
if demo:
    st.warning('DEMO — fictional records, not verified organizational impact. Editing is disabled.')
    rows = [dict(row, id=f'demo-{i}') for i, row in enumerate(domain.DEMO)]
else:
    rows = storage.records()
    st.caption('Source: local operator-entered records. Not audited by the organization.')

dashboard, entry, exchange = st.tabs(['Impact dashboard', 'Add / edit record', 'Import / export'])
with dashboard:
    left, right = st.columns(2)
    start = left.date_input('From', date.today() - timedelta(days=29))
    end = right.date_input('To', date.today())
    selected = st.multiselect('Locations / workshops', sorted({r['location'] for r in rows}))
    categories = st.multiselect('Types / topics', sorted({r['category'] for r in rows}))
    statuses = st.multiselect('Stages', sorted({r['status'] for r in rows})) if any('status' in r for r in rows) else []
    scope = [r for r in rows if (not selected or r['location'] in selected) and (not categories or r['category'] in categories) and (not statuses or r.get('status') in statuses)]
    if start > end:
        st.error('Start date must be on or before end date.')
        filtered = []
    else:
        filtered = [r for r in scope if start.isoformat() <= r['date'] <= end.isoformat()]
    for col, (label, value) in zip(st.columns(4), domain.metrics(filtered)):
        col.metric(label, value)
    st.caption(f'{len(filtered)} records in the selected period.')
    st.info(domain.METHOD)
    if filtered:
        daily = pd.DataFrame({'Date': r['date'], domain.MEASURE_LABEL: domain.measure(r)} for r in filtered)
        st.bar_chart(daily.groupby('Date', as_index=False).sum(), x='Date', y=domain.MEASURE_LABEL)
        st.dataframe(pd.DataFrame(filtered).drop(columns=['id', 'updated_at'], errors='ignore'), hide_index=True)
        if not domain.IMAGE_WORKFLOW:
            duration = (end-start).days + 1
            prev_start, prev_end = start-timedelta(days=duration), start-timedelta(days=1)
            previous = [r for r in scope if prev_start.isoformat() <= r['date'] <= prev_end.isoformat()]
            baseline = sum(domain.measure(r) for r in previous)
            current = sum(domain.measure(r) for r in filtered)
            st.caption(f'Change versus the previous {duration} days: {(current-baseline)/baseline:+.1%}' if baseline else 'Change unavailable: no positive baseline in the previous period.')
        if hasattr(domain, 'map_rows'):
            st.map(pd.DataFrame(domain.map_rows(filtered)), latitude='lat', longitude='lon')
    else:
        st.info('No records in this period. Add a record or adjust the filters.')

with entry:
    choices = {'New record': None}
    choices.update({f"{r['date']} · {r['location']} · {r['id'][:8]}": r for r in rows})
    chosen = st.selectbox('Record', list(choices), disabled=demo)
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
        submitted = st.form_submit_button('Save record', disabled=demo, type='primary')
        if submitted:
            try:
                count = storage.save_batch([(existing['id'] if existing else st.session_state[token_key], values)], replace=bool(existing))
                st.session_state['saved'] = 'Record saved.' if count else 'This record was already saved. Select it to edit or click Start another record.'
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    notice = st.session_state.pop('saved', None)
    if notice:
        st.success(notice)
    if not existing and not demo and st.button('Start another record'):
        st.session_state[token_key] = str(uuid.uuid4())
        st.rerun()
    if domain.IMAGE_WORKFLOW and existing and not demo:
        st.subheader('Drawing and result')
        st.caption('Upload drawings without names or other personal identifiers. Files are not sent to AI services.')
        consent = st.checkbox('I have permission to store this drawing and result on this device.')
        role = st.radio('File type', ['original', 'result'], horizontal=True)
        upload = st.file_uploader('Image (up to 8 MB)', type=['png', 'jpg', 'jpeg'])
        if st.button('Save image', disabled=not consent or upload is None):
            try:
                storage.save_image(existing['id'], role, upload.getvalue())
                st.success('Image stored locally without EXIF metadata.')
            except ValueError as exc:
                st.error(str(exc))
        for col, image_role in zip(st.columns(2), ['original', 'result']):
            content = storage.get_image(existing['id'], image_role)
            if content:
                col.image(content, caption=image_role.capitalize())
            else:
                col.info(f'{image_role.capitalize()}: not uploaded yet.')

with exchange:
    st.download_button('Download filtered records (CSV)', storage.export_csv(filtered), file_name='records.csv', mime='text/csv')
    st.caption('CSV uses the current filters. Also back up data/operations.sqlite3; for workshops it includes images.')
    if not domain.IMAGE_WORKFLOW:
        st.download_button('Download blank template', storage.export_csv([]), file_name='template.csv', mime='text/csv')
        uploaded = st.file_uploader('Import template-format CSV', type=['csv'], disabled=demo)
        if uploaded and not demo:
            try:
                if uploaded.size > 2_000_000:
                    raise ValueError('CSV must be at most 2 MB.')
                raw = list(csv.DictReader(io.StringIO(uploaded.getvalue().decode('utf-8-sig'))))
                if not raw or len(raw) > 5000:
                    raise ValueError('The batch must contain 1 to 5,000 rows.')
                checked = []
                for i, row in enumerate(raw, 2):
                    try:
                        checked.append(storage.validate(row))
                    except ValueError as exc:
                        raise ValueError(f'Row {i}: {exc}') from exc
                st.dataframe(checked, hide_index=True)
                st.caption('Identical imports are ignored. Review the preview before confirming.')
                if st.button('Confirm import', type='primary'):
                    items = [(hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest(), row) for row in checked]
                    count = storage.save_batch(items)
                    st.session_state['saved'] = f'{count} records imported; {len(items)-count} duplicates ignored.'
                    st.rerun()
            except (ValueError, UnicodeError, csv.Error) as exc:
                st.error(str(exc))
