import os
import sqlite3
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Dashboard de Consumo Energético UNLP",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_LOCAL = "base_datos_relacional.db"
DB_DRIVE = "/content/drive/MyDrive/CSV BASE DE DATOS/base_datos_relacional.db"

if os.path.exists(DB_LOCAL):
    DATABASE_PATH = DB_LOCAL
else:
    DATABASE_PATH = DB_DRIVE


def check_db() -> bool:
    return os.path.isfile(DATABASE_PATH) and os.path.getsize(DATABASE_PATH) > 0


@st.cache_data(show_spinner="Consultando base de datos...")
def cargar_datos_query(db_path: str, query: str) -> pd.DataFrame:
    conexion = sqlite3.connect(db_path)
    try:
        df = pd.read_sql_query(query, conexion)
    finally:
        conexion.close()
    return df


def limpiar_cobertura(serie: pd.Series) -> pd.Series:
    limpia = serie.astype(str).str.replace("%", "", regex=False).str.strip()
    valores = pd.to_numeric(limpia, errors="coerce").fillna(100.0)
    # Si algún valor ya viene como fracción (ej. 0.5), se respeta; si es porcentaje (ej. 50 o 100), se divide por 100
    return valores.where(valores <= 1.0, valores / 100.0)


nombres_facultades = {
    3001: "Facultad de Arquitectura y Urbanismo",
    3002: "Facultad de Bellas Artes",
    3003: "Facultad de Ciencias Agrarias y Forestales",
    3004: "Facultad de Ciencias Astronómicas y Geofísicas",
    3005: "Facultad de Ciencias Económicas",
    3006: "Facultad de Ciencias Exactas",
    3007: "Facultad de Ciencias Jurídicas y Sociales",
    3008: "Facultad de Ciencias Médicas",
    3009: "Facultad de Ciencias Naturales y Museo",
    3010: "Facultad de Ciencias Veterinarias",
    3011: "Facultad de Humanidades y Ciencias de la Educación",
    3012: "Facultad de Informática",
    3013: "Facultad de Ingeniería",
    3014: "Facultad de Odontología",
    3015: "Facultad de Periodismo y Comunicación Social",
    3016: "Facultad de Psicología",
    3017: "Facultad de Trabajo Social",
}

superficies_cubiertas = {
    3001: 9154.0,
    3002: 19742.0,
    3003: 39365.0,
    3004: 15500.0,
    3005: 5190.0,
    3006: 43397.0,
    3007: 11500.0,
    3008: 25000.0,
    3009: 33684.0,
    3010: 39767.0,
    3011: 19547.0,
    3012: 8783.0,
    3013: 39466.0,
    3014: 6500.0,
    3015: 8571.0,
    3016: 7200.0,
    3017: 4404.0,
}

st.title("⚡ Gestión y Análisis de Consumo Energético - UNLP")
st.markdown("**Plataforma de visualización amigable para la toma de decisiones ambientales.**")

if not check_db():
    st.error(
        f"❌ No se encontró o está vacía la base de datos en: `{DATABASE_PATH}`. "
        "Verifica que el archivo SQLite exista y tenga datos."
    )
    st.stop()

try:
    st.sidebar.image(
        "https://unlp.edu.ar/wp-content/uploads/2018/11/logo_simbolo-300x300.png",
        width=100,
    )
except Exception:
    pass

st.sidebar.title("Navegación")
opcion = st.sidebar.radio(
    "Selecciona una pestaña:",
    [
        "Inicio & KPIs",
        "Consumo Eléctrico",
        "Consumo de Gas",
        "Indicadores Eficiencia (m²)",
    ],
)

