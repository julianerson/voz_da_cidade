"""
imagens_service.py
Valida e "limpa" as imagens enviadas nas reclamações.

Por que reprocessar a imagem em vez de salvar o arquivo original?
- confirma que é MESMO uma imagem (a extensão e o Content-Type são mentirosos);
- remove o EXIF (que pode conter a localização GPS exata de quem fotografou);
- reduz o tamanho;
- descarta qualquer conteúdo "escondido" dentro do arquivo.
"""

from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_BYTES = 5 * 1024 * 1024      # 5 MB por imagem
MAX_IMAGENS = 3
MAX_LADO = 1600                  # px
FORMATOS_ACEITOS = {"JPEG", "PNG", "WEBP"}

# Proteção contra "bomba de descompressão" (arquivo pequeno que vira uma imagem gigante).
Image.MAX_IMAGE_PIXELS = 40_000_000


class ImagemInvalida(ValueError):
    pass


def processar_imagem(arquivo) -> bytes:
    """Recebe um FileStorage do Flask e devolve os bytes de um JPEG limpo."""
    bruto = arquivo.read(MAX_BYTES + 1)

    if not bruto:
        raise ImagemInvalida("Uma das imagens está vazia.")

    if len(bruto) > MAX_BYTES:
        raise ImagemInvalida("Cada imagem deve ter no máximo 5 MB.")

    try:
        imagem = Image.open(BytesIO(bruto))
        formato = imagem.format
        imagem.verify()                       # checa a integridade
        imagem = Image.open(BytesIO(bruto))   # verify() invalida o objeto; reabre
        imagem.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError):
        raise ImagemInvalida("Um dos arquivos não é uma imagem válida (use JPG, PNG ou WebP).")

    if formato not in FORMATOS_ACEITOS:
        raise ImagemInvalida("Formato não aceito. Use JPG, PNG ou WebP.")

    imagem = ImageOps.exif_transpose(imagem)  # aplica a rotação do celular antes de perder o EXIF

    if imagem.mode in ("RGBA", "LA", "P"):
        imagem = imagem.convert("RGBA")
        fundo = Image.new("RGB", imagem.size, (255, 255, 255))
        fundo.paste(imagem, mask=imagem.split()[-1])
        imagem = fundo
    else:
        imagem = imagem.convert("RGB")

    imagem.thumbnail((MAX_LADO, MAX_LADO))

    saida = BytesIO()
    imagem.save(saida, format="JPEG", quality=85, optimize=True)   # sem EXIF
    return saida.getvalue()
