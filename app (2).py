import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os

st.set_page_config(
    page_title="Dashboard de Consumo Energético UNLP",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 1. Configuración de conexión y carga de base de datos adaptativa
# Primero busca de forma relativa (útil para Streamlit Cloud / GitHub)
# Si no existe, recurre a la ruta absoluta de Google Drive (útil para Google Colab)
DB_LOCAL = 'base_datos_relacional.db'
DB_DRIVE = '/content/drive/MyDrive/CSV BASE DE DATOS/base_datos_relacional.db'

if os.path.exists(DB_LOCAL):
    DATABASE_PATH = DB_LOCAL
else:
    DATABASE_PATH = DB_DRIVE

def check_db():
    return os.path.exists(DATABASE_PATH)

@st.cache_data
def cargar_datos_query(query):
    conexion = sqlite3.connect(DATABASE_PATH)
    df = pd.read_sql_query(query, conexion)
    conexion.close()
    return df

# Nombres oficiales de las facultades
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
    3017: "Facultad de Trabajo Social"
}

superficies_cubiertas = {
    3001: 9154.0, 3002: 19742.0, 3003: 39365.0, 3004: 15500.0, 3005: 5190.0,
    3006: 43397.0, 3007: 11500.0, 3008: 25000.0, 3009: 33684.0, 3010: 39767.0,
    3011: 19547.0, 3012: 8783.0, 3013: 39466.0, 3014: 6500.0, 3015: 8571.0,
    3016: 7200.0, 3017: 4404.0
}

# --- RENDERIZADO DE LA APP ---
st.title("⚡ Gestión y Análisis de Consumo Energético - UNLP")
st.markdown("**Plataforma de visualización amigable para la toma de decisiones ambientales.**")

if not check_db():
    st.error(f"❌ No se encontró la base de datos en: `{DATABASE_PATH}`. Por favor, asegúrate de haber corrido las celdas de inicialización previas para que el archivo SQLite esté listo.")
