import streamlit as st
import psycopg2
from psycopg2.extras import RealDictCursor
import pandas as pd
from datetime import datetime, timedelta
import pytz
import io
import plotly.express as px

# ==========================================
# CONFIGURACIÓN DE PÁGINA
# ==========================================
st.set_page_config(page_title="Panadería y pastelería Tadeo", page_icon="🥐", layout="centered")
ZONA_MX = pytz.timezone("America/Mexico_City")

def ahora_mx():
    return datetime.now(ZONA_MX)

DB_URL = st.secrets.get("SUPABASE_URL", "")

CATEGORIAS = ["Pan Dulce", "Galleta", "Francés", "Especial", "Festividades", "Postres"]

PANES_INICIALES = [
    # --- PAN DULCE ---
    ("Orejas", 10.50, "Pan Dulce"), ("Almejas", 10.50, "Pan Dulce"), ("Cuerno de nata", 10.50, "Pan Dulce"),
    ("Donas", 10.50, "Pan Dulce"), ("Donas de coco", 10.50, "Pan Dulce"), ("Bola de Berlín", 10.50, "Pan Dulce"),
    ("Mil hojas", 10.50, "Pan Dulce"), ("Banderillas", 10.50, "Pan Dulce"), ("Borregos", 10.50, "Pan Dulce"),
    ("Cubitos", 10.50, "Pan Dulce"), ("Niños", 10.50, "Pan Dulce"), ("Pan de mantequilla", 10.50, "Pan Dulce"),
    ("Pan de nata", 10.50, "Pan Dulce"), ("Nata", 10.50, "Pan Dulce"), ("Besos", 10.50, "Pan Dulce"),
    ("Brocas", 10.50, "Pan Dulce"), ("Bollos", 10.50, "Pan Dulce"), ("Chinos", 10.50, "Pan Dulce"),
    ("Conchas", 10.50, "Pan Dulce"), ("Empanadas", 10.50, "Pan Dulce"), ("Canasta", 10.50, "Pan Dulce"),
    ("Tacos", 10.50, "Pan Dulce"), ("Budín", 10.50, "Pan Dulce"), ("Moka", 10.50, "Pan Dulce"),
    ("Roscas de frutas", 10.50, "Pan Dulce"), ("Roscas de granillo", 10.50, "Pan Dulce"), ("Hilos", 10.50, "Pan Dulce"),
    ("Hojaldra", 10.50, "Pan Dulce"), ("Bigote mantequilla", 10.50, "Pan Dulce"), ("Bigote azúcar", 10.50, "Pan Dulce"),
    ("Bigote chocolate", 10.50, "Pan Dulce"), ("Trenza chocolate", 10.50, "Pan Dulce"), ("Caballitos", 10.50, "Pan Dulce"),
    ("Ojos", 10.50, "Pan Dulce"), ("Cono arroz", 10.50, "Pan Dulce"), ("Bisquets", 10.50, "Pan Dulce"),
    ("Gallinas", 10.50, "Pan Dulce"), ("Novias", 10.50, "Pan Dulce"), ("Chocolatín", 10.50, "Pan Dulce"),
    ("Negritos", 10.50, "Pan Dulce"), ("Tartaletas", 10.50, "Pan Dulce"), ("Español", 7.50, "Pan Dulce"),
    # --- GALLETA ---
    ("Piedras", 10.50, "Galleta"), ("Galleta 3 colores", 10.50, "Galleta"),
    ("Cacahuate", 10.50, "Galleta"), ("Polvorón", 10.50, "Galleta"),
    # --- FRANCÉS ---
    ("Bolillo", 3.00, "Francés"), ("Telera", 3.00, "Francés"),
    ("Baguette c/ ajonjolí", 4.50, "Francés"), ("Bollos de queso", 9.50, "Francés"),
    # --- ESPECIAL ---
    ("Pan de elote", 20.00, "Especial"),
    # --- FESTIVIDADES ---
    ("Rosca chica", 0.00, "Festividades"), ("Rosca mediana", 0.00, "Festividades"),
    ("Rosca grande", 0.00, "Festividades"), ("Pan de muerto", 10.50, "Festividades"),
    ("Esferas", 10.50, "Festividades"),
    # --- POSTRES ---
    ("Tarta", 20.00, "Postres"), ("Pastel chico", 300.00, "Postres"), ("Pastel grande", 420.00, "Postres"),
]

