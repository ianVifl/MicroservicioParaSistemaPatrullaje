import streamlit as st
import pandas as pd
import mysql.connector
import plotly.express as px

st.set_page_config(page_title="Centro de Mando - Patrullaje", layout="wide")

COORDENADAS_SECTORES = {
    "Centro Cuernavaca": {"lat": 18.9213, "lon": -99.2347},
    "Chapultepec": {"lat": 18.9194, "lon": -99.2189},
    "Lomas": {"lat": 18.9450, "lon": -99.2220},
    "Jiutepec": {"lat": 18.8816, "lon": -99.1744},
    "Tepoztlán": {"lat": 18.9861, "lon": -99.0961}
}

def sugerir_despliegue(delito):
    delito = str(delito).upper()
    if "ROBO" in delito or "ASALTO" in delito or "EXTORSION" in delito:
        return "Unidades de Policía Preventiva y Mando Coordinado"
    elif "LESIONES" in delito or "HOMICIDIO" in delito or "VIOLENCIA" in delito:
        return "Patrullas y Ambulancias (ERUM / Cruz Roja)"
    elif "DAÑO EN PROPIEDAD" in delito or "DISTURBIO" in delito:
        return "Patrullas y Protección Civil"
    else:
        return "Unidad de Patrullaje de Rutina"


def cargar_datos_desde_mysql():
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="123456789",
            database="patrullaje_inteligente"
        )
        query = "SELECT sector, tipo_incidente, prioridad, descripcion, fecha_registro FROM incidentes"
        df = pd.read_sql(query, conn)
        conn.close()
        return df
    except Exception as e:
        st.error(f"Error de conexión con MySQL: {e}")
        return pd.DataFrame()


st.title("Centro de Mando Táctico y Despliegue")
st.sidebar.header("Panel de Control")
boton_actualizar = st.sidebar.button("🔄 Sincronizar Datos")

df_crudo = cargar_datos_desde_mysql()

if not df_crudo.empty:
    df_sectores = df_crudo.groupby('sector').size().reset_index(name='total')
    df_sectores['lat'] = df_sectores['sector'].map(
        lambda x: COORDENADAS_SECTORES.get(x, {"lat": 18.92, "lon": -99.23})['lat'])
    df_sectores['lon'] = df_sectores['sector'].map(
        lambda x: COORDENADAS_SECTORES.get(x, {"lat": 18.92, "lon": -99.23})['lon'])

    df_crudo['Delito Real'] = df_crudo['descripcion'].str.replace("Histórico INEGI: ", "").str.strip()
    df_delitos = df_crudo.groupby('Delito Real').size().reset_index(name='frecuencia').sort_values(by='frecuencia',
                                                                                                   ascending=False)

    sector_critico = df_sectores.loc[df_sectores['total'].idxmax()]['sector']
    delito_comun = df_delitos.iloc[0]['Delito Real'] if not df_delitos.empty else "N/A"

    unidades_sugeridas = sugerir_despliegue(delito_comun)

    st.markdown(f"""
    <div style="background-color: #2b0000; padding: 25px; border-radius: 12px; border: 2px solid #ff4a4a; margin-bottom: 20px;">
        <h2 style="color: #ff4a4a; margin-top: 0; font-family: sans-serif;">⚠️ DIRECTIVA CRÍTICA DE DESPLIEGUE</h2>
        <h3 style="color: white; margin-bottom: 5px;"> Foco Rojo Detectado: {sector_critico}</h3>
        <p style="color: #e0e0e0; font-size: 18px;">Se registra una concentración crítica por incidentes de tipo <b>{delito_comun}</b>.</p>
        <hr style="border-color: #550000;">
        <h4 style="color: #ffcc00; margin-bottom: 0;">ACCIÓN REQUERIDA:</h4>
        <p style="color: white; font-size: 20px; font-weight: bold; margin-top: 5px;">Desplegar {unidades_sugeridas}</p>
    </div>
    """, unsafe_allow_html=True)

    col_kpi1, col_kpi2 = st.columns(2)
    with col_kpi1:
        st.metric(label="Total Registros Históricos Procesados", value=len(df_crudo))
    with col_kpi2:
        st.metric(label="Sector más seguro actualmente",
                  value=df_sectores.loc[df_sectores['total'].idxmin()]['sector'])

    st.markdown("---")

    #MAPA
    st.subheader("Monitoreo Territorial")
    fig_mapa = px.scatter_mapbox(
        df_sectores, lat="lat", lon="lon", size="total", color="total",
        color_continuous_scale=px.colors.sequential.Reds, zoom=10.5,
        hover_name="sector", mapbox_style="carto-darkmatter"
    )
    fig_mapa.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0}, height=400)
    st.plotly_chart(fig_mapa, use_container_width=True)

    st.markdown("---")

    st.subheader("Inspección Detallada por Sector")
    st.write("Selecciona un sector para abrir las carpetas de investigación y registros asociados:")

    sector_seleccionado = st.selectbox("Seleccionar Sector:", df_sectores['sector'].tolist())

    df_detalle = df_crudo[df_crudo['sector'] == sector_seleccionado]
    df_detalle_limpio = df_detalle[['fecha_registro', 'tipo_incidente', 'Delito Real', 'prioridad']]

    st.dataframe(df_detalle_limpio, use_container_width=True, hide_index=True)

else:
    st.warning("⚠️ Esperando flujo de datos. Asegúrate de que el backend de Java y Kafka estén corriendo.")