try:
    if opcion == "Inicio & KPIs":
        st.subheader("📍 Estado del Sistema de Suministros")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric(label="Facultades Monitoreadas", value="17")
        with col2:
            st.metric(label="Total Medidores Eléctricos", value="67")
        with col3:
            st.metric(label="Años de Análisis Comparativo", value="2019 vs 2025")

        st.info(
            "💡 Usa el menú de la izquierda para explorar los diferentes consumos y "
            "comparativas sectoriales de forma completamente interactiva."
        )

    elif opcion == "Consumo Eléctrico":
        st.subheader("⚡ Análisis Dinámico de Consumo Eléctrico")

        df_elec = cargar_datos_query(
            DATABASE_PATH,
            """
            SELECT
                c.AÑO AS anio,
                c.MES AS mes,
                c.CONSUMO_ELECTRICIDAD AS consumo_electricidad,
                i.ID_DEPENDENCIAS AS id_dependencias,
                i.PORCENTAJE_COBERTURA AS porcentaje_cobertura
            FROM [CONSUMO ELECTRICIDAD] c
            INNER JOIN [TABLA INTERMEDIA ELECTRICIDAD] i
                ON c.ID_MEDIDOR_ELECTRICIDAD = i.ID_MEDIDOR_ELECTRICIDAD
            WHERE i.ID_DEPENDENCIAS BETWEEN 3001 AND 3017
            """,
        )

        if df_elec.empty:
            st.warning("No hay registros eléctricos para el rango de dependencias 3001–3017.")
            st.stop()

        df_elec["id_dependencias"] = pd.to_numeric(df_elec["id_dependencias"], errors="coerce")
        df_elec = df_elec.dropna(subset=["id_dependencias"])
        df_elec["id_dependencias"] = df_elec["id_dependencias"].astype(int)
        df_elec["anio"] = pd.to_numeric(df_elec["anio"], errors="coerce")
        df_elec = df_elec.dropna(subset=["anio"])
        df_elec["anio"] = df_elec["anio"].astype(int)
        df_elec["consumo_electricidad"] = pd.to_numeric(
            df_elec["consumo_electricidad"], errors="coerce"
        ).fillna(0.0)

        df_elec["Facultad"] = df_elec["id_dependencias"].map(nombres_facultades)
        df_elec["cobertura_factor"] = limpiar_cobertura(df_elec["porcentaje_cobertura"])
        df_elec["Consumo_Ajustado"] = (
            df_elec["consumo_electricidad"] * df_elec["cobertura_factor"]
        )

        anios = sorted(df_elec["anio"].unique())
        anio_sel = st.selectbox(
            "Selecciona un Año para el análisis detallado:",
            anios,
            index=len(anios) - 1,
        )

        df_elec_filtrado = df_elec[df_elec["anio"] == anio_sel]

        df_agrupado = (
            df_elec_filtrado.groupby("Facultad", as_index=False)["Consumo_Ajustado"]
            .sum()
            .sort_values(by="Consumo_Ajustado", ascending=True)
        )

        fig_bar = px.bar(
            df_agrupado,
            x="Consumo_Ajustado",
            y="Facultad",
            orientation="h",
            title=f"Consumo Eléctrico Consolidado por Facultad (Año {anio_sel})",
            labels={
                "Consumo_Ajustado": "Consumo Total Ajustado (kWh)",
                "Facultad": "Facultad",
            },
            color_discrete_sequence=["teal"],
        )
        st.plotly_chart(fig_bar, use_container_width=True)

        df_mensual = (
            df_elec_filtrado.groupby(["mes", "Facultad"], as_index=False)["Consumo_Ajustado"]
            .sum()
            .sort_values(by="mes")
        )
        fig_line = px.line(
            df_mensual,
            x="mes",
            y="Consumo_Ajustado",
            color="Facultad",
            title=f"Fluctuación Mensual del Consumo Eléctrico (Año {anio_sel})",
            labels={"Consumo_Ajustado": "Consumo (kWh)", "mes": "Meses del Año"},
            markers=True,
        )
        st.plotly_chart(fig_line, use_container_width=True)

    elif opcion == "Consumo de Gas":
        st.subheader("🔥 Análisis de Consumo de Gas Licuado / Natural")

        df_gas = cargar_datos_query(
            DATABASE_PATH,
            """
            SELECT
                c.AÑO AS anio,
                c.MES AS mes,
                c.CONSUMO_GAS AS consumo_gas,
                i.ID_DEPENDENCIAS AS id_dependencias,
                i.PORCENTAJE_COBERTURA AS porcentaje_cobertura
            FROM [CONSUMO GAS] c
            INNER JOIN [TABLA INTERMEDIA GAS] i
                ON c.ID_MEDIDOR_GAS = i.ID_MEDIDOR_GAS
            WHERE i.ID_DEPENDENCIAS BETWEEN 3001 AND 3017
            """,
        )

        if df_gas.empty:
            st.warning("No hay registros de gas para el rango de dependencias 3001–3017.")
            st.stop()

        df_gas["id_dependencias"] = pd.to_numeric(df_gas["id_dependencias"], errors="coerce")
        df_gas = df_gas.dropna(subset=["id_dependencias"])
        df_gas["id_dependencias"] = df_gas["id_dependencias"].astype(int)
        df_gas["anio"] = pd.to_numeric(df_gas["anio"], errors="coerce")
        df_gas = df_gas.dropna(subset=["anio"])
        df_gas["anio"] = df_gas["anio"].astype(int)
        df_gas["consumo_gas"] = pd.to_numeric(df_gas["consumo_gas"], errors="coerce").fillna(0.0)

        df_gas["Facultad"] = df_gas["id_dependencias"].map(nombres_facultades)
        df_gas["cobertura_factor"] = limpiar_cobertura(df_gas["porcentaje_cobertura"])
        df_gas["Consumo_Ajustado"] = df_gas["consumo_gas"] * df_gas["cobertura_factor"]

        df_comp = df_gas.groupby(["anio", "Facultad"], as_index=False)["Consumo_Ajustado"].sum()
        df_comp = df_comp[df_comp["anio"].isin([2019, 2025])].copy()
        df_comp["Año_str"] = df_comp["anio"].astype(str)

        fig_comp = px.bar(
            df_comp,
            x="Consumo_Ajustado",
            y="Facultad",
            color="Año_str",
            barmode="group",
            title="Comparativa de Consumo de Gas Ajustado: 2019 vs 2025",
            labels={
                "Consumo_Ajustado": "Consumo de Gas Ajustado (m³)",
                "Facultad": "Facultad",
                "Año_str": "Año",
            },
            color_discrete_map={"2019": "#A6C0E5", "2025": "#336699"},
        )
        st.plotly_chart(fig_comp, use_container_width=True)

    elif opcion == "Indicadores Eficiencia (m²)":
        st.subheader("📊 Indicador de Eficiencia Energética (Consumo por m²)")

        df_elec = cargar_datos_query(
            DATABASE_PATH,
            """
            SELECT
                c.AÑO AS anio,
                c.CONSUMO_ELECTRICIDAD AS consumo_electricidad,
                i.ID_DEPENDENCIAS AS id_dependencias,
                i.PORCENTAJE_COBERTURA AS porcentaje_cobertura
            FROM [CONSUMO ELECTRICIDAD] c
            INNER JOIN [TABLA INTERMEDIA ELECTRICIDAD] i
                ON c.ID_MEDIDOR_ELECTRICIDAD = i.ID_MEDIDOR_ELECTRICIDAD
            WHERE c.AÑO = 2025 AND i.ID_DEPENDENCIAS BETWEEN 3001 AND 3017
            """,
        )

        if df_elec.empty:
            st.warning("No hay datos eléctricos del año 2025 para calcular eficiencia por m².")
            st.stop()

        df_elec["id_dependencias"] = pd.to_numeric(df_elec["id_dependencias"], errors="coerce")
        df_elec = df_elec.dropna(subset=["id_dependencias"])
        df_elec["id_dependencias"] = df_elec["id_dependencias"].astype(int)
        df_elec["consumo_electricidad"] = pd.to_numeric(
            df_elec["consumo_electricidad"], errors="coerce"
        ).fillna(0.0)

        df_elec["cobertura_factor"] = limpiar_cobertura(df_elec["porcentaje_cobertura"])
        df_elec["Consumo_Ajustado"] = (
            df_elec["consumo_electricidad"] * df_elec["cobertura_factor"]
        )

        df_kwh = (
            df_elec.groupby("id_dependencias", as_index=False)["Consumo_Ajustado"].sum()
        )
        df_kwh["Facultad"] = df_kwh["id_dependencias"].map(nombres_facultades)
        df_kwh["Superficie_m2"] = df_kwh["id_dependencias"].map(superficies_cubiertas)
        df_kwh = df_kwh.dropna(subset=["Superficie_m2"])
        df_kwh = df_kwh[df_kwh["Superficie_m2"] > 0]
        df_kwh["kWh_m2"] = df_kwh["Consumo_Ajustado"] / df_kwh["Superficie_m2"]
        df_kwh = df_kwh.sort_values(by="kWh_m2", ascending=True)

        media_unlp = df_kwh["kWh_m2"].mean()

        fig_eff = px.bar(
            df_kwh,
            x="kWh_m2",
            y="Facultad",
            orientation="h",
            title="Eficiencia Eléctrica: Consumo específico (kWh / m² cubierto) - Año 2025",
            labels={"kWh_m2": "Consumo Específico (kWh / m²)", "Facultad": "Facultad"},
            color_discrete_sequence=["dimgray"],
        )
        fig_eff.add_vline(
            x=media_unlp,
            line_dash="dash",
            line_color="red",
            annotation_text=f"Media General: {media_unlp:.2f} kWh/m²",
        )
        st.plotly_chart(fig_eff, use_container_width=True)