# ==========================================
# CONEXIÓN A SUPABASE
# ==========================================
def get_conn():
    return psycopg2.connect(DB_URL)

def inicializar_catalogo():
    if "db_iniciada" in st.session_state:
        return
    try:
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM panes")
        if c.fetchone()[0] == 0:
            for nom, pre, cat in PANES_INICIALES:
                c.execute("INSERT INTO panes (nombre, precio, categoria, activo) VALUES (%s, %s, %s, TRUE) ON CONFLICT (nombre) DO NOTHING", (nom, pre, cat))
        conn.commit()
        conn.close()
        st.session_state["db_iniciada"] = True
    except Exception as e:
        st.error(f"Error conectando a Supabase: {e}")

inicializar_catalogo()

# CSS para forzar 2 columnas reales en celular sin que se apilen una debajo de otra
st.markdown("""
<style>
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
        padding-left: 0.8rem;
        padding-right: 0.8rem;
        max-width: 750px;
    }
    /* Fuerza a las columnas de botones a mantenerse en 2 columnas en pantallas de celular */
    @media (max-width: 640px) {
        div[data-testid="stHorizontalBlock"] {
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            gap: 0.4rem !important;
        }
        div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
            width: 50% !important;
            flex: 1 1 50% !important;
            min-width: 0 !important;
        }
    }
    div.stButton > button {
        width: 100% !important;
        min-height: 56px;
        font-size: 14px;
        font-weight: bold;
        border-radius: 10px;
        padding: 4px 6px;
        white-space: normal;
        word-wrap: break-word;
        line-height: 1.2;
    }
</style>
""", unsafe_allow_html=True)

if "perfil" not in st.session_state:
    st.session_state.perfil = None
if "carrito" not in st.session_state:
    st.session_state.carrito = {}
if "ultimo_ticket" not in st.session_state:
    st.session_state.ultimo_ticket = None
if "cant_agregar" not in st.session_state:
    st.session_state.cant_agregar = 1

# ==========================================
# 1. PANTALLA DE SELECCIÓN DE PERFIL
# ==========================================
if st.session_state.perfil is None:
    st.markdown("<h2 style='text-align: center; color: #5C3A21;'>🥐 Panadería y pastelería Tadeo 🎂</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; font-size: 16px;'>Selecciona tu perfil para comenzar:</p>", unsafe_allow_html=True)

    if st.button("🛒 PUNTO DE VENTA (Caja)"):
        st.session_state.perfil = "POS"
        st.rerun()
    st.write("")
    if st.button("🌅 TURNO MAÑANA (Pan que sale)"):
        st.session_state.perfil = "MAÑANA"
        st.rerun()
    st.write("")
    if st.button("🌙 TURNO NOCHE (Pan sobrante)"):
        st.session_state.perfil = "NOCHE"
        st.rerun()
    st.write("")
    with st.expander("📊 ADMINISTRADOR (Reportes y Precios)"):
        pin = st.text_input("Ingresa PIN (1234):", type="password")
        if st.button("Entrar como Admin"):
            if pin == "1234":
                st.session_state.perfil = "ADMIN"
                st.rerun()
            else:
                st.error("PIN incorrecto")

