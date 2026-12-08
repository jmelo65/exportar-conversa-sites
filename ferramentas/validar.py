"""Valida o sites.json contra o esquema sites.schema.json e verifica as expressões regulares.

Uso: python ferramentas/validar.py            (requer: pip install jsonschema)
Os seletores CSS são verificados pelos testes da extensão (num navegador); aqui valida-se a estrutura.
"""
import json, re, sys
from pathlib import Path

raiz = Path(__file__).resolve().parent.parent
try:
    import jsonschema
except ImportError:
    sys.exit('Falta o pacote jsonschema: pip install jsonschema')

dados = json.loads((raiz / 'sites.json').read_text(encoding='utf-8'))
esquema = json.loads((raiz / 'sites.schema.json').read_text(encoding='utf-8'))
erros = sorted(jsonschema.Draft202012Validator(esquema).iter_errors(dados), key=lambda e: list(e.path))
for e in erros:
    print('ERRO', '/'.join(map(str, e.path)) or '(raiz)', '-', e.message)
for i, s in enumerate(dados.get('sites', [])):
    for campo in ('host',):
        try: re.compile(s.get(campo, ''))
        except re.error as x: erros.append(x); print(f'ERRO sites/{i}/{campo} - expressão inválida: {x}')
    p = s.get('perguntaDe', {}).get('retirarPrefixo')
    if p:
        try: re.compile(p)
        except re.error as x: erros.append(x); print(f'ERRO sites/{i}/perguntaDe/retirarPrefixo - {x}')
ids = [s.get('id') for s in dados.get('sites', [])]
if len(ids) != len(set(ids)):
    erros.append('ids'); print('ERRO ids repetidos')
print('OK' if not erros else f'{len(erros)} erro(s)', '-', dados.get('versao'), '-', len(ids), 'sites')
sys.exit(1 if erros else 0)
