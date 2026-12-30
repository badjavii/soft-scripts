#!/usr/bin/env python3
# ============================================================
"""
@file src/banner_generator/generate_banner.py
@author Javier Otero
@brief Genera un banner SVG escalable a partir de un archivo de texto ASCII/UTF-8.

@details Convierte archivos de texto monoespaciado (arte ASCII o bloques UTF-8)
         en imágenes vectoriales SVG autocontenidas y configurables mediante
         argumentos de línea de comandos. Desacopla por completo los nombres
         de proyecto y rutas fijas para reutilizarse con cualquier banner.

@note Si no se especifica `--output`, el archivo resultante se guarda en el
      directorio `output/` relativo a este script conservando el nombre base
      del archivo fuente.

@security Escapa texto, título y atributos SVG mediante `html.escape` para
          evitar inyección de marcado al incrustar el SVG en documentos HTML
          o repositorios. No ejecuta comandos externos ni realiza conexiones
          de red.

@see src/banner_generator/README.md
"""
# ============================================================

from __future__ import annotations

import argparse
import sys
from html import escape
from pathlib import Path


# ============================================================
# Constantes y configuración por defecto
# ============================================================

## @brief Directorio raíz del módulo `banner_generator`.
BASE_DIR = Path(__file__).resolve().parent

## @brief Directorio de salida por defecto para los SVG generados.
DEFAULT_OUTPUT_DIR = BASE_DIR / "output"

## @brief Pila tipográfica monoespaciada por defecto del documento SVG.
DEFAULT_FONT_FAMILY = "DejaVu Sans Mono, Courier New, monospace"

## @brief Proporción estimada ancho/alto de un glifo monoespaciado.
#
# @details Se utiliza junto con `textLength` y `lengthAdjust` para preservar
#          la alineación horizontal del arte ASCII entre distintos visores SVG.
DEFAULT_CHAR_WIDTH_RATIO = 0.6

## @brief Valores tipográficos y visuales por defecto de la CLI.
DEFAULT_COLOR = "#69AD75"
DEFAULT_BACKGROUND = "none"
DEFAULT_FONT_SIZE = 20
DEFAULT_PADDING = 24


# ============================================================
# Utilidades de metadatos y construcción del SVG
# ============================================================

def infer_title(source: Path) -> str:
    """
    @brief Deduce un título accesible legible a partir del nombre del archivo fuente.

    @param source Ruta del archivo de texto de entrada.
    @return Título normalizado en formato título o `"ASCII Banner"` si queda vacío.
    """
    normalized = source.stem.replace("-", " ").replace("_", " ").strip()
    return normalized.title() if normalized else "ASCII Banner"


def build_svg(
    lines: list[str], *, title: str, color: str, background: str,
    font_size: int, padding: int, font_family: str,
    char_width_ratio: float = DEFAULT_CHAR_WIDTH_RATIO,
) -> tuple[str, int, int]:
    """
    @brief Construye el marcado SVG completo a partir de líneas de texto.

    @details Calcula las dimensiones del lienzo en función de la línea más larga
             y el número total de filas, aplica márgenes uniformes y omite el
             rectángulo de fondo cuando `background` equivale a `"none"`.

    @param lines Líneas de texto UTF-8 leídas desde el archivo fuente.
    @param title Título accesible para la etiqueta `<title>` del SVG.
    @param color Color de relleno del texto en formato CSS o hexadecimal.
    @param background Color de fondo o `"none"` para fondo transparente.
    @param font_size Tamaño de fuente en píxeles.
    @param padding Margen perimetral interno en píxeles.
    @param font_family Pila de fuentes monoespaciadas para el grupo `<g>`.
    @param char_width_ratio Relación ancho/alto usada para calcular el ancho por carácter.

    @return Tupla `(svg_content, width, height)` con el XML final y sus dimensiones.

    @pre `font_size` debe ser mayor que 0 y `padding` mayor o igual que 0.
    @exception ValueError Si la lista de líneas está vacía o solo contiene espacios.
    @security Todos los valores dinámicos se escapan antes de interpolarse en XML.
    """
    if not lines or not any(line.strip() for line in lines):
        raise ValueError("The banner source file is empty.")

    # --------------------------------------------------------
    # Cálculo de métricas del lienzo vectorial
    # --------------------------------------------------------
    char_width = font_size * char_width_ratio
    line_height = font_size
    columns = max(len(line) for line in lines)

    width = int(columns * char_width + padding * 2)
    height = int(len(lines) * line_height + padding * 2)

    # --------------------------------------------------------
    # Ensamblado de cabecera, fondo opcional y nodos de texto
    # --------------------------------------------------------
    svg_lines = [
        '<svg xmlns="http://www.w3.org/2000/svg"',
        f'     width="{width}" height="{height}"',
        f'     viewBox="0 0 {width} {height}"',
        '     role="img" aria-labelledby="title">',
        f'  <title id="title">{escape(title)}</title>',
    ]

    if background.lower() != "none":
        svg_lines.append(
            f'  <rect width="100%" height="100%" fill="{escape(background)}"/>'
        )

    svg_lines.extend([
        "  <g",
        f'    font-family="{escape(font_family)}"',
        f'    font-size="{font_size}"',
        f'    fill="{escape(color)}"',
        '    xml:space="preserve">',
    ])

    for index, line in enumerate(lines):
        # Omitir nodos vacíos manteniendo el desplazamiento vertical por índice.
        if not line:
            continue

        y = padding + font_size * 0.8 + index * line_height
        text_length = len(line) * char_width

        svg_lines.append(
            f'    <text x="{padding}" y="{y:.2f}" '
            f'textLength="{text_length:.2f}" '
            f'lengthAdjust="spacingAndGlyphs">'
            f"{escape(line)}</text>"
        )

    svg_lines.extend([
        "  </g>",
        "</svg>",
    ])

    return "\n".join(svg_lines) + "\n", width, height