# ==========================================
# 2. PUNTO DE VENTA (CAJA)
# ==========================================
elif st.session_state.perfil == "POS":
    c_salir, c_titulo = st.columns([1, 2])
    with c_salir:
        if st.button("⬅ Salir"):
            st.session_state.perfil = None
            st.session_state.carrito = {}
            st.rerun()
    with c_titulo:
        st.markdown("### 🛒 Caja - Tadeo")

    # Resumen rápido de cuenta arriba
    total_actual = sum(d["precio"] * d["cantidad"] for d in st.session_state.carrito.values())
    piezas_actual = sum(d["cantidad"] for d in st.session_state.carrito.values())
    
    with st.expander(f"🧾 VER TICKET Y COBRAR  |  {piezas_actual} pzas  —  TOTAL: ${total_actual:.2f}", expanded=(piezas_actual > 0)):
        if not st.session_state.carrito:
            st.info("Aún no agregas panes al ticket.")
        else:
            for nom, d in list(st.session_state.carrito.items()):
                sub = d["precio"] * d["cantidad"]
                r1, r2 = st.columns([2, 1.3])
                r1.markdown(f"**{nom}**\n`${d['precio']:.2f}` c/u → **${sub:.2f}**")
                nueva_c = r2.number_input("Pzas", min_value=0, step=1, value=int(d["cantidad"]), key=f"qty_{nom}", label_visibility="collapsed")
                if nueva_c != d["cantidad"]:
                    if nueva_c == 0:
                        del st.session_state.carrito[nom]
                    else:
                        st.session_state.carrito[nom]["cantidad"] = nueva_c
                    st.rerun()

            st.divider()
            st.markdown(f"### TOTAL A COBRAR: ${total_actual:.2f}")
            pago = st.number_input("¿Con cuánto paga el cliente? ($)", min_value=0.0, step=10.0, value=float(total_actual))
            cambio = pago - total_actual
            if cambio >= 0:
                st.success(f"**Cambio a entregar: ${cambio:.2f}**")
            else:
                st.error(f"**Falta: ${abs(cambio):.2f}**")

            b1, b2 = st.columns(2)
            with b1:
                if st.button("🗑 Vaciar"):
                    st.session_state.carrito = {}
                    st.rerun()
            with b2:
                if st.button("✅ COBRAR", type="primary"):
                    if pago < total_actual:
                        st.error("El pago es menor al total.")
                    else:
                        ahora = ahora_mx()
                        conn = get_conn()
                        c = conn.cursor()
                        c.execute("INSERT INTO ventas (fecha, hora, total, pago, cambio) VALUES (%s, %s, %s, %s, %s) RETURNING id",
                                  (ahora.strftime("%Y-%m-%d"), ahora.strftime("%H:%M:%S"), total_actual, pago, cambio))
                        venta_id = c.fetchone()[0]
                        for nom, d in st.session_state.carrito.items():
                            c.execute("INSERT INTO detalle_ventas (venta_id, pan_nombre, cantidad, precio_unitario, subtotal) VALUES (%s, %s, %s, %s, %s)",
                                      (venta_id, nom, d["cantidad"], d["precio"], d["precio"] * d["cantidad"]))
                        conn.commit()
                        conn.close()

                        lineas = [
                            "================================",
                            "  PANADERÍA Y PASTELERÍA TADEO  ",
                            f"Fecha: {ahora.strftime('%d/%m/%Y %H:%M')}",
                            "--------------------------------",
                            "CANT PRODUCTO           SUBTOTAL",
                            "--------------------------------"
                        ]
                        for nom, d in st.session_state.carrito.items():
                            lineas.append(f"{d['cantidad']:<4} {nom[:18]:<18} ${d['precio']*d['cantidad']:>6.2f}")
                        lineas.extend([
                            "--------------------------------",
                            f"TOTAL:                  ${total_actual:>6.2f}",
                            f"EFECTIVO:               ${pago:>6.2f}",
                            f"CAMBIO:                 ${cambio:>6.2f}",
                            "================================",
                            "   ¡GRACIAS POR SU PREFERENCIA! "
                        ])
                        st.session_state.ultimo_ticket = "\n".join(lineas)
                        st.session_state.carrito = {}
                        st.rerun()

    if st.session_state.ultimo_ticket:
        with st.expander("📄 Ver último ticket cobrado"):
            st.code(st.session_state.ultimo_ticket)

    st.divider()

    # Buscador y Categoría
    busqueda = st.text_input("🔍 Buscar pan rápido:", placeholder="Escribe el nombre...")
    cat_sel = st.selectbox("📂 Categoría:", CATEGORIAS)

    # Selector rápido de cantidad antes de tocar el pan
    st.markdown("**🔢 Piezas a agregar por toque:**")
    q_cols = st.columns(5)
    rapidos = [1, 2, 5, 10, 15]
    for idx, num in enumerate(rapidos):
        with q_cols[idx]:
            marca = f"✅ {num}" if st.session_state.cant_agregar == num else f"{num}"
            if st.button(marca, key=f"q_{num}"):
                st.session_state.cant_agregar = num
                st.rerun()

    cant_manual = st.number_input("O escribe otra cantidad exacta:", min_value=1, step=1, value=int(st.session_state.cant_agregar))
    if cant_manual != st.session_state.cant_agregar:
        st.session_state.cant_agregar = cant_manual
        st.rerun()

    conn = get_conn()
    c = conn.cursor(cursor_factory=RealDictCursor)
    if busqueda.strip():
        c.execute("SELECT nombre, precio FROM panes WHERE activo=TRUE AND LOWER(nombre) LIKE %s ORDER BY nombre ASC", (f"%{busqueda.lower()}%",))
    else:
        c.execute("SELECT nombre, precio FROM panes WHERE activo=TRUE AND categoria=%s ORDER BY nombre ASC", (cat_sel,))
    panes = c.fetchall()
    conn.close()

    # Botones siempre en 2 columnas (tanto en PC como en celular)
    def agregar_pan_carrito(nombre, precio):
        cant = st.session_state.cant_agregar
        if nombre in st.session_state.carrito:
            st.session_state.carrito[nombre]["cantidad"] += cant
        else:
            st.session_state.carrito[nombre] = {"precio": float(precio), "cantidad": cant}
        st.session_state.cant_agregar = 1 # Regresa a 1 automáticamente tras agregar

    for i in range(0, len(panes), 2):
        col_a, col_b = st.columns(2)
        with col_a:
            p1 = panes[i]
            if st.button(f"{p1['nombre']}\n${float(p1['precio']):.2f}", key=f"btn_{p1['nombre']}"):
                agregar_pan_carrito(p1['nombre'], p1['precio'])
                st.rerun()
        with col_b:
            if i + 1 < len(panes):
                p2 = panes[i + 1]
                if st.button(f"{p2['nombre']}\n${float(p2['precio']):.2f}", key=f"btn_{p2['nombre']}"):
                    agregar_pan_carrito(p2['nombre'], p2['precio'])
                    st.rerun()

