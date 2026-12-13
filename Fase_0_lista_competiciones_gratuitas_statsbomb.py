# =============================================================================
# FASE 0 - Explorar los datos gratuitos de StatsBomb
# Objetivo: ver qué torneos hay disponibles, revisar los partidos de la
#           Copa América 2024 y medir qué torneos sirven para análisis amplios.
# =============================================================================

# 1. Importar las librerías
import warnings
from statsbombpy import sb
import pandas as pd

# 2. Ocultar un aviso que no es un error (NoAuthWarning: solo indica que
#    usamos los datos gratuitos y no una cuenta pagada)
warnings.filterwarnings("ignore")

# Opciones de pandas para que las tablas se vean completas en la terminal
pd.set_option("display.max_rows", None)
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)


def titulo(texto):
    """Imprime un título destacado para separar cada sección."""
    print("\n" + "=" * 80)
    print(f"  {texto}")
    print("=" * 80)


# -----------------------------------------------------------------------------
# 3. Descargar la lista de competiciones gratuitas
# -----------------------------------------------------------------------------
titulo("PASO 1: CATÁLOGO DE COMPETICIONES GRATUITAS DE STATSBOMB")
print("Descargando el catálogo desde StatsBomb...")
competiciones = sb.competitions()

# 4. Ver cuántas filas y columnas llegaron
filas, columnas = competiciones.shape
print(f"\nSe descargaron {filas} filas y {columnas} columnas.")
print(f"  -> Cada fila es una combinación de TORNEO + TEMPORADA.")
print(f"  -> Hay {competiciones['competition_name'].nunique()} torneos distintos "
      f"y {filas} temporadas en total.")

# 5. Quedarnos solo con las columnas que importan
resumen = competiciones[["competition_id", "season_id",
                         "country_name", "competition_name",
                         "season_name"]]

print("\nColumnas que vamos a usar:")
print("  - competition_id   : código del torneo (ej: 43 = Mundial)")
print("  - season_id        : código de la temporada (ej: 106 = 2022)")
print("  - country_name     : país o región del torneo")
print("  - competition_name : nombre del torneo")
print("  - season_name      : año o temporada")
print("\nIMPORTANTE: competition_id + season_id son la 'llave' para pedir partidos.")

# 6. Mostrar la tabla completa
titulo("TABLA COMPLETA DE TORNEOS Y TEMPORADAS DISPONIBLES")
print(resumen.to_string(index=False))

# -----------------------------------------------------------------------------
# 7. Buscar el Mundial (lo usarás en la Fase 1)
# -----------------------------------------------------------------------------
titulo("PASO 2: EDICIONES DEL MUNDIAL DISPONIBLES")
mundial = resumen[resumen["competition_name"] == "FIFA World Cup"]
print(f"Hay {len(mundial)} ediciones del Mundial con datos gratuitos:\n")
print(mundial.to_string(index=False))
print("\n-> Para la Fase 1 usaremos el Mundial 2022: "
      "competition_id = 43, season_id = 106")

# -----------------------------------------------------------------------------
# 8. Partidos de la Copa América 2024
# -----------------------------------------------------------------------------
titulo("PASO 3: PARTIDOS DE LA COPA AMÉRICA 2024")
print("Descargando partidos (competition_id = 223, season_id = 282)...")
partidos = sb.matches(competition_id=223, season_id=282)

print(f"\nLa tabla de partidos trae {partidos.shape[0]} partidos "
      f"y {partidos.shape[1]} columnas de información.")
print("Columnas disponibles para cada partido:")
print("  " + ", ".join(partidos.columns))

# Mostrar solo lo más útil, ordenado por fecha
columnas_partido = ["match_id", "match_date", "competition_stage",
                    "home_team", "home_score", "away_score", "away_team"]
tabla_partidos = partidos[columnas_partido].sort_values("match_date")

print("\nListado de partidos (ordenados por fecha):")
print("  - match_id          : código único del partido (lo usarás para pedir sus eventos)")
print("  - match_date        : fecha del partido")
print("  - competition_stage : fase del torneo (grupos, cuartos, semifinal, final)")
print("  - home/away         : equipo local / visita y su marcador\n")
print(tabla_partidos.to_string(index=False))

# Partidos por fase del torneo
print("\nCantidad de partidos por fase:")
for fase, cantidad in partidos["competition_stage"].value_counts().items():
    print(f"  - {fase}: {cantidad} partidos")

# Partidos de Chile
chile = tabla_partidos[(tabla_partidos["home_team"] == "Chile") |
                       (tabla_partidos["away_team"] == "Chile")]
titulo("PARTIDOS DE CHILE EN LA COPA AMÉRICA 2024")
if chile.empty:
    print("No se encontraron partidos de Chile en esta competición.")
