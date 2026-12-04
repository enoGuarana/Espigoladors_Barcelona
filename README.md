# Espigoladors · Resgate alimentar

Aplicação operacional local em Streamlit, com registros persistentes em SQLite, validação e métricas calculadas. Projeto independente de voluntariado/prototipagem; os dados de demonstração não são resultados oficiais de uma ONG.

> **At a glance**  
> Follow recovered food through delivery. This local Streamlit prototype records weights and destinations, highlights balances for review, imports validated CSV batches atomically, and exports filtered metrics.  
> [Open the dashboard screenshots](docs/screenshots/dashboard-desktop.png) · [View the mobile layout](docs/screenshots/dashboard-mobile.png) · [Run locally](#executar)

**Evidence & limits:** Figures are operator-reported prototype data, not verified outcomes or official NGO results. No automatic OCR, CO₂ estimate or deployment is claimed.

## Problema atendido

Registrar a recuperação e entrega de alimentos, identificar saldo a conferir e consolidar as coletas por origem e período.

## Fluxo funcional

1. Em **Registrar / corrigir**, preencha e salve a operação. A seleção superior permite corrigir um registro existente.
2. Para cadastrar outra operação, use **Iniciar outro registro**. Repetir o envio do mesmo formulário não duplica o registro.
3. Em **Visão de impacto**, filtre por período, local/oficina, tipo/tema e etapa quando disponível.
4. Exporte o recorte em CSV. Nos projetos de coleta, baixe o modelo, importe o CSV e confirme a prévia. Lotes inválidos não gravam parcialmente; reimportações idênticas são ignoradas.
5. **Explorar demonstração** abre exemplos identificados, desativa edição e nunca os grava no banco operacional.

## Métricas e origem

Kg recuperados; kg entregues; taxa de entrega (entregues/recuperados); saldo a conferir (recuperados−entregues). O saldo não representa estoque físico confirmado.

Fonte: registros locais informados pelo operador; sem verificação independente. Campo `updated_at` guarda a última alteração em UTC. Cada indicador respeita os filtros. Nos painéis de coleta, a variação compara dois períodos contíguos de igual duração; ausência de base positiva é mostrada como indisponível. Ausência de registros não prova ausência de atividade.

## Executar

Validado com Python 3.14. Recomendado Python 3.12+.

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m streamlit run app.py --server.address 127.0.0.1
```

Abra o endereço local exibido no terminal (normalmente http://127.0.0.1:8501).

## Dados e limites de implantação

O banco inicia vazio em `data/operations.sqlite3`, relativo ao projeto. `APP_DB` permite configurar outro caminho. Faça backup com o aplicativo parado. Dados, bancos e ambientes locais estão excluídos do Git. Correções substituem o registro atual; ainda não existe histórico completo de auditoria.

Uso previsto: operador local em dispositivo controlado. Antes de disponibilizar para uma equipe ou pela internet, implementar autenticação, autorização, armazenamento persistente gerenciado e política de backup/retenção. Não há confirmação de implantação em produção.

A simulação de OCR e a variação fixa de +15% foram removidas. A entrada é manual ou via CSV revisado. Não há reconhecimento de imagens nem estimativa automática de CO₂/refeições. O CSV antigo permanece como exemplo histórico e não é carregado automaticamente: converta Data→date, Escola→location, Alimento→category e Peso_KG→weight, preencha delivered e destination com dados confirmados; registros de peso zero são rejeitados.

## Telas reais da implementação

Capturas com dados **fictícios** do modo demonstração:

![Painel desktop](docs/screenshots/dashboard-desktop.png)

![Registro e correção](docs/screenshots/registro-desktop.png)

[Painel no celular](docs/screenshots/dashboard-mobile.png)

## Verificação

```powershell
.venv/Scripts/python -m pip install -r requirements-dev.txt
.venv/Scripts/python -m pytest -q
```

Testes de persistência, reenvio, correção, atomicidade de lote, valores não finitos, datas futuras, fórmulas de métricas, exportação CSV e fluxo Streamlit. No atelier, também validação e armazenamento de imagens. Testes usam banco temporário.
