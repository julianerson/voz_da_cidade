
"""
imagens_service.py
Valida, sanitiza e reprocessa imagens enviadas nas ocorrências.
"""

import warnings
from io import BytesIO

from PIL import (
    Image,
    ImageOps,
    UnidentifiedImageError,
)

MAX_BYTES = 5 * 1024 * 1024
MAX_IMAGENS = 3
MAX_LADO = 1600
MAX_DIMENSAO = 12000
MAX_PIXELS = 40_000_000

FORMATOS_ACEITOS = {"JPEG", "PNG", "WEBP"}

# Proteção contra bombas de descompressão.
Image.MAX_IMAGE_PIXELS = MAX_PIXELS


class ImagemInvalida(ValueError):
    """Erro para imagens que não passam na validação."""


def processar_imagem(arquivo) -> bytes:
    """
    Recebe um FileStorage do Flask e devolve bytes de um JPEG sanitizado.

    O arquivo original não é armazenado.
    """

    bruto = arquivo.read(MAX_BYTES + 1)

    if not bruto:
        raise ImagemInvalida("Uma das imagens está vazia.")

    if len(bruto) > MAX_BYTES:
        raise ImagemInvalida(
            "Cada imagem deve ter no máximo 5 MB."
        )

    try:
        # Transforma avisos de descompressão em erros controlados.
        with warnings.catch_warnings():
            warnings.simplefilter(
                "error",
                Image.DecompressionBombWarning
            )

            imagem = Image.open(BytesIO(bruto))

            formato = imagem.format

            if formato not in FORMATOS_ACEITOS:
                raise ImagemInvalida(
                    "Formato não aceito. Use JPG, PNG ou WebP."
                )

            # Rejeita imagens animadas.
            if getattr(imagem, "n_frames", 1) > 1:
                raise ImagemInvalida(
                    "Imagens animadas não são permitidas."
                )

            largura, altura = imagem.size

            if largura <= 0 or altura <= 0:
                raise ImagemInvalida(
                    "A imagem possui dimensões inválidas."
                )

            if largura > MAX_DIMENSAO or altura > MAX_DIMENSAO:
                raise ImagemInvalida(
                    "A imagem possui dimensões muito grandes."
                )

            if largura * altura > MAX_PIXELS:
                raise ImagemInvalida(
                    "A resolução da imagem é muito grande."
                )

            # Verifica a integridade do arquivo.
            imagem.verify()

            # verify() invalida o objeto. É necessário reabrir.
            imagem = Image.open(BytesIO(bruto))
            imagem.load()

    except ImagemInvalida:
        raise

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        SyntaxError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ):
        raise ImagemInvalida(
            "Um dos arquivos não é uma imagem válida. "
            "Use JPG, PNG ou WebP."
        ) from None

    try:
        # Corrige a orientação antes de remover os metadados.
        imagem = ImageOps.exif_transpose(imagem)

        # Trata transparência com fundo branco.
        if imagem.mode in ("RGBA", "LA", "P"):
            imagem = imagem.convert("RGBA")

            fundo = Image.new(
                "RGB",
                imagem.size,
                (255, 255, 255)
            )

            fundo.paste(
                imagem,
                mask=imagem.getchannel("A")
            )

            imagem = fundo
        else:
            imagem = imagem.convert("RGB")

        # Redimensiona sem aumentar imagens pequenas.
        imagem.thumbnail(
            (MAX_LADO, MAX_LADO),
            Image.Resampling.LANCZOS
        )

        # Cria um arquivo novo, sem EXIF ou metadados originais.
        saida = BytesIO()

        imagem.save(
            saida,
            format="JPEG",
            quality=85,
            optimize=True
        )

        return saida.getvalue()

    except (OSError, ValueError, Image.DecompressionBombError):
        raise ImagemInvalida(
            "Não foi possível processar uma das imagens."
        ) from None

    finally:
        try:
            imagem.close()
        except (UnboundLocalError, AttributeError):
            pass
