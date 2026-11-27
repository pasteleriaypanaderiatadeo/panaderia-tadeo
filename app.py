import streamlit as st
import psycopg2
from psycopg2.extras import RealDictCursor
import pandas as pd
from datetime import datetime, timedelta
import pytz
import io
import plotly.express as px

# ==========================================
# CONFIGURACIÓN DE PÁGINA Y ZONA HORARIA
# ==========================================
st.set_page_config(page_title="Panadería y pastelería Tadeo", page_icon="🥐", layout="wide")
ZONA_MX = pytz.timezone("America/Mexico_City")

def ahora_mx():
    return datetime.now(ZONA_MX)

# URL de Supabase (Se lee desde los Secrets de Streamlit o ponla aquí para pruebas locales)
DB_URL = st.secrets.get("SUPABASE_URL", "PEGA_AQUI_TU_URL_DE_SUPABASE_SI_PRUEBAS_EN_PC")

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

# Estilos CSS para hacer botones grandes y táctiles en tablet/celular
st.markdown("""
<style>
    div.stButton > button {
        width: 100%;
        height: 62px;
        font-size: 16px;
        font-weight: bold;
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)

# Estado de sesión
if "perfil" not in st.session_state:
    st.session_state.perfil = None
if "carrito" not in st.session_state:
    st.session_state.carrito = {}
if "ultimo_ticket" not in st.session_state:
    st.session_state.ultimo_ticket = None

# ==========================================
# 1. PANTALLA DE SELECCIÓN DE PERFIL
# ==========================================
if st.session_state.perfil is None:
    st.markdown("<h1 style='text-align: center; color: #5C3A21;'>🥐 Panadería y pastelería Tadeo 🎂</h1>", unsafe_allow_html=True)
    st.markdown("<h4 style='text-align: center;'>Selecciona tu perfil para comenzar:</h4>", unsafe_allow_html=True)
    st.write("")

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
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
    top1, top2 = st.columns([1, 5])
    with top1:
        if st.button("⬅ Salir"):
            st.session_state.perfil = None
            st.session_state.carrito = {}
            st.rerun()
    with top2:
        st.markdown("### 🛒 Panadería y pastelería Tadeo | CAJA")

    col_izq, col_der = st.columns([2.2, 1.2])

    with col_izq:
        busqueda = st.text_input("🔍 Buscar pan rápido:", placeholder="Escribe el nombre...")
        cat_sel = st.radio("Categoría:", CATEGORIAS, horizontal=True)

        conn = get_conn()
        c = conn.cursor(cursor_factory=RealDictCursor)
        if busqueda.strip():
            c.execute("SELECT nombre, precio FROM panes WHERE activo=TRUE AND LOWER(nombre) LIKE %s ORDER BY nombre ASC", (f"%{busqueda.lower()}%",))
        else:
            c.execute("SELECT nombre, precio FROM panes WHERE activo=TRUE AND categoria=%s ORDER BY nombre ASC", (cat_sel,))
        panes = c.fetchall()
        conn.close()

        # Cuadrícula de 3 columnas para tablet/celular
        cols = st.columns(3)
        for idx, p in enumerate(panes):
            with cols[idx % 3]:
                if st.button(f"{p['nombre']}\n${float(p['precio']):.2f}", key=f"btn_{p['nombre']}"):
                    nom = p['nombre']
                    if nom in st.session_state.carrito:
                        st.session_state.carrito[nom]["cantidad"] += 1
                    else:
                        st.session_state.carrito[nom] = {"precio": float(p['precio']), "cantidad": 1}
                    st.rerun()

    with col_der:
        st.markdown("### 🧾 Ticket Actual")
        if not st.session_state.carrito:
            st.info("Toca un pan para agregarlo.")
        else:
            total = 0.0
            for nom, d in list(st.session_state.carrito.items()):
                sub = d["precio"] * d["cantidad"]
                total += sub
                c1, c2, c3 = st.columns([2.5, 1, 1])
                c1.write(f"**{nom}** (${sub:.2f})")
                c2.write(f"x{d['cantidad']}")
                if c3.button("➖", key=f"del_{nom}"):
                    st.session_state.carrito[nom]["cantidad"] -= 1
                    if st.session_state.carrito[nom]["cantidad"] <= 0:
                        del st.session_state.carrito[nom]
                    st.rerun()

            st.divider()
            st.markdown(f"## TOTAL: ${total:.2f}")

            pago = st.number_input("¿Con cuánto paga el cliente? ($)", min_value=0.0, step=10.0, value=float(total))
            cambio = pago - total
            if cambio >= 0:
                st.success(f"**Cambio: ${cambio:.2f}**")
            else:
                st.error(f"**Falta: ${abs(cambio):.2f}**")

            b1, b2 = st.columns(2)
            with b1:
                if st.button("🗑 Vaciar"):
                    st.session_state.carrito = {}
                    st.rerun()
            with b2:
                if st.button("✅ COBRAR", type="primary"):
                    if pago < total:
                        st.error("El pago es menor al total.")
                    else:
                        ahora = ahora_mx()
                        conn = get_conn()
                        c = conn.cursor()
                        c.execute("INSERT INTO ventas (fecha, hora, total, pago, cambio) VALUES (%s, %s, %s, %s, %s) RETURNING id",
                                  (ahora.strftime("%Y-%m-%d"), ahora.strftime("%H:%M:%S"), total, pago, cambio))
                        venta_id = c.fetchone()[0]
                        for nom, d in st.session_state.carrito.items():
                            c.execute("INSERT INTO detalle_ventas (venta_id, pan_nombre, cantidad, precio_unitario, subtotal) VALUES (%s, %s, %s, %s, %s)",
                                      (venta_id, nom, d["cantidad"], d["precio"], d["precio"] * d["cantidad"]))
                        conn.commit()
                        conn.close()

                        # Generar texto de ticket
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
                            f"TOTAL:                  ${total:>6.2f}",
                            f"EFECTIVO:               ${pago:>6.2f}",
                            f"CAMBIO:                 ${cambio:>6.2f}",
                            "================================",
                            "   ¡GRACIAS POR SU PREFERENCIA! "
                        ])
                        st.session_state.ultimo_ticket = "\n".join(lineas)
                        st.session_state.carrito = {}
                        st.rerun()

        if st.session_state.ultimo_ticket:
            st.divider()
            st.caption("Último ticket generado (Ctrl+P para imprimir):")
            st.code(st.session_state.ultimo_ticket)

# ==========================================
# 3. TURNOS MAÑANA Y NOCHE
# ==========================================
elif st.session_state.perfil in ["MAÑANA", "NOCHE"]:
    turno = st.session_state.perfil
    fecha_hoy = ahora_mx().strftime("%Y-%m-%d")

    top1, top2 = st.columns([1, 5])
    with top1:
        if st.button("⬅ Salir"):
            st.session_state.perfil = None
            st.rerun()
    with top2:
        st.markdown(f"### {'🌅' if turno=='MAÑANA' else '🌙'} CONTEO {turno} ({fecha_hoy})")

    conn = get_conn()
    c = conn.cursor(cursor_factory=RealDictCursor)
    c.execute("SELECT nombre, categoria FROM panes WHERE activo=TRUE ORDER BY categoria ASC, nombre ASC")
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
            conteos[p["nombre"]] = st.number_input(p["nombre"], min_value=0, step=1, value=int(val), key=f"inv_{p['nombre']}")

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
            st.success(f"¡Conteo de {turno} guardado en la nube!")

# ==========================================
# 4. ADMINISTRADOR
# ==========================================
elif st.session_state.perfil == "ADMIN":
    top1, top2 = st.columns([1, 5])
    with top1:
        if st.button("⬅ Salir"):
            st.session_state.perfil = None
            st.rerun()
    with top2:
        st.markdown("### 📊 PANEL DE ADMINISTRACIÓN - Panadería Tadeo")

    tab1, tab2, tab3 = st.tabs(["📊 Ventas y Gráficas", "📋 Cuadre (Salió vs Sobró)", "🥖 Precios, Editar y Eliminar"])

    with tab1:
        dias = st.radio("Periodo:", [0, 7, 30], format_func=lambda x: "Hoy" if x == 0 else f"Últimos {x} días", horizontal=True)
        fecha_ini = (ahora_mx() - timedelta(days=dias)).strftime("%Y-%m-%d")

        conn = get_conn()
        df_ventas = pd.read_sql("SELECT * FROM ventas WHERE fecha >= %s", conn, params=(fecha_ini,))
        df_detalle = pd.read_sql("""SELECT d.pan_nombre, SUM(d.cantidad) as piezas, SUM(d.subtotal) as dinero
                                    FROM detalle_ventas d JOIN ventas v ON d.venta_id = v.id
                                    WHERE v.fecha >= %s GROUP BY d.pan_nombre ORDER BY piezas DESC""", conn, params=(fecha_ini,))
        conn.close()

        m1, m2 = st.columns(2)
        m1.metric("💰 Total Vendido", f"${df_ventas['total'].sum():,.2f}" if not df_ventas.empty else "$0.00")
        m2.metric("🧾 Tickets Cobrados", len(df_ventas))

        if not df_detalle.empty:
            c1, c2 = st.columns(2)
            with c1:
                st.dataframe(df_detalle, use_container_width=True)
            with c2:
                fig = px.bar(df_detalle.head(8), x="piezas", y="pan_nombre", orientation="h", title="Top Panes Más Vendidos")
                fig.update_layout(yaxis={'categoryorder': 'total ascending'})
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No hay ventas registradas en este periodo.")

        # Exportar Excel
        conn = get_conn()
        df_v_all = pd.read_sql("""SELECT v.fecha, v.hora, v.id as ticket, d.pan_nombre, d.cantidad, d.precio_unitario, d.subtotal
                                  FROM detalle_ventas d JOIN ventas v ON d.venta_id = v.id ORDER BY v.id DESC""", conn)
        df_inv_all = pd.read_sql("SELECT fecha, pan_nombre, inicial as salio, sobrante as sobro, (inicial - sobrante) as diferencia FROM inventario_diario ORDER BY fecha DESC", conn)
        conn.close()

        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df_v_all.to_excel(writer, sheet_name="Detalle Ventas", index=False)
            df_inv_all.to_excel(writer, sheet_name="Cuadre Inventario", index=False)

        st.download_button("📥 DESCARGAR REPORTE EN EXCEL", data=buffer.getvalue(),
                           file_name=f"Reporte_Tadeo_{ahora_mx().strftime('%Y%m%d')}.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    with tab2:
        fecha_q = st.date_input("Selecciona fecha a consultar:", value=ahora_mx().date())
        conn = get_conn()
        df_cuadre = pd.read_sql("""
            SELECT i.pan_nombre AS "Clase de Pan",
                   i.inicial AS "Salió (Mañana)",
                   i.sobrante AS "Sobró (Noche)",
                   (i.inicial - i.sobrante) AS "Diferencia",
                   COALESCE(v.cobrado, 0) AS "Cobrado en Caja"
            FROM inventario_diario i
            LEFT JOIN (
                SELECT d.pan_nombre, SUM(d.cantidad) as cobrado
                FROM detalle_ventas d JOIN ventas ve ON d.venta_id = ve.id
                WHERE ve.fecha = %s GROUP BY d.pan_nombre
            ) v ON i.pan_nombre = v.pan_nombre
            WHERE i.fecha = %s AND (i.inicial > 0 OR i.sobrante > 0 OR v.cobrado > 0)
            ORDER BY i.pan_nombre ASC
        """, conn, params=(str(fecha_q), str(fecha_q)))
        conn.close()
        st.dataframe(df_cuadre, use_container_width=True)

    with tab3:
        st.subheader("➕ Agregar Nueva Clase de Pan")
        with st.form("nuevo_pan"):
            fc1, fc2, fc3 = st.columns(3)
            n_nom = fc1.text_input("Nombre del pan")
            n_pre = fc2.number_input("Precio ($)", min_value=0.0, step=0.5)
            n_cat = fc3.selectbox("Categoría", CATEGORIAS)
            if st.form_submit_button("Guardar Nuevo Pan"):
                if n_nom.strip():
                    conn = get_conn()
                    c = conn.cursor()
                    c.execute("INSERT INTO panes (nombre, precio, categoria, activo) VALUES (%s, %s, %s, TRUE) ON CONFLICT (nombre) DO UPDATE SET precio=EXCLUDED.precio, categoria=EXCLUDED.categoria, activo=TRUE",
                              (n_nom.strip(), n_pre, n_cat))
                    conn.commit()
                    conn.close()
                    st.success(f"'{n_nom}' guardado correctamente.")
                    st.rerun()

        st.divider()
        st.subheader("✏️ Modificar o Eliminar Clase Existente")
        conn = get_conn()
        c = conn.cursor(cursor_factory=RealDictCursor)
        c.execute("SELECT id, nombre, precio, categoria FROM panes WHERE activo=TRUE ORDER BY categoria, nombre")
        lista_panes = c.fetchall()
        conn.close()

        if lista_panes:
            opciones = {f"{p['nombre']} ({p['categoria']} - ${float(p['precio']):.2f})": p for p in lista_panes}
            sel_label = st.selectbox("Selecciona el pan:", list(opciones.keys()))
            pan_sel = opciones[sel_label]

            ec1, ec2, ec3 = st.columns(3)
            ed_nom = ec1.text_input("Editar nombre", value=pan_sel["nombre"])
            ed_pre = ec2.number_input("Editar precio ($)", min_value=0.0, step=0.5, value=float(pan_sel["precio"]))
            ed_cat = ec3.selectbox("Editar categoría", CATEGORIAS, index=CATEGORIAS.index(pan_sel["categoria"]))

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
                    st.warning("Clase eliminada del menú.")
                    st.rerun()