else:
    print(f"Chile jugó {len(chile)} partidos con datos disponibles:\n")
    for _, p in chile.iterrows():
        print(f"  [{p['match_date']}] {p['home_team']} {p['home_score']} - "
              f"{p['away_score']} {p['away_team']}  "
              f"({p['competition_stage']}, match_id = {p['match_id']})")
    print("\n-> Con estos match_id puedes analizar a la Roja más adelante.")

# -----------------------------------------------------------------------------
# 9. Medir la cobertura de TODOS los torneos del catálogo
# -----------------------------------------------------------------------------
titulo("PASO 4: ¿QUÉ TORNEOS SIRVEN PARA ANÁLISIS AMPLIOS? (TODO EL CATÁLOGO)")
print("Para la tesis y el scouting necesitamos torneos con MUCHOS partidos")
print("y MUCHOS equipos. Algunos torneos solo traen partidos de un equipo,")
print("y los torneos antiguos suelen traer muy pocos partidos.")
print(f"\nSe revisarán las {len(resumen)} combinaciones de torneo + temporada.")
print("Esto puede tardar 1 o 2 minutos porque se descarga cada torneo.\n")

resultados = []
total = len(resumen)
for i, fila in enumerate(resumen.itertuples(index=False), start=1):
    nombre = f"{fila.competition_name} {fila.season_name}"
    comp, temp = fila.competition_id, fila.season_id
    print(f"[{i:>2}/{total}] Revisando {nombre} "
          f"(competition_id = {comp}, season_id = {temp})...")

    try:
        partidos_t = sb.matches(competition_id=comp, season_id=temp)
    except Exception as error:
        print(f"         -> No se pudo descargar: {error}")
        resultados.append({"Torneo": fila.competition_name, "Temporada": fila.season_name,
                           "País/Región": fila.country_name, "competition_id": comp,
                           "season_id": temp, "Partidos": 0, "Equipos": 0,
                           "Tipo de cobertura": "Error al descargar"})
        continue

    n_partidos = len(partidos_t)
    todos_equipos = pd.concat([partidos_t["home_team"], partidos_t["away_team"]])
    equipos = todos_equipos.nunique()

    # Equipo que más aparece: si está en casi todos los partidos,
    # el torneo trae solo los partidos de ese equipo.
    apariciones = todos_equipos.value_counts()
    equipo_top = apariciones.index[0]
    pct_top = apariciones.iloc[0] / n_partidos * 100

    if n_partidos <= 5:
        tipo = "Muy pocos partidos"
    elif pct_top >= 90:
        tipo = f"Parcial: casi solo {equipo_top}"
    else:
        tipo = "Completo / varios equipos"

    print(f"         -> {n_partidos} partidos, {equipos} equipos distintos. {tipo}.")
    resultados.append({"Torneo": fila.competition_name, "Temporada": fila.season_name,
                       "País/Región": fila.country_name, "competition_id": comp,
                       "season_id": temp, "Partidos": n_partidos, "Equipos": equipos,
                       "Tipo de cobertura": tipo})

tabla_final = pd.DataFrame(resultados).sort_values("Partidos", ascending=False)

titulo("RESUMEN FINAL (ordenado de más a menos partidos)")
print(tabla_final.to_string(index=False))

titulo("RESUMEN POR TIPO DE COBERTURA")
for tipo_c, grupo in tabla_final.groupby(
        tabla_final["Tipo de cobertura"].str.split(":").str[0]):
    print(f"  - {tipo_c}: {len(grupo)} temporadas, {grupo['Partidos'].sum()} partidos en total")

print(f"\nTOTAL: {tabla_final['Partidos'].sum()} partidos gratuitos disponibles.")

titulo("TOP 10 TORNEOS PARA TESIS Y SCOUTING")
top = tabla_final[tabla_final["Tipo de cobertura"] == "Completo / varios equipos"].head(10)
print(top[["Torneo", "Temporada", "Partidos", "Equipos",
           "competition_id", "season_id"]].to_string(index=False))

# Guardar el resultado en Excel para consultarlo sin volver a descargar
archivo = "cobertura_torneos_statsbomb.xlsx"
tabla_final.to_excel(archivo, index=False)
print(f"\nSe guardó la tabla completa en el archivo: {archivo}")
print("(queda en la misma carpeta desde donde corres el script)")

print("\nCómo leer este resumen:")
print("  - 'Completo / varios equipos': sirve para comparar equipos y jugadores")
print("    (análisis de rivales, scouting, tesis).")
print("  - 'Parcial': sirve para estudiar a un solo equipo o jugador en detalle")
print("    (por ejemplo, Messi en el Barcelona).")
print("  - 'Muy pocos partidos': torneos históricos, útiles solo como curiosidad.")
print("\nSiguiente paso: Fase 1 -> mapa de tiros de la final del Mundial 2022.")