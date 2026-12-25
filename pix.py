"""Código Pix (BR Code estático) da contribuição voluntária.

Para mudar chave, valor, nome ou cidade: altere as constantes, rode
    pip install qrcode
    python pix.py
e o arquivo static/pix.svg é refeito. O "copia e cola" acompanha sozinho.
"""
import unicodedata
from pathlib import Path

CHAVE = "inforpop@hotmail.com"
VALOR = "100.00"
NOME = "Pedro Paulo Ribeiro"  # até 25 letras
CIDADE = "Brasil"             # até 15 letras; campo obrigatório e só informativo


def _campo(codigo, valor):
    return f"{codigo}{len(valor):02d}{valor}"


def _simples(texto, limite):
    texto = unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode()
    return texto.upper()[:limite].strip()


def crc16(texto):
    crc = 0xFFFF
    for byte in texto.encode():
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xFFFF
    return f"{crc:04X}"


def copia_e_cola():
    conta = _campo("00", "br.gov.bcb.pix") + _campo("01", CHAVE)
    corpo = (_campo("00", "01") + _campo("26", conta) + _campo("52", "0000") + _campo("53", "986")
             + _campo("54", VALOR) + _campo("58", "BR") + _campo("59", _simples(NOME, 25))
             + _campo("60", _simples(CIDADE, 15)) + _campo("62", _campo("05", "***")) + "6304")
    return corpo + crc16(corpo)


CODIGO = copia_e_cola()

if __name__ == "__main__":
    import qrcode
    from qrcode.image.svg import SvgPathImage
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_L, border=2)
    qr.add_data(CODIGO)
    qr.make(fit=True)
    destino = Path(__file__).parent / "static" / "pix.svg"
    qr.make_image(image_factory=SvgPathImage).save(str(destino))
    print(CODIGO)
