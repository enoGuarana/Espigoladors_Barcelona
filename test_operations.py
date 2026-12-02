import io
from datetime import date, timedelta
from pathlib import Path
import pytest
from PIL import Image
from streamlit.testing.v1 import AppTest
import domain
import storage

@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setenv('APP_DB', str(tmp_path / 'test.sqlite3'))

def test_persistence_idempotence_and_correction():
    row = domain.DEMO[0].copy()
    assert storage.save_batch([('one',row)]) == 1
    assert storage.save_batch([('one',row)]) == 0
    row['location'] = 'Local corrigido'
    storage.save_batch([('one',row)], replace=True)
    assert len(storage.records()) == 1
    assert storage.records()[0]['location'] == 'Local corrigido'

def test_batch_is_atomic_on_invalid_row():
    bad = dict(domain.DEMO[0], location='  ')
    with pytest.raises(ValueError):
        storage.save_batch([('one',domain.DEMO[0]),('two',bad)])
    assert storage.records() == []

@pytest.mark.parametrize('value', [float('nan'), float('inf'), -999999])
def test_invalid_numbers_rejected(value):
    key = next(key for key,_,kind,_ in domain.FIELDS if kind == 'number')
    with pytest.raises(ValueError):
        storage.validate(dict(domain.DEMO[0], **{key:value}))

def test_completed_future_date_rejected():
    with pytest.raises(ValueError):
        storage.validate(dict(domain.DEMO[0],date=(date.today()+timedelta(days=1)).isoformat()))

def test_business_metrics():
    row = domain.DEMO[0]
    assert domain.metrics([])[0][1] in ('0.0 kg','0')
    if 'delivered' in row:
        assert domain.metrics([row])[2][1] == '80%'
        with pytest.raises(ValueError):
            storage.validate(dict(row,delivered=31))
    elif 'hours' in row:
        assert domain.metrics(domain.DEMO)[0][1] == '42.0 kg'
        with pytest.raises(ValueError):
            storage.validate(dict(row,status='Planejada'))
    else:
        assert domain.metrics(domain.DEMO)[2][1] == '50%'
        with pytest.raises(ValueError):
            storage.validate(dict(row,origin='Ainda sem resultado'))

def test_csv_formula_escaped():
    content = storage.export_csv([dict(domain.DEMO[0], location='=1+1')]).decode('utf-8-sig')
    assert "'=1+1" in content

def test_image_roundtrip_and_invalid_image():
    if not domain.IMAGE_WORKFLOW:
        pytest.skip('Images apply only to the atelier')
    storage.save_batch([('one',domain.DEMO[0])])
    buffer = io.BytesIO()
    Image.new('RGB',(10,10),'blue').save(buffer,format='PNG')
    storage.save_image('one','original',buffer.getvalue())
    assert storage.get_image('one','original').startswith(b'\xff\xd8')
    with pytest.raises(ValueError):
        storage.save_image('one','original',b'not an image')

def test_empty_and_demo_ui():
    app = AppTest.from_file(str(Path(__file__).with_name('app.py'))).run(timeout=30)
    assert not app.exception
    app.toggle[0].set_value(True).run(timeout=30)
    assert not app.exception
    assert 'DEMONSTRAÇÃO' in app.warning[0].value
    assert storage.records() == []

def test_form_saves_and_updates_dashboard():
    app = AppTest.from_file(str(Path(__file__).with_name('app.py'))).run(timeout=30)
    for control in app.text_input:
        control.set_value('Exemplo de teste')
    for control in app.number_input:
        if 'Peso recuperado' in control.label:
            control.set_value(10.0)
    next(b for b in app.button if b.label == 'Salvar operação').click().run(timeout=30)
    assert not app.exception
    assert len(storage.records()) == 1
    next(b for b in app.button if b.label == 'Salvar operação').click().run(timeout=30)
    assert len(storage.records()) == 1