else:
    # Barra lateral
    st.sidebar.image("https://unlp.edu.ar/wp-content/uploads/2018/11/logo_simbolo-300x300.png", width=100)
    st.sidebar.title("Navegación")
    opcion = st.sidebar.radio("Selecciona una pestaña:",
        ["Inicio & KPIs", "Consumo Eléctrico", "Consumo de Gas", "Indicadores Eficiencia (m²)"])

    if opcion == "Inicio & KPIs":
        st.subheader("📍 Estado del Sistema de Suministros")

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric(label="Facultades Monitoreadas", value="17")
        with col2:
            st.metric(label="Total Medidores Eléctricos", value="67")
        with col3:
            st.metric(label="Años de Análisis Comparativo", value="2019 vs 2025")

        st.info("💡 Usa el menú de la izquierda para explorar los diferentes consumos y comparativas sectoriales de forma completamente interactiva.")

    elif opcion == "Consumo Eléctrico":
        st.subheader("⚡ Análisis Dinámico de Consumo Eléctrico")

        # Cargar datos utilizando nombres de columnas en MAYÚSCULAS
        df_elec = cargar_datos_query("""
            SELECT c.AÑO, c.MES, c.CONSUMO_ELECTRICIDAD, i.ID_DEPENDENCIAS, i.PORCENTAJE_COBERTURA
            FROM [CONSUMO ELECTRICIDAD] c
            INNER JOIN [TABLA INTERMEDIA ELECTRICIDAD] i ON c.ID_MEDIDOR_ELECTRICIDAD = i.ID_MEDIDOR_ELECTRICIDAD
            WHERE i.ID_DEPENDENCIAS BETWEEN 3001 AND 3017
        """)

        # Normalizar nombres de columnas a Title Case para compatibilidad del código posterior
        df_elec.columns = [col.strip().title() for col in df_elec.columns]
        df_elec = df_elec.rename(columns={
            'Id_Dependencias': 'Id_Dependencias',
            'Porcentaje_Cobertura': 'Porcentaje_Cobertura',
            'Consumo_Electricidad': 'Consumo_Electricidad'
        })

        df_elec['Id_Dependencias'] = df_elec['Id_Dependencias'].astype(int)
        df_elec['Facultad'] = df_elec['Id_Dependencias'].map(nombres_facultades)
        df_elec['Porcentaje_Cobertura'] = df_elec['Porcentaje_Cobertura'].astype(str).str.replace('%', '').str.strip()
        df_elec['Porcentaje_Cobertura'] = pd.to_numeric(df_elec['Porcentaje_Cobertura'], errors='coerce').fillna(100) / 100.0
        df_elec['Consumo_Ajustado'] = df_elec['Consumo_Electricidad'] * df_elec['Porcentaje_Cobertura']

        # Filtro de Año
        anios = sorted(df_elec['Año'].unique())
        anio_sel = st.selectbox("Selecciona un Año para el análisis detallado:", anios, index=len(anios)-1)

        df_elec_filtrado = df_elec[df_elec['Año'] == anio_sel]

        # Gráfico Consumo Total Anual por Facultad
        df_agrupado = df_elec_filtrado.groupby('Facultad')['Consumo_Ajustado'].sum().reset_index().sort_values(by='Consumo_Ajustado', ascending=True)

        fig_bar = px.bar(
            df_agrupado,
            x='Consumo_Ajustado',
            y='Facultad',
            orientation='h',
            title=f'Consumo Eléctrico Consolidado por Facultad (Año {anio_sel})',
            labels={'Consumo_Ajustado': 'Consumo Total Ajustado (kWh)', 'Facultad': 'Facultad'},
            color_discrete_sequence=['teal']
        )
        st.plotly_chart(fig_bar, use_container_width=True)

        # Fluctuación Mensual (Gráfico de Líneas)
        df_mensual = df_elec_filtrado.groupby(['Mes', 'Facultad'])['Consumo_Ajustado'].sum().reset_index()
        fig_line = px.line(
            df_mensual,
            x='Mes',
            y='Consumo_Ajustado',
            color='Facultad',
            title=f'Fluctuación Mensual del Consumo Eléctrico (Año {anio_sel})',
            labels={'Consumo_Ajustado': 'Consumo (kWh)', 'Mes': 'Meses del Año'},
            markers=True
        )
        st.plotly_chart(fig_line, use_container_width=True)

    elif opcion == "Consumo de Gas":
        st.subheader("🔥 Análisis de Consumo de Gas Licuado / Natural")

        # Cargar datos de gas utilizando nombres de columnas en MAYÚSCULAS
        df_gas = cargar_datos_query("""
            SELECT c.AÑO, c.MES, c.CONSUMO_GAS, i.ID_DEPENDENCIAS, i.PORCENTAJE_COBERTURA
            FROM [CONSUMO GAS] c
            INNER JOIN [TABLA INTERMEDIA GAS] i ON c.ID_MEDIDOR_GAS = i.ID_MEDIDOR_GAS
            WHERE i.ID_DEPENDENCIAS BETWEEN 3001 AND 3017
        """)

        # Normalizar nombres de columnas
        df_gas.columns = [col.strip().title() for col in df_gas.columns]
        df_gas = df_gas.rename(columns={
            'Id_Dependencias': 'Id_Dependencias',
            'Porcentaje_Cobertura': 'Porcentaje_Cobertura',
            'Consumo_Gas': 'Consumo_Gas'
        })

        df_gas['Id_Dependencias'] = df_gas['Id_Dependencias'].astype(int)
        df_gas['Facultad'] = df_gas['Id_Dependencias'].map(nombres_facultades)
        df_gas['Porcentaje_Cobertura'] = df_gas['Porcentaje_Cobertura'].astype(str).str.replace('%', '').str.strip()
        df_gas['Porcentaje_Cobertura'] = pd.to_numeric(df_gas['Porcentaje_Cobertura'], errors='coerce').fillna(100) / 100.0
        df_gas['Consumo_Ajustado'] = df_gas['Consumo_Gas'] * df_gas['Porcentaje_Cobertura']

        # Comparativa 2019 vs 2025
        df_comp = df_gas.groupby(['Año', 'Facultad'])['Consumo_Ajustado'].sum().reset_index()
        df_comp = df_comp[df_comp['Año'].isin([2019, 2025])]

        fig_comp = px.bar(
            df_comp,
            x='Consumo_Ajustado',
            y='Facultad',
            color='Año',
            barmode='group',
            title='Comparativa de Consumo de Gas Ajustado: 2019 vs 2025',
            labels={'Consumo_Ajustado': 'Consumo de Gas Ajustado (m³)', 'Facultad': 'Facultad'},
            color_discrete_map={2019: '#A6C0E5', 2025: '#336699'}
        )
        st.plotly_chart(fig_comp, use_container_width=True)

    elif opcion == "Indicadores Eficiencia (m²)":
        st.subheader("📊 Indicador de Eficiencia Energética (Consumo por m²)")

        # Cargar datos eléctricos del 2025 usando nombres en MAYÚSCULAS
        df_elec = cargar_datos_query("""
            SELECT c.AÑO, c.CONSUMO_ELECTRICIDAD, i.ID_DEPENDENCIAS, i.PORCENTAJE_COBERTURA
            FROM [CONSUMO ELECTRICIDAD] c
            INNER JOIN [TABLA INTERMEDIA ELECTRICIDAD] i ON c.ID_MEDIDOR_ELECTRICIDAD = i.ID_MEDIDOR_ELECTRICIDAD
            WHERE c.AÑO = 2025 AND i.ID_DEPENDENCIAS BETWEEN 3001 AND 3017
        """)

        # Normalizar nombres de columnas
        df_elec.columns = [col.strip().title() for col in df_elec.columns]
        df_elec = df_elec.rename(columns={
            'Id_Dependencias': 'Id_Dependencias',
            'Porcentaje_Cobertura': 'Porcentaje_Cobertura',
            'Consumo_Electricidad': 'Consumo_Electricidad'
        })

        df_elec['Id_Dependencias'] = df_elec['Id_Dependencias'].astype(int)
        df_elec['Porcentaje_Cobertura'] = df_elec['Porcentaje_Cobertura'].astype(str).str.replace('%', '').str.strip()
        df_elec['Porcentaje_Cobertura'] = pd.to_numeric(df_elec['Porcentaje_Cobertura'], errors='coerce').fillna(100) / 100.0
        df_elec['Consumo_Ajustado'] = df_elec['Consumo_Electricidad'] * df_elec['Porcentaje_Cobertura']

        # Consolidar
        df_kwh = df_elec.groupby('Id_Dependencias')['Consumo_Ajustado'].sum().reset_index()
        df_kwh['Facultad'] = df_kwh['Id_Dependencias'].map(nombres_facultades)
        df_kwh['Superficie_m2'] = df_kwh['Id_Dependencias'].map(superficies_cubiertas)
        df_kwh['kWh_m2'] = df_kwh['Consumo_Ajustado'] / df_kwh['Superficie_m2']
        df_kwh = df_kwh.sort_values(by='kWh_m2', ascending=True)

        media_unlp = df_kwh['kWh_m2'].mean()

        fig_eff = px.bar(
            df_kwh,
            x='kWh_m2',
            y='Facultad',
            orientation='h',
            title='Eficiencia Eléctrica: Consumo específico (kWh / m² cubierto) - Año 2025',
            labels={'kWh_m2': 'Consumo Específico (kWh / m²)', 'Facultad': 'Facultad'},
            color_discrete_sequence=['dimgray']
        )

        # Añadir línea de media
        fig_eff.add_vline(x=media_unlp, line_dash="dash", line_color="red", annotation_text=f"Media General: {media_unlp:.2f} kWh/m²")
        st.plotly_chart(fig_eff, use_container_width=True)
