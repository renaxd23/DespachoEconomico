
"""Generación de reporte de despacho económico en Excel."""

from pathlib import Path
from datetime import datetime
import polars as pl
import xlsxwriter


def exportar_despacho_excel(
    despacho,
    ruta_salida,
    fecha_reporte=None
):
    """
    Genera un reporte Excel de despacho económico.

    Incluye:
        - Encabezado horizontal con la fecha.
        - Generación total.
        - Costo total.
        - Demanda y balance.
        - Detalle de generación por central.
    """

    ruta = Path(ruta_salida)
    ruta.parent.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------
    # 1. Fecha del reporte
    # ---------------------------------------------------------

    if fecha_reporte is None:
        fecha_reporte = datetime.now()

    if isinstance(fecha_reporte, str):
        fecha_reporte = datetime.strptime(
            fecha_reporte, "%Y-%m-%d"
        )

    dias = [
    "lunes", "martes", "miércoles", "jueves",
    "viernes", "sábado", "domingo"
    ]

    meses = [
    "enero", "febrero", "marzo", "abril",
    "mayo", "junio", "julio", "agosto",
    "septiembre", "octubre", "noviembre", "diciembre"
    ]

    fecha_texto = (
    f"{dias[fecha_reporte.weekday()]}, "
    f"{fecha_reporte.day} de "
    f"{meses[fecha_reporte.month - 1]} de "
    f"{fecha_reporte.year}"
    )

    # ---------------------------------------------------------
    # 2. Datos de generadores
    # ---------------------------------------------------------

    datos_generadores = []

    for generador in despacho["generadores_ordenados"]:
        datos_generadores.append({
            "ID": int(generador.get_id_elemento()),
            "Generador": str(generador.get_nombre_elemento()),
            "Barra": int(generador.get_id_barra()),
            "Potencia despachada (MW)": float(
                generador.get_potencia_despachada()
            )
        })

    df_despacho = pl.DataFrame(
        datos_generadores,
        schema={
            "ID": pl.Int64,
            "Generador": pl.String,
            "Barra": pl.Int64,
            "Potencia despachada (MW)": pl.Float64
        }
    )

    generacion_total = sum(
        fila["Potencia despachada (MW)"]
        for fila in datos_generadores
    )

    demanda = float(despacho["demanda"])
    costo_total = float(despacho["costo_total"])
    balance = float(despacho["balance"])

    # ---------------------------------------------------------
    # 3. Crear archivo Excel
    # ---------------------------------------------------------

    with xlsxwriter.Workbook(str(ruta)) as workbook:

        hoja = workbook.add_worksheet("Reporte")

        # -----------------------------------------------------
        # 4. Formatos
        # -----------------------------------------------------

        titulo = workbook.add_format({
            "bold": True,
            "font_size": 18,
            "font_color": "white",
            "bg_color": "#17365D",
            "align": "center",
            "valign": "vcenter"
        })

        subtitulo = workbook.add_format({
            "font_size": 11,
            "font_color": "white",
            "bg_color": "#17365D",
            "align": "center",
            "valign": "vcenter"
        })

        seccion = workbook.add_format({
            "bold": True,
            "font_size": 12,
            "font_color": "white",
            "bg_color": "#4472C4",
            "align": "left",
            "valign": "vcenter"
        })

        indicador = workbook.add_format({
            "bold": True,
            "font_size": 11,
            "bg_color": "#D9EAF7",
            "border": 1,
            "valign": "vcenter"
        })

        valor_destacado = workbook.add_format({
            "bold": True,
            "font_size": 14,
            "num_format": '#,##0.00',
            "align": "center",
            "valign": "vcenter",
            "border": 1,
            "bg_color": "#E2F0D9"
        })

        valor_normal = workbook.add_format({
            "font_size": 11,
            "num_format": '#,##0.00',
            "align": "center",
            "border": 1
        })

        unidad = workbook.add_format({
            "font_size": 10,
            "italic": True,
            "font_color": "#666666",
            "align": "center",
            "border": 1
        })

        encabezado_tabla = workbook.add_format({
            "bold": True,
            "font_color": "white",
            "bg_color": "#5B9BD5",
            "border": 1,
            "align": "center",
            "valign": "vcenter"
        })

        celda_texto = workbook.add_format({
            "border": 1,
            "align": "center"
        })

        celda_numero = workbook.add_format({
            "border": 1,
            "align": "center",
            "num_format": '#,##0.00'
        })

        nota = workbook.add_format({
            "font_size": 9,
            "italic": True,
            "font_color": "#666666"
        })

        # -----------------------------------------------------
        # 5. Configuración visual
        # -----------------------------------------------------

        hoja.hide_gridlines(2)

        hoja.set_column("A:A", 12)
        hoja.set_column("B:B", 22)
        hoja.set_column("C:C", 14)
        hoja.set_column("D:D", 28)

        hoja.set_default_row(22)

        # -----------------------------------------------------
        # 6. Encabezado principal
        # -----------------------------------------------------

        hoja.merge_range(
            "A1:D1",
            "REPORTE DE DESPACHO ECONÓMICO",
            titulo
        )

        hoja.set_row(0, 35)

        hoja.merge_range(
            "A2:D2",
            fecha_texto,
            subtitulo
        )

        hoja.set_row(1, 25)

        # -----------------------------------------------------
        # 7. Resumen de resultados
        # -----------------------------------------------------

        hoja.merge_range(
            "A4:D4",
            "RESUMEN DE OPERACIÓN",
            seccion
        )

        resumen = [
            (
                "Generación total",
                generacion_total,
                "MW"
            ),
            (
                "Costo total de operación",
                costo_total,
                "USD/h"
            ),
            (
                "Demanda total",
                demanda,
                "MW"
            ),
            (
                "Balance generación-demanda",
                balance,
                "MW"
            )
        ]

        for fila, (nombre, valor, unidad_texto) in enumerate(
            resumen, start=4
        ):
            hoja.write(fila, 0, nombre, indicador)
            hoja.merge_range(
                fila, 1, fila, 2,
                valor,
                valor_destacado if fila < 6 else valor_normal
            )
            hoja.write(fila, 3, unidad_texto, unidad)

        # -----------------------------------------------------
        # 8. Detalle del despacho
        # -----------------------------------------------------

        fila_inicio = 10

        hoja.merge_range(
            fila_inicio, 0,
            fila_inicio, 3,
            "DETALLE DE GENERACIÓN POR CENTRAL",
            seccion
        )

        fila_encabezado = fila_inicio + 1

        for columna, nombre in enumerate(df_despacho.columns):
            hoja.write(
                fila_encabezado,
                columna,
                nombre,
                encabezado_tabla
            )

        for fila_idx, fila in enumerate(
            df_despacho.iter_rows(),
            start=fila_encabezado + 1
        ):
            for columna_idx, valor in enumerate(fila):

                if isinstance(valor, float):
                    hoja.write_number(
                        fila_idx,
                        columna_idx,
                        valor,
                        celda_numero
                    )
                else:
                    hoja.write(
                        fila_idx,
                        columna_idx,
                        valor,
                        celda_texto
                    )

        # -----------------------------------------------------
        # 9. Pie del reporte
        # -----------------------------------------------------

        fila_pie = fila_encabezado + len(datos_generadores) + 3

        hoja.merge_range(
            fila_pie, 0,
            fila_pie, 3,
            "Reporte generado automáticamente por el modelo "
            "de despacho económico.",
            nota
        )

        # Congelar encabezado y activar filtros
        hoja.freeze_panes(fila_encabezado + 1, 0)

        hoja.autofilter(
            fila_encabezado,
            0,
            fila_encabezado + len(datos_generadores),
            3
        )

        # Configuración de impresión
        hoja.set_landscape()
        hoja.fit_to_pages(1, 1)
        hoja.center_horizontally()
        hoja.set_margins(0.3, 0.3, 0.5, 0.5)
        hoja.print_area(
            0, 0, fila_pie, 3
        )

    print(
        f"\nReporte Excel generado correctamente:\n{ruta.resolve()}"
    )