# ==========================================
# 3. TURNOS MAÑANA Y NOCHE
# ==========================================
elif st.session_state.perfil in ["MAÑANA", "NOCHE"]:
    turno = st.session_state.perfil
    fecha_hoy = ahora_mx().strftime("%Y-%m-%d")

    c_salir, c_titulo = st.columns([1, 2])
    with c_salir:
        if st.button("⬅ Salir"):
            st.session_state.perfil = None
            st.rerun()
    with c_titulo:
        st.markdown(f"### {'🌅' if turno=='MAÑANA' else '🌙'} {turno} ({fecha_hoy})")

    conn = get_conn()
    c = conn.cursor(cursor_factory=RealDictCursor)
    c.execute("SELECT id, nombre, categoria FROM panes WHERE activo=TRUE ORDER BY categoria ASC, nombre ASC")
    panes = c.fetchall()

    c.execute("SELECT pan_nombre, inicial, sobrante FROM inventario_diario WHERE fecha=%s", (fecha_hoy,))
    datos_hoy = {r["pan_nombre"]: r for r in c.fetchall()}
    conn.close()

    with st.form("form_inventario"):
        conteos = {}
        cat_actual = ""
        for p in panes:
            if p["categoria"] != cat_actual:
                cat_actual = p["categoria"]
                st.subheader(f"📌 {cat_actual}")
            previo = datos_hoy.get(p["nombre"], {"inicial": 0, "sobrante": 0})
            val = previo["inicial"] if turno == "MAÑANA" else previo["sobrante"]
            conteos[p["nombre"]] = st.number_input(p["nombre"], min_value=0, step=1, value=int(val), key=f"inv_{turno}_{p['id']}")

        if st.form_submit_button(f"💾 GUARDAR CONTEO DE {turno}", type="primary"):
            conn = get_conn()
            c = conn.cursor()
            for nom, cant in conteos.items():
                if turno == "MAÑANA":
                    c.execute("""INSERT INTO inventario_diario (fecha, pan_nombre, inicial) VALUES (%s, %s, %s)
                                 ON CONFLICT (fecha, pan_nombre) DO UPDATE SET inicial = EXCLUDED.inicial""", (fecha_hoy, nom, cant))
                else:
                    c.execute("""INSERT INTO inventario_diario (fecha, pan_nombre, sobrante) VALUES (%s, %s, %s)
                                 ON CONFLICT (fecha, pan_nombre) DO UPDATE SET sobrante = EXCLUDED.sobrante""", (fecha_hoy, nom, cant))
            conn.commit()
            conn.close()
            st.success(f"¡Conteo de {turno} guardado correctamente!")

