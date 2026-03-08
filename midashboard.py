import streamlit as st
import pandas as pd
import pdfplumber
import re
import sqlite3 # Esto es lo que nos da la "memoria"

# --- CONFIGURACIÓN DE LA BASE DE DATOS ---
def crear_db():
    conn = sqlite3.connect('logistica.db')
    c = conn.cursor()
    # Creamos la tabla si no existe
    c.execute('''CREATE TABLE IF NOT EXISTS facturas 
                 (fecha TEXT, cuit TEXT, total REAL, archivo TEXT)''')
    conn.commit()
    conn.close()

def guardar_en_db(fecha, cuit, total, archivo):
    conn = sqlite3.connect('logistica.db')
    c = conn.cursor()
    # Evitamos duplicados: si el archivo ya se cargó, no lo guardamos de nuevo
    c.execute("SELECT * FROM facturas WHERE archivo=?", (archivo,))
    if not c.fetchone():
        c.execute("INSERT INTO facturas VALUES (?, ?, ?, ?)", (fecha, cuit, total, archivo))
    conn.commit()
    conn.close()

def cargar_datos_guardados():
    conn = sqlite3.connect('logistica.db')
    df = pd.read_sql_query("SELECT * FROM facturas", conn)
    conn.close()
    return df

def borrar_historial():
    conn = sqlite3.connect('logistica.db')
    c = conn.cursor()
    c.execute("DELETE FROM facturas")
    conn.commit()
    conn.close()

# --- INICIO DE LA APP ---
st.set_page_config(page_title="Logística Diego PRO", layout="wide")
crear_db()

st.title("🚀 Sistema Logístico de Diego (Con Memoria)")

# Función de extracción mejorada para tus PDF (ALPHA y ANGELERI) [cite: 8, 9, 22, 95, 96, 102]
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

# --- INTERFAZ ---
with st.sidebar:
    st.header("Opciones")
    if st.button("🗑️ Borrar todo el historial"):
        borrar_historial()
        st.success("Historial borrado")

archivos = st.file_uploader("Subí nuevas facturas (PDF)", accept_multiple_files=True, type="pdf")

if archivos:
    for arc in archivos:
        res = extraer_datos_diego(arc)
        # Guardamos automáticamente en la base de datos
        guardar_en_db(res["Fecha"], res["CUIT"], res["Total"], arc.name)
    st.success(f"¡{len(archivos)} archivos procesados y guardados!")

# MOSTRAR EL HISTORIAL SIEMPRE (Aunque cierres la app)
df_historial = cargar_datos_guardados()

if not df_historial.empty:
    st.divider()
    st.subheader("📋 Historial Completo Acumulado")
    st.dataframe(df_historial, use_container_width=True)
    
    # KPIs Rápidos
    col1, col2 = st.columns(2)
    col1.metric("Total Acumulado ($)", f"{df_historial['total'].sum():,.2f}")
    col2.metric("Cantidad de Facturas", len(df_historial))

    # Descarga para Power BI
    csv = df_historial.to_csv(index=False).encode('utf-8')
    st.download_button("📥 Descargar Base de Datos para Power BI", data=csv, file_name="historial_logistica.csv")
else:
    st.info("Todavía no hay datos guardados. Subí un PDF para empezar.")