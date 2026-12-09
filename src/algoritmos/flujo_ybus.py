"""
Construcción y resolución de la matriz de admitancia nodal (Ybus).

Convención:
- Reactancias de línea en ohmios.
- Potencias en MW.
- Tensiones nominales en kV.
- Sistema en por unidad (p.u.).
- Se supone Q = 0 y |V| inicial = 1 p.u. para aproximar I = conj(S/V).
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def construir_ybus(sistema, base_mva=100.0):
    """
    Construye Ybus en p.u. a partir de las líneas de transmisión.

    La matriz se ensambla de forma vectorizada usando np.add.at.
    Se consideran líneas puramente reactivas, sin shunts ni transformadores.
    """
    barras = sistema.get_barras()
    ids = np.array([barra.get_id_elemento() for barra in barras], dtype=int)
    posiciones = {int(id_barra): indice
                  for indice, id_barra in enumerate(ids)}
    n_barras = len(barras)

    if n_barras < 2:
        raise ValueError("Se requieren al menos dos barras.")
    if not sistema.get_lineas_transmision():
        raise ValueError("El sistema no tiene líneas de transmisión.")

    tensiones = np.array([barra.get_tension_kv() for barra in barras],
                         dtype=float)
    lineas = sistema.get_lineas_transmision()
    origen = np.array(
        [posiciones[linea.get_id_barra_origen()] for linea in lineas],
        dtype=int
    )
    destino = np.array(
        [posiciones[linea.get_id_barra_destino()] for linea in lineas],
        dtype=int
    )
    reactancias = np.array(
        [linea.get_reactancia() for linea in lineas], dtype=float
    )

    if np.any(reactancias <= 0):
        raise ValueError("Todas las reactancias deben ser mayores que cero.")
    if not np.allclose(tensiones[origen], tensiones[destino]):
        raise ValueError(
            "Esta versión requiere líneas entre barras del mismo nivel kV."
        )

    # Zbase = (kVbase)^2 / MVAbase; Xpu = Xohm / Zbase.
    z_base = tensiones[origen] ** 2 / base_mva
    x_pu = reactancias / z_base
    y_serie = 1.0 / (1j * x_pu)

    ybus = np.zeros((n_barras, n_barras), dtype=complex)
    np.add.at(ybus, (origen, origen), y_serie)
    np.add.at(ybus, (destino, destino), y_serie)
    np.add.at(ybus, (origen, destino), -y_serie)
    np.add.at(ybus, (destino, origen), -y_serie)

    return ybus, ids, posiciones


def vector_inyecciones(sistema, ids_barras, base_mva=100.0):
    """
    Calcula I en p.u. aproximando V=1 p.u. y Q=0.

    I = conj(S/V). Con V=1+j0 p.u. y Q=0, I resulta P/base_mva.
    La potencia neta por barra es generación despachada menos demanda.
    """
    posiciones = {int(id_barra): indice
                  for indice, id_barra in enumerate(ids_barras)}
    p_neta_mw = np.zeros(len(ids_barras), dtype=float)

    for generador in sistema.get_generadores():
        indice = posiciones[generador.get_id_barra()]
        p_neta_mw[indice] += generador.get_potencia_despachada()

    for carga in sistema.get_cargas():
        indice = posiciones[carga.get_id_barra()]
        p_neta_mw[indice] -= carga.get_demanda()

    return (p_neta_mw / base_mva).astype(complex), p_neta_mw


def resolver_ybus(sistema, barra_slack=1, base_mva=100.0,
                  voltaje_slack=1.0 + 0.0j):
    """
    Resuelve Ybus @ V = I fijando una barra slack.

    Se elimina la fila y columna de la slack y se incorpora su tensión
    conocida al lado derecho. La corriente de la slack queda como balance.
    """
    ybus, ids, posiciones = construir_ybus(sistema, base_mva)
    if barra_slack not in posiciones:
        raise ValueError(f"La barra slack {barra_slack} no existe.")

    inyecciones, p_neta_mw = vector_inyecciones(sistema, ids, base_mva)
    slack = posiciones[barra_slack]
    no_slack = np.arange(len(ids)) != slack

    y_reducida = ybus[np.ix_(no_slack, no_slack)]
    i_reducida = (
        inyecciones[no_slack]
        - ybus[np.ix_(no_slack, np.array([slack]))].ravel()
        * voltaje_slack
    )

    try:
        v_no_slack = np.linalg.solve(y_reducida, i_reducida)
    except np.linalg.LinAlgError as error:
        raise ValueError(
            "Ybus reducida singular: revisa conectividad y datos de líneas."
        ) from error

    voltajes = np.empty(len(ids), dtype=complex)
    voltajes[slack] = voltaje_slack
    voltajes[no_slack] = v_no_slack

    corriente_calculada = ybus @ voltajes
    return {
        "ybus": ybus,
        "ids_barras": ids,
        "inyecciones_pu": inyecciones,
        "potencia_neta_mw": p_neta_mw,
        "voltajes_pu": voltajes,
        "corrientes_calculadas_pu": corriente_calculada,
        "barra_slack": barra_slack,
        "base_mva": base_mva,
    }


def graficar_perfil_tensiones(resultado, ruta_salida="resultados/perfil_tensiones.png"):
    """
    Exporta el perfil de magnitud de tensión en formato PNG y PDF.
    """
    ids = resultado["ids_barras"]
    magnitudes = np.abs(resultado["voltajes_pu"])

    ruta = Path(ruta_salida)
    ruta.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    ax.plot(ids, magnitudes, marker="o", linewidth=1.8,
            label="Magnitud de tensión")
    ax.axhline(1.0, linestyle="--", linewidth=1.0,
               label="Referencia nominal")
    ax.set_xlabel("Identificador de barra [-]")
    ax.set_ylabel("Magnitud de tensión [p.u.]")
    ax.set_xticks(ids)
    ax.grid(True, linestyle=":", alpha=0.7)
    ax.legend()
    fig.subplots_adjust(bottom=0.22)
    fig.text(
        0.5, 0.06,
        "Fig. 1. Perfil de magnitud de tensión obtenido mediante Ybus.",
        ha="center", fontsize=9
    )
    fig.savefig(ruta, dpi=300, bbox_inches="tight")
    fig.savefig(ruta.with_suffix(".pdf"), bbox_inches="tight")
    plt.close(fig)