# ==========================================
# 4. ADMINISTRADOR
# ==========================================
elif st.session_state.perfil == "ADMIN":
    c_salir, c_titulo = st.columns([1, 2])
    with c_salir:
        if st.button("⬅ Salir"):
            st.session_state.perfil = None
            st.rerun()
    with c_titulo:
        st.markdown("### 📊 Admin - Tadeo")

    tab1, tab2, tab3 = st.tabs(["📊 Ventas", "📋 Cuadre", "🥖 Clases y Precios"])

    with tab1:
        dias = st.radio("Periodo:", [0, 7, 30], format_func=lambda x: "Hoy" if x == 0 else f"Últimos {x} días", horizontal=True)
        fecha_ini = (ahora_mx() - timedelta(days=dias)).strftime("%Y-%m-%d")

        conn = get_conn()
        df_ventas = pd.read_sql("SELECT * FROM ventas WHERE fecha >= %s", conn, params=(fecha_ini,))
        df_detalle = pd.read_sql("""SELECT d.pan_nombre AS "Pan", SUM(d.cantidad) AS "Piezas", SUM(d.subtotal) AS "Total ($)"
                                    FROM detalle_ventas d JOIN ventas v ON d.venta_id = v.id
                                    WHERE v.fecha >= %s GROUP BY d.pan_nombre ORDER BY "Piezas" DESC""", conn, params=(fecha_ini,))
        conn.close()

        m1, m2 = st.columns(2)
        m1.metric("💰 Total Vendido", f"${df_ventas['total'].sum():,.2f}" if not df_ventas.empty else "$0.00")
        m2.metric("🧾 Tickets", len(df_ventas))

        if not df_detalle.empty:
            st.dataframe(df_detalle, use_container_width=True)
            fig = px.bar(df_detalle.head(8), x="Piezas", y="Pan", orientation="h", title="Top Panes Más Vendidos")
            fig.update_layout(yaxis={'categoryorder': 'total ascending'})
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No hay ventas registradas en este periodo.")

        conn = get_conn()
        df_v_all = pd.read_sql("""SELECT v.fecha, v.hora, v.id as ticket, d.pan_nombre, d.cantidad, d.precio_unitario, d.subtotal
                                  FROM detalle_ventas d JOIN ventas v ON d.venta_id = v.id ORDER BY v.id DESC""", conn)
        df_inv_all = pd.read_sql("SELECT fecha, pan_nombre, inicial as salio, sobrante as sobro, (inicial - sobrante) as diferencia FROM inventario_diario ORDER BY fecha DESC", conn)
        conn.close()

        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df_v_all.to_excel(writer, sheet_name="Detalle Ventas", index=False)
            df_inv_all.to_excel(writer, sheet_name="Cuadre Inventario", index=False)

        st.download_button("📥 DESCARGAR EXCEL", data=buffer.getvalue(),
                           file_name=f"Reporte_Tadeo_{ahora_mx().strftime('%Y%m%d')}.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    with tab2:
        fecha_q = st.date_input("Selecciona fecha a consultar:", value=ahora_mx().date())
        conn = get_conn()
        df_cuadre = pd.read_sql("""
            SELECT p.nombre AS "Clase de Pan",
                   COALESCE(i.inicial, 0) AS "Salió",
                   COALESCE(i.sobrante, 0) AS "Sobró",
                   (COALESCE(i.inicial, 0) - COALESCE(i.sobrante, 0)) AS "Diferencia",
                   COALESCE(v.cobrado, 0) AS "Caja"
            FROM panes p
            LEFT JOIN inventario_diario i ON p.nombre = i.pan_nombre AND i.fecha = %s
            LEFT JOIN (
                SELECT d.pan_nombre, SUM(d.cantidad) as cobrado
                FROM detalle_ventas d JOIN ventas ve ON d.venta_id = ve.id
                WHERE ve.fecha = %s GROUP BY d.pan_nombre
            ) v ON p.nombre = v.pan_nombre
            WHERE p.activo = TRUE AND (COALESCE(i.inicial, 0) > 0 OR COALESCE(i.sobrante, 0) > 0 OR COALESCE(v.cobrado, 0) > 0)
            ORDER BY p.nombre ASC
        """, conn, params=(str(fecha_q), str(fecha_q)))
        conn.close()
        st.dataframe(df_cuadre, use_container_width=True)

    with tab3:
        st.subheader("➕ Agregar Nueva Clase de Pan")
        with st.form("nuevo_pan"):
            n_nom = st.text_input("Nombre del pan")
            n_pre = st.number_input("Precio ($)", min_value=0.0, step=0.5)
            n_cat = st.selectbox("Categoría", CATEGORIAS)
            if st.form_submit_button("Guardar Nuevo Pan"):
                if n_nom.strip():
                    nom_limpio = n_nom.strip()
                    fecha_hoy = ahora_mx().strftime("%Y-%m-%d")
                    conn = get_conn()
                    c = conn.cursor()
                    c.execute("""INSERT INTO panes (nombre, precio, categoria, activo) VALUES (%s, %s, %s, TRUE) 
                                 ON CONFLICT (nombre) DO UPDATE SET precio=EXCLUDED.precio, categoria=EXCLUDED.categoria, activo=TRUE""",
                              (nom_limpio, n_pre, n_cat))
                    c.execute("""INSERT INTO inventario_diario (fecha, pan_nombre, inicial, sobrante) VALUES (%s, %s, 0, 0)
                                 ON CONFLICT (fecha, pan_nombre) DO NOTHING""", (fecha_hoy, nom_limpio))
                    conn.commit()
                    conn.close()
                    st.success(f"'{nom_limpio}' agregado a Caja, Mañana y Noche.")
                    st.rerun()

        st.divider()
        st.subheader("✏️ Modificar o Eliminar Clase")
        conn = get_conn()
        c = conn.cursor(cursor_factory=RealDictCursor)
        c.execute("SELECT id, nombre, precio, categoria FROM panes WHERE activo=TRUE ORDER BY categoria, nombre")
        lista_panes = c.fetchall()
        conn.close()

        if lista_panes:
            opciones = {f"{p['nombre']} ({p['categoria']} - ${float(p['precio']):.2f})": p for p in lista_panes}
            sel_label = st.selectbox("Selecciona el pan:", list(opciones.keys()))
            pan_sel = opciones[sel_label]

            ed_nom = st.text_input("Editar nombre", value=pan_sel["nombre"])
            ed_pre = st.number_input("Editar precio ($)", min_value=0.0, step=0.5, value=float(pan_sel["precio"]))
            ed_cat = st.selectbox("Editar categoría", CATEGORIAS, index=CATEGORIAS.index(pan_sel["categoria"]))

            b_mod, b_del = st.columns(2)
            with b_mod:
                if st.button("💾 Guardar Cambios"):
                    conn = get_conn()
                    c = conn.cursor()
                    c.execute("UPDATE panes SET nombre=%s, precio=%s, categoria=%s WHERE id=%s",
                              (ed_nom.strip(), ed_pre, ed_cat, pan_sel["id"]))
                    conn.commit()
                    conn.close()
                    st.success("Clase actualizada.")
                    st.rerun()
            with b_del:
                if st.button("🗑 Eliminar Clase"):
                    conn = get_conn()
                    c = conn.cursor()
                    c.execute("UPDATE panes SET activo=FALSE WHERE id=%s", (pan_sel["id"],))
                    conn.commit()
                    conn.close()
                    st.warning("Clase eliminada.")
                    st.rerun()
