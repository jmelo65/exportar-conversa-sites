"""Assina os ficheiros de configuração (sites.json, sites-teste.json) com a chave privada.

Cria, ao lado de cada ficheiro, um <ficheiro>.sig com a assinatura ECDSA P-256 / SHA-256 dos bytes exatos
do ficheiro — é isso que a extensão confirma com a chave pública que traz dentro.

A chave privada NUNCA entra no repositório. Vem de:
  - variável de ambiente CHAVE_PRIVADA (conteúdo PEM) — no GitHub Actions, a partir de um segredo; ou
  - um ficheiro .pem indicado com --chave (no computador do autor, fora de qualquer repositório).

Uso:  python ferramentas/assinar.py --chave C:\\caminho\\exportar-conversa-chave-privada.pem
      python ferramentas/assinar.py                       (com CHAVE_PRIVADA definida)
      python ferramentas/assinar.py --so-se-preciso       (só os ficheiros cuja assinatura atual não confere)
Antes de assinar confirma que a chave privada corresponde à chave pública do repositório (chave-publica.json).
Requer: pip install cryptography
"""
import argparse, base64, json, os, sys
from pathlib import Path

try:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
except ImportError:
    sys.exit('Falta o pacote cryptography: pip install cryptography')

raiz = Path(__file__).resolve().parent.parent
FICHEIROS = ['sites.json', 'sites-teste.json']


def carregar_chave(caminho):
    if caminho:
        pem = Path(caminho).read_bytes()
    elif os.environ.get('CHAVE_PRIVADA'):
        pem = os.environ['CHAVE_PRIVADA'].encode()
    else:
        sys.exit('Indique a chave privada com --chave ou na variável de ambiente CHAVE_PRIVADA')
    chave = serialization.load_pem_private_key(pem, password=None)
    if not isinstance(chave, ec.EllipticCurvePrivateKey) or chave.curve.name != 'secp256r1':
        sys.exit('A chave tem de ser ECDSA P-256 (gerada com ferramentas/gerar-chaves.html)')
    return chave


def confirmar_par(chave):
    """A chave privada tem de corresponder à pública que a extensão traz (chave-publica.json)."""
    f = raiz / 'chave-publica.json'
    if not f.exists():
        return
    d = json.loads(f.read_text(encoding='utf-8'))
    lista = d if isinstance(d, list) else [d]
    n = chave.public_key().public_numbers()
    b64 = lambda s: int.from_bytes(base64.urlsafe_b64decode(s + '=' * (-len(s) % 4)), 'big')
    if not any(b64(j['x']) == n.x and b64(j['y']) == n.y for j in lista):
        sys.exit('A chave privada não corresponde à chave pública do repositório (chave-publica.json): nada foi assinado')


def assinatura_atual_confere(chave, dados: bytes, f_sig: Path) -> bool:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
    try:
        raw = base64.b64decode(json.loads(f_sig.read_text(encoding='utf-8'))['assinatura'])
        der = encode_dss_signature(int.from_bytes(raw[:32], 'big'), int.from_bytes(raw[32:], 'big'))
        chave.public_key().verify(der, dados, ec.ECDSA(hashes.SHA256()))
        return True
    except (OSError, ValueError, KeyError, InvalidSignature):
        return False


def assinar(chave, dados: bytes) -> str:
    der = chave.sign(dados, ec.ECDSA(hashes.SHA256()))
    r, s = decode_dss_signature(der)                        # o navegador usa r||s (64 bytes), não DER
    return base64.b64encode(r.to_bytes(32, 'big') + s.to_bytes(32, 'big')).decode()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--chave', help='ficheiro .pem com a chave privada (fora do repositório)')
    ap.add_argument('--so-se-preciso', action='store_true', help='não volta a assinar o que já tem assinatura válida')
    ap.add_argument('ficheiros', nargs='*', help='por omissão: ' + ', '.join(FICHEIROS))
    a = ap.parse_args()
    chave = carregar_chave(a.chave)
    confirmar_par(chave)
    for nome in a.ficheiros or FICHEIROS:
        f = raiz / nome if not Path(nome).is_absolute() else Path(nome)
        if not f.exists():
            continue
        dados = f.read_bytes()
        f_sig = Path(str(f) + '.sig')
        if a.so_se_preciso and f_sig.exists() and assinatura_atual_confere(chave, dados, f_sig):
            print('Já assinado:', f.name)
            continue
        versao = json.loads(dados.decode('utf-8-sig')).get('versao')
        sig = {'algoritmo': 'ECDSA-P256-SHA256', 'assinatura': assinar(chave, dados)}
        f_sig.write_text(json.dumps(sig, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
        print('Assinado:', f.name, '-', versao)


if __name__ == '__main__':
    main()
