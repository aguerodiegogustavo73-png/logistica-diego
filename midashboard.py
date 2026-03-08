import streamlit as st
import pandas as pd
import pdfplumber
import re
from streamlit_gsheets import GSheetsConnection

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(page_title="Logística Diego PRO", layout="wide")

st.title("🚀 Sistema Logístico de Diego (Conectado a Google Sheets)")

# URL de tu planilla (la que me pasaste)
spreadsheet_url = "https://docs.google.com/spreadsheets/d/1ffWpnZmZ51eYHbXNHhBOFiyPQGraMa82H3CFlNJ6Pcg/edit#gid=0"

# Crear conexión con Google Sheets
conn = st.connection("gsheets", type=GSheetsConnection)

# Función de extracción mejorada
def extraer_datos_diego(archivo_pdf):
    datos = {"Fecha": "No encontrada", "CUIT": "No encontrado", "Total": 0.0}
    try:
        with pdfplumber.open(archivo_pdf) as pdf:
            texto = ""
            for pagina in pdf.pages:
                texto += pagina.extract_text() + "\n"
            
            fecha = re.search(r"(\d{2}/\d{2}/\d{2,4})", texto)
            if fecha: datos["Fecha"] = fecha.group(0)

            cuit = re.search(r"(\d{2}-\d{8}-\d{1}|\d{11})", texto)
            if cuit: datos["CUIT"] = cuit.group(0)

            total = re.findall(r"(?:Total|TOTAL)[:\s]*\$?\s*([\d\.\,]+)", texto)
            if total:
                valor = total[-1].replace('.', '').replace(',', '.')
                datos["Total"] = float(valor)
    except:
        pass
    return datos

# --- CARGAR HISTORIAL EXISTENTE ---
try:
    df_historial = conn.read(spreadsheet=spreadsheet_url, usecols=[0,1,2,3])
    df_historial = df_historial.dropna(how="all")
except:
    df_historial = pd.DataFrame(columns=["Fecha", "CUIT", "Total", "Archivo"])

# --- INTERFAZ DE CARGA ---
archivos = st.file_uploader("Subí tus facturas aquí (PDF)", accept_multiple_files=True, type="pdf")

if archivos:
    nuevos_registros = []
    for arc in archivos:
        # Evitar duplicados revisando el nombre del archivo
        if arc.name not in df_historial["Archivo"].values:
            res = extraer_datos_diego(arc)
            nuevos_registros.append({
                "Fecha": res["Fecha"],
                "CUIT": res["CUIT"],
                "Total": res["Total"],
                "Archivo": arc.name
            })
    
    if nuevos_registros:
        df_nuevos = pd.DataFrame(nuevos_registros)
        df_final = pd.concat([df_historial, df_nuevos], ignore_index=True)
        # GUARDAR EN GOOGLE SHEETS
        conn.update(spreadsheet=spreadsheet_url, data=df_final)
        st.success(f"✅ ¡{len(nuevos_registros)} nuevas facturas guardadas en Google Sheets!")
        st.rerun()
    else:
        st.info("Esos archivos ya fueron cargados anteriormente.")

# --- MOSTRAR TABLA Y KPIs ---
if not df_historial.empty:
    st.divider()
    st.subheader("📋 Historial en Google Sheets")
    st.dataframe(df_historial, use_container_width=True)
    
    c1, c2 = st.columns(2)
    c1.metric("Total Acumulado ($)", f"{df_historial['Total'].sum():,.2f}")
    c2.metric("Facturas Procesadas", len(df_historial))
else:
    st.info("La planilla está vacía. Subí tu primer PDF para empezar la base de datos.")