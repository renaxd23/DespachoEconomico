
"""Ejemplo de ejecución del Hito 3: despacho y resolución nodal Ybus."""

import numpy as np

from src.elementos.barra import Barra
from src.elementos.carga import Carga
from src.elementos.generador import Generador
from src.elementos.linea_transmision import LineaTransmision
from src.sistema_potencia.sistema import SistemaPotencia

from src.algoritmos.flujo_ybus import (
    resolver_ybus,
    graficar_perfil_tensiones
)

from src.reportes.exportar_despacho import (
    exportar_despacho_excel
)


def crear_sistema_ejemplo():
    """Crea una red de cinco barras, seis generadores y seis cargas."""
    sistema = SistemaPotencia("Sistema de prueba Hito 3")

    # Barras de 230 kV.
    sistema.agregar_barra(Barra(1, "Barra Slack", 230))
    sistema.agregar_barra(Barra(2, "Barra 2", 230))
    sistema.agregar_barra(Barra(3, "Barra 3", 230))
    sistema.agregar_barra(Barra(4, "Barra 4", 230))
    sistema.agregar_barra(Barra(5, "Barra 5", 230))

    # Líneas: ID, nombre, origen, destino, capacidad [MW], X [ohm].
    lineas = [
        (1, "L12", 1, 2, 180, 18.0),
        (2, "L13", 1, 3, 160, 24.0),
        (3, "L23", 2, 3, 140, 15.0),
        (4, "L24", 2, 4, 120, 30.0),
        (5, "L34", 3, 4, 150, 20.0),
        (6, "L35", 3, 5, 100, 28.0),
        (7, "L45", 4, 5, 110, 16.0),
    ]

    for datos in lineas:
        sistema.agregar_linea_transmision(
            LineaTransmision(*datos)
        )

    # Generadores: ID, nombre, barra, Pmax, Pmin, CV, CF.
    generadores = [
        (1, "G1", 1, 180, 0, 18, 0),
        (2, "G2", 2, 120, 0, 24, 0),
        (3, "G3", 3, 100, 0, 32, 0),
        (4, "G4", 4, 90, 0, 40, 0),
        (5, "G5", 5, 70, 0, 48, 0),
        (6, "G6", 3, 60, 0, 55, 0),
    ]

    for datos in generadores:
        sistema.agregar_generador(Generador(*datos))

    # Cargas: ID, nombre, barra, demanda [MW].
    cargas = [
        (1, "Carga 1", 2, 75),
        (2, "Carga 2", 3, 90),
        (3, "Carga 3", 4, 85),
        (4, "Carga 4", 5, 65),
        (5, "Carga 5", 1, 35),
        (6, "Carga 6", 3, 25),
    ]

    for datos in cargas:
        sistema.agregar_carga(Carga(*datos))

    return sistema


def main():
    """Ejecuta despacho, exporta Excel, resuelve y grafica."""

    sistema = crear_sistema_ejemplo()

#  Despacho económico

    despacho = sistema.despacho_economico()

    print("\nDESPACHO ECONÓMICO")

    for generador in despacho["generadores_ordenados"]:
        print(
            f"{generador.get_nombre_elemento():<5}"
            f"{generador.get_potencia_despachada():>10.2f} MW"
        )

    print(f"Demanda total: {despacho['demanda']:.2f} MW")
    print(f"Costo total:   {despacho['costo_total']:.2f} USD/h")
    print(f"Balance:       {despacho['balance']:.2f} MW")

    # Reporte Excel del despacho económico

    exportar_despacho_excel(
        despacho,
        "resultados/resultados_despacho.xlsx"
    )

    # Construccion y resolucion Ybus

    resultado = resolver_ybus(
        sistema,
        barra_slack=1,
        base_mva=100.0
    )

    print("\nMATRIZ Ybus [p.u.]")

    print(
        np.array2string(
            resultado["ybus"],
            precision=4,
            suppress_small=True
        )
    )

    # Resultados

    print("\nRESULTADOS NODALES")
    print("Barra | P neta [MW] | |V| [p.u.] | Ángulo [deg]")

    for id_barra, p_neta, voltaje in zip(
        resultado["ids_barras"],
        resultado["potencia_neta_mw"],
        resultado["voltajes_pu"]
    ):
        print(
            f"{id_barra:5d} | {p_neta:11.2f} | "
            f"{abs(voltaje):10.5f} | "
            f"{np.angle(voltaje, deg=True):12.5f}"
        )

    # Perfiles de tensiones

    graficar_perfil_tensiones(resultado)

    print(
        "\nGráficos guardados en "
        "resultados/perfil_tensiones.png y .pdf"
    )


if __name__ == "__main__":
    main()