# ============================================================
# Lectura de fuente y escritura del artefacto SVG
# ============================================================

def generate_banner(
    source: Path, output: Path, *, title: str, color: str, 
    background: str, font_size: int, padding: int, font_family: str,
) -> Path:
    """
    @brief Lee el archivo de texto fuente y escribe el banner SVG en disco.

    @param source Ruta del archivo de texto UTF-8 de entrada.
    @param output Ruta destino donde se guardará el archivo SVG.
    @param title Título accesible del SVG.
    @param color Color de relleno del texto.
    @param background Color de fondo o `"none"`.
    @param font_size Tamaño de fuente en píxeles.
    @param padding Margen perimetral en píxeles.
    @param font_family Pila de fuentes monoespaciadas.

    @return Ruta final del archivo SVG escrito.

    @post Crea los directorios padre de `output` si no existen y escribe el SVG en UTF-8.
    @exception OSError Si falla la lectura del origen o la escritura en destino.
    @exception ValueError Si el archivo fuente no contiene texto utilizable.
    """
    # Lectura UTF-8 del archivo fuente.
    lines = source.read_text(encoding="utf-8").splitlines()

    svg_content, width, height = build_svg(
        lines,
        title=title,
        color=color,
        background=background,
        font_size=font_size,
        padding=padding,
        font_family=font_family,
    )

    # Escritura en disco asegurando la existencia del directorio destino.
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(svg_content, encoding="utf-8")

    print(f"[OK] Banner generated: {output}")
    print(f"[OK] Title: {title}")
    print(f"[OK] Dimensions: {width} x {height}")
    print(f"[OK] File size: {output.stat().st_size} bytes")

    return output


# ============================================================
# Interfaz de línea de comandos (CLI)
# ============================================================

def build_parser() -> argparse.ArgumentParser:
    """
    @brief Construye el analizador de argumentos de la CLI.

    @return Instancia configurada de `argparse.ArgumentParser`.
    """
    parser = argparse.ArgumentParser(
        description="Convert a UTF-8 ASCII-art text file into a scalable SVG banner."
    )

    parser.add_argument(
        "source",
        type=Path,
        help="Path to the input UTF-8 text file.",
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=None,
        help=f"Output SVG path (default: {DEFAULT_OUTPUT_DIR}/<source_name>.svg).",
    )
    parser.add_argument(
        "-t", "--title",
        default=None,
        help="Accessible SVG title (default: inferred from the source filename).",
    )
    parser.add_argument(
        "-c", "--color",
        default=DEFAULT_COLOR,
        help=f"Text fill color in CSS/hex format (default: {DEFAULT_COLOR}).",
    )
    parser.add_argument(
        "-b", "--background",
        default=DEFAULT_BACKGROUND,
        help=f"Background fill color or 'none' for transparent (default: {DEFAULT_BACKGROUND}).",
    )
    parser.add_argument(
        "--font-size",
        type=int,
        default=DEFAULT_FONT_SIZE,
        help=f"Font size in pixels (default: {DEFAULT_FONT_SIZE}).",
    )
    parser.add_argument(
        "--font-family",
        default=DEFAULT_FONT_FAMILY,
        help="Monospace font family stack.",
    )
    parser.add_argument(
        "--padding",
        type=int,
        default=DEFAULT_PADDING,
        help=f"Padding around the banner in pixels (default: {DEFAULT_PADDING}).",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    """
    @brief Punto de entrada de la CLI para la generación de banners SVG.

    @param argv Lista opcional de argumentos; si es None, utiliza `sys.argv[1:]`.
    @return Código de salida del proceso (`0` en éxito, `1` ante error controlado).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    # --------------------------------------------------------
    # Validación de ruta de entrada y parámetros numéricos
    # --------------------------------------------------------
    source = args.source.expanduser().resolve()
    if not source.is_file():
        print(f"[ERROR] Source file not found: {source}", file=sys.stderr)
        return 1

    if args.font_size <= 0 or args.padding < 0:
        parser.error(
            "--font-size must be greater than 0 and --padding must be 0 or greater."
        )

    # --------------------------------------------------------
    # Resolución de valores por defecto y ejecución
    # --------------------------------------------------------
    output = (
        args.output.expanduser().resolve()
        if args.output is not None
        else DEFAULT_OUTPUT_DIR / f"{source.stem}.svg"
    )
    title = args.title if args.title is not None else infer_title(source)

    try:
        generate_banner(
            source=source,
            output=output,
            title=title,
            color=args.color,
            background=args.background,
            font_size=args.font_size,
            padding=args.padding,
            font_family=args.font_family,
        )
    except (OSError, ValueError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
