"""Valida os ficheiros de configuração (sites.json e sites-teste.json) e confirma as assinaturas.

Uso: python ferramentas/validar.py [--exigir-assinatura]     (requer: pip install jsonschema cryptography)
  - estrutura contra o esquema sites.schema.json, expressões regulares e ids repetidos;
  - se houver <ficheiro>.sig, confirma a assinatura com a chave pública (chave-publica.json);
  - com --exigir-assinatura (usado na publicação), falta de assinatura também é erro.
Os seletores CSS são verificados pelos testes da extensão (num navegador); aqui valida-se a estrutura.
"""
import base64, json, re, sys
from pathlib import Path

raiz = Path(__file__).resolve().parent.parent
try:
    import jsonschema
except ImportError:
    sys.exit('Falta o pacote jsonschema: pip install jsonschema')

exigir = '--exigir-assinatura' in sys.argv
esquema = json.loads((raiz / 'sites.schema.json').read_text(encoding='utf-8'))


def chaves_publicas():
    f = raiz / 'chave-publica.json'
    if not f.exists():
        return []
    from cryptography.hazmat.primitives.asymmetric import ec
    d = json.loads(f.read_text(encoding='utf-8'))
    lista = d if isinstance(d, list) else [d]
    b64 = lambda s: int.from_bytes(base64.urlsafe_b64decode(s + '=' * (-len(s) % 4)), 'big')
    return [ec.EllipticCurvePublicNumbers(b64(j['x']), b64(j['y']), ec.SECP256R1()).public_key() for j in lista]


def assinatura_confere(dados: bytes, sig_txt: str, chaves) -> bool:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
    sig = json.loads(sig_txt)
    if sig.get('algoritmo') != 'ECDSA-P256-SHA256':
        return False
    raw = base64.b64decode(sig['assinatura'])
    if len(raw) != 64:
        return False
    der = encode_dss_signature(int.from_bytes(raw[:32], 'big'), int.from_bytes(raw[32:], 'big'))
    for k in chaves:
        try:
            k.verify(der, dados, ec.ECDSA(hashes.SHA256())); return True
        except InvalidSignature:
            pass
    return False


def validar(nome, chaves):
    f = raiz / nome
    if not f.exists():
        return [] if nome != 'sites.json' else ['falta o sites.json']
    erros = []
    bruto = f.read_bytes()
    dados = json.loads(bruto.decode('utf-8'))
    for e in sorted(jsonschema.Draft202012Validator(esquema).iter_errors(dados), key=lambda e: list(e.path)):
        erros.append(f"{'/'.join(map(str, e.path)) or '(raiz)'} - {e.message}")
    for i, s in enumerate(dados.get('sites', [])):
        try: re.compile(s.get('host', ''))
        except re.error as x: erros.append(f'sites/{i}/host - expressão inválida: {x}')
        p = s.get('perguntaDe', {}).get('retirarPrefixo')
        if p:
            try: re.compile(p)
            except re.error as x: erros.append(f'sites/{i}/perguntaDe/retirarPrefixo - {x}')
    for a in dados.get('avisos', []):
        try: re.compile(a)
        except re.error as x: erros.append(f'avisos - expressão inválida: {x}')
    ids = [s.get('id') for s in dados.get('sites', [])]
    if len(ids) != len(set(ids)):
        erros.append('ids repetidos')
    sig = Path(str(f) + '.sig')
    if sig.exists():
        if not chaves:
            erros.append('há assinatura mas falta o chave-publica.json')
        elif not assinatura_confere(bruto, sig.read_text(encoding='utf-8'), chaves):
            erros.append('a assinatura não confere (ficheiro alterado depois de assinado?)')
        estado = 'assinado'
    else:
        if exigir:
            erros.append(f'falta {sig.name}')
        estado = 'sem assinatura'
    for e in erros:
        print('ERRO', nome, '-', e)
    print('OK' if not erros else f'{len(erros)} erro(s)', '-', nome, '-', dados.get('versao'), '-', len(ids), 'sites -', estado)
    return erros


chaves = chaves_publicas()
todos = validar('sites.json', chaves) + validar('sites-teste.json', chaves)
sys.exit(1 if todos else 0)