except sqlite3.Error as e:
    st.error(f"❌ Error de SQLite al consultar la base de datos: {e}")
except Exception as e:
    st.error(f"❌ Error inesperado en la aplicación: {e}")

        # Añadir línea de media
        fig_eff.add_vline(x=media_unlp, line_dash="dash", line_color="red", annotation_text=f"Media General: {media_unlp:.2f} kWh/m²")
        st.plotly_chart(fig_eff, use_container_width=True)
import os
import sqlite3
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Diagnóstico UNLP", layout="wide")
st.title("Diagnóstico rápido - Base de datos UNLP")

DB_LOCAL = "base_datos_relacional.db"
DB_DRIVE = "/content/drive/MyDrive/CSV BASE DE DATOS/base_datos_relacional.db"
db_path = DB_LOCAL if os.path.exists(DB_LOCAL) else DB_DRIVE

st.write("Ruta seleccionada:", db_path)
st.write("Existe archivo:", os.path.exists(db_path))

if not os.path.exists(db_path):
    st.error("No se encuentra el archivo .db en ninguna de las dos rutas.")
    st.stop()

try:
    conn = sqlite3.connect(db_path)
    tablas = pd.read_sql_query("SELECT name FROM sqlite_master WHERE type='table';", conn)
    conn.close()
    st.success("Conexión SQLite exitosa.")
    st.dataframe(tablas, use_container_width=True)
except Exception as e:
    st.exception(e)
