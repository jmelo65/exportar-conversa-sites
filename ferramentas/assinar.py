"""Assina os ficheiros de configuração (sites.json, sites-teste.json) com a chave privada.

Cria, ao lado de cada ficheiro, um <ficheiro>.sig com a assinatura ECDSA P-256 / SHA-256 dos bytes exatos
do ficheiro — é isso que a extensão confirma com a chave pública que traz dentro.

A chave privada NUNCA entra no repositório. Vem de:
  - variável de ambiente CHAVE_PRIVADA (conteúdo PEM) — no GitHub Actions, a partir de um segredo; ou
  - um ficheiro .pem indicado com --chave (no computador do autor, fora de qualquer repositório).

Uso:  python ferramentas/assinar.py --chave C:\\caminho\\exportar-conversa-chave-privada.pem
      python ferramentas/assinar.py                       (com CHAVE_PRIVADA definida)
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


def assinar(chave, dados: bytes) -> str:
    der = chave.sign(dados, ec.ECDSA(hashes.SHA256()))
    r, s = decode_dss_signature(der)                        # o navegador usa r||s (64 bytes), não DER
    return base64.b64encode(r.to_bytes(32, 'big') + s.to_bytes(32, 'big')).decode()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--chave', help='ficheiro .pem com a chave privada (fora do repositório)')
    ap.add_argument('ficheiros', nargs='*', help='por omissão: ' + ', '.join(FICHEIROS))
    a = ap.parse_args()
    chave = carregar_chave(a.chave)
    for nome in a.ficheiros or FICHEIROS:
        f = raiz / nome if not Path(nome).is_absolute() else Path(nome)
        if not f.exists():
            continue
        dados = f.read_bytes()
        versao = json.loads(dados.decode('utf-8-sig')).get('versao')
        sig = {'algoritmo': 'ECDSA-P256-SHA256', 'assinatura': assinar(chave, dados)}
        Path(str(f) + '.sig').write_text(json.dumps(sig, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
        print('Assinado:', f.name, '-', versao)


if __name__ == '__main__':
    main()
