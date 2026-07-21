from __future__ import annotations
from datetime import datetime
import pandas as pd
import streamlit as st

from engine import (
    DENSITY_AREA_CURVES, calculate_sprinklers, calculate_standpipes,
    combine_demands, calculate_storage, evaluate_pump,
    network_pressure_psi, select_standard_pump_flow, to_dict
)
from reports import flatten_results, html_report, project_json
from visuals import (
    density_area_curve_figure, demand_components_figure,
    pump_check_gauge, pump_curve_figure, pump_system_schematic,
    remote_area_schematic, standpipe_pressure_figure,
    standpipe_schematic, storage_breakdown_figure,
    validation_status_figure
)

st.set_page_config(
    page_title="RCI PRO Web V2",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
.block-container {padding-top:1rem;padding-bottom:3rem;max-width:1550px;}
div[data-testid="stMetric"] {
    background:#f4f8fb;border:1px solid #d7e3ee;
    padding:0.7rem;border-radius:0.65rem;
}
.rci-title {
    background:linear-gradient(90deg,#17365D,#0F6B78);
    padding:1.1rem 1.3rem;border-radius:0.75rem;color:white;margin-bottom:1rem;
}
.rci-title h1 {margin:0;font-size:2.1rem;}
.rci-title p {margin:0.35rem 0 0 0;}
.status-ok {background:#e2f0d9;border-left:7px solid #548235;padding:12px;border-radius:7px;}
.status-review {background:#fff2cc;border-left:7px solid #ed7d31;padding:12px;border-radius:7px;}
.status-no {background:#fce4d6;border-left:7px solid #c00000;padding:12px;border-radius:7px;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="rci-title">
  <h1>RCI PRO Web V2</h1>
  <p>Memoria hidráulica visual para rociadores, montantes, reserva y sistema de bombeo.</p>
</div>
""", unsafe_allow_html=True)

st.warning(
    "Herramienta de apoyo para ingeniería. No sustituye la revisión del diseñador responsable, "
    "los listados de productos, las ediciones contractuales ni la aprobación de la autoridad competente."
)

if "results" not in st.session_state:
    st.session_state.results = {}
if "project" not in st.session_state:
    st.session_state.project = {
        "name": "Proyecto RCI demostrativo V2",
        "location": "Colombia",
        "designer": "Alex Garzon"
    }

with st.sidebar:
    st.header("Proyecto")
    project_name = st.text_input("Nombre", st.session_state.project["name"])
    location = st.text_input("Ubicación", st.session_state.project["location"])
    designer = st.text_input("Diseñador", st.session_state.project["designer"])
    st.session_state.project.update({
        "name": project_name, "location": location, "designer": designer
    })
    st.divider()
    st.radio("Presentación de unidades", ["Imperial principal", "SI complementario"])
    st.caption("El motor conserva gpm, psi y ft para reproducir la memoria de referencia.")
    st.divider()
    st.markdown("**Versión:** 2.0.0")
    st.markdown("**Estado:** prototipo visual")
    if st.button("Restablecer demostración", use_container_width=True):
        st.session_state.clear()
        st.rerun()

tabs = st.tabs([
    "1. Rociadores",
    "2. Montantes",
    "3. Demanda y reserva",
    "4. Bomba NFPA 20",
    "5. Validación",
    "6. Informe y descargas"
])

with tabs[0]:
    st.subheader("Sistema de rociadores y área remota")
    left, right = st.columns(2)
    with left:
        risk = st.selectbox("Clasificación de riesgo", list(DENSITY_AREA_CURVES))
        selection_method = st.selectbox(
            "Punto de la curva",
            ["Punto mínimo de área", "Punto máximo de área",
             "Área personalizada", "Densidad y área manual"]
        )
        custom_area = st.number_input("Área personalizada [ft²]", 100.0, 10000.0, 1500.0, 50.0)
        manual_density = st.number_input("Densidad manual [gpm/ft²]", 0.01, 1.00, 0.15, 0.01, format="%.3f")
        system_type = st.selectbox("Tipo de sistema", ["Húmedo", "Seco", "Preacción"])
        response_type = st.selectbox("Respuesta", ["Estándar", "Respuesta rápida"], index=1)
        ceiling_height = st.number_input("Altura de techo [ft]", 5.0, 60.0, 12.0, 0.5)
        other_factor = st.number_input("Otros factores multiplicativos", 0.10, 5.00, 1.00, 0.05)
    with right:
        k_factor = st.number_input("Factor K [gpm/√psi]", 1.0, 40.0, 5.6, 0.1)
        min_pressure = st.number_input("Presión mínima del rociador [psi]", 1.0, 100.0, 7.0, 0.5)
        spacing_branch = st.number_input("Separación sobre ramal [ft]", 2.0, 30.0, 10.0, 0.5)
        spacing_between = st.number_input("Separación entre ramales [ft]", 2.0, 30.0, 13.0, 0.5)
        max_coverage = st.number_input("Cobertura máxima declarada [ft²]", 10.0, 1000.0, 130.0, 5.0)
        shape_factor = st.selectbox("Factor de forma", [1.2, 1.4])
        dry_increment = st.number_input("Incremento seco/preacción [%]", 0.0, 100.0, 30.0, 5.0)
        qr_limit = st.number_input("Reducción QR máxima [%]", 0.0, 40.0, 40.0, 5.0)

    sprinkler = calculate_sprinklers(
        risk, selection_method, custom_area, manual_density, system_type,
        response_type, ceiling_height, spacing_branch, spacing_between,
        k_factor, min_pressure, max_coverage, shape_factor, other_factor,
        dry_increment, qr_limit
    )
    st.session_state.results["sprinkler"] = to_dict(sprinkler)
    st.session_state.results["sprinkler_inputs"] = {
        "spacing_branch_ft": spacing_branch,
        "spacing_between_ft": spacing_between,
        "system_type": system_type,
        "response_type": response_type,
        "k_factor": k_factor
    }

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Área ajustada", f"{sprinkler.adjusted_area_ft2:,.1f} ft²")
    m2.metric("Rociadores operativos", sprinkler.operating_sprinklers)
    m3.metric("Caudal total", f"{sprinkler.total_flow_gpm:,.1f} gpm")
    m4.metric("Estado", sprinkler.status)

    f1, f2 = st.columns(2)
    with f1:
        st.plotly_chart(
            density_area_curve_figure(
                risk, sprinkler.base_area_ft2, sprinkler.density_gpm_ft2
            ),
            use_container_width=True
        )
    with f2:
        st.plotly_chart(
            remote_area_schematic(
                sprinkler.branches, sprinkler.sprinklers_per_branch,
                spacing_branch, spacing_between,
                sprinkler.adjusted_area_ft2, sprinkler.included_area_ft2
            ),
            use_container_width=True
        )

    summary = pd.DataFrame({
        "Variable": [
            "Área base", "Densidad adoptada", "Factor de sistema",
            "Reducción QR", "Longitud mínima paralela",
            "Rociadores por ramal", "Número de ramales",
            "Área incluida", "Exceso de área",
            "Caudal por rociador", "Presión por rociador"
        ],
        "Resultado": [
            f"{sprinkler.base_area_ft2:.1f} ft²",
            f"{sprinkler.density_gpm_ft2:.3f} gpm/ft²",
            f"{sprinkler.system_factor:.3f}",
            f"{100*sprinkler.qr_reduction_fraction:.1f} %",
            f"{sprinkler.length_parallel_ft:.2f} ft",
            f"{sprinkler.sprinklers_per_branch}",
            f"{sprinkler.branches}",
            f"{sprinkler.included_area_ft2:.1f} ft²",
            f"{sprinkler.excess_area_ft2:.1f} ft²",
            f"{sprinkler.sprinkler_flow_gpm:.2f} gpm",
            f"{sprinkler.sprinkler_pressure_psi:.2f} psi"
        ]
    })
    st.dataframe(summary, use_container_width=True, hide_index=True)
    for observation in sprinkler.observations:
        st.info(observation)

with tabs[1]:
    st.subheader("Gabinetes, conexiones de manguera y montantes")
    c1, c2 = st.columns(2)
    with c1:
        standpipe_class = st.selectbox("Clase", ["Clase I", "Clase II", "Clase III"])
        standpipes = st.number_input("Número de montantes simultáneos", 1, 20, 2)
        fully_sprinklered = st.checkbox("Edificio totalmente rociado", True)
        floor_area = st.number_input("Área máxima por piso [ft²]", 1000.0, 1000000.0, 50000.0, 1000.0)
        horizontal = st.checkbox("Montante horizontal con 3 o más conexiones", False)
    with c2:
        elevation = st.number_input("Elevación hasta conexión remota [m]", 0.0, 300.0, 18.0, 1.0)
        friction = st.number_input("Pérdidas de fricción [psi]", 0.0, 300.0, 20.0, 1.0)
        devices = st.number_input("Pérdidas en dispositivos [psi]", 0.0, 100.0, 5.0, 1.0)
        duration_standpipe = st.number_input("Duración considerada [min]", 10.0, 240.0, 30.0, 5.0)

    standpipe = calculate_standpipes(
        standpipe_class, int(standpipes), fully_sprinklered,
        floor_area, horizontal, elevation, friction, devices,
        duration_standpipe
    )
    st.session_state.results["standpipe"] = to_dict(standpipe)
    st.session_state.results["standpipe_inputs"] = {"elevation_m": elevation}

    a, b, c = st.columns(3)
    a.metric("Demanda de montantes", f"{standpipe.demand_gpm:,.0f} gpm")
    b.metric("Presión en base", f"{standpipe.base_pressure_psi:,.1f} psi")
    c.metric("Estado", standpipe.status)

    s1, s2 = st.columns(2)
    with s1:
        st.plotly_chart(
            standpipe_pressure_figure(to_dict(standpipe)),
            use_container_width=True
        )
    with s2:
        st.plotly_chart(
            standpipe_schematic(to_dict(standpipe), elevation),
            use_container_width=True
        )
    for observation in standpipe.observations:
        st.info(observation)

with tabs[2]:
    st.subheader("Demanda combinada y reserva")
    sprinkler_data = st.session_state.results.get("sprinkler")
    standpipe_data = st.session_state.results.get("standpipe")
    if not sprinkler_data or not standpipe_data:
        st.info("Complete primero las pestañas de rociadores y montantes.")
    else:
        col1, col2 = st.columns(2)
        with col1:
            configuration = st.selectbox(
                "Configuración del abastecimiento",
                ["Solo rociadores", "Solo montantes",
                 "Combinado totalmente rociado",
                 "Combinado parcialmente/no rociado",
                 "Criterio manual"],
                index=2
            )
            hose_allowance = st.number_input(
                "Demanda de mangueras del sistema de rociadores [gpm]",
                0.0, 1000.0, 250.0, 50.0
            )
            hose_included = st.number_input(
                "Mangueras ya incluidas en cálculo externo [gpm]",
                0.0, 1000.0, 0.0, 50.0
            )
            common_losses = st.number_input(
                "Pérdidas comunes adicionales [psi]",
                0.0, 200.0, 5.0, 1.0
            )
            manual_flow = st.number_input("Caudal manual [gpm]", 0.0, 10000.0, 0.0, 50.0)
            manual_pressure = st.number_input("Presión manual [psi]", 0.0, 1000.0, 0.0, 5.0)
        with col2:
            duration = st.number_input("Duración de reserva [min]", 10.0, 360.0, 60.0, 5.0)
            refill = st.number_input("Reposición confiable [gpm]", 0.0, 10000.0, 0.0, 10.0)
            unusable = st.number_input("Volumen no utilizable [%]", 0.0, 50.0, 5.0, 1.0)
            margin = st.number_input("Margen de volumen [%]", 0.0, 50.0, 10.0, 1.0)

        demand = combine_demands(
            configuration, sprinkler_data["total_flow_gpm"],
            sprinkler_data["sprinkler_pressure_psi"],
            hose_allowance, hose_included,
            standpipe_data["demand_gpm"],
            standpipe_data["base_pressure_psi"],
            common_losses, manual_flow, manual_pressure
        )
        storage = calculate_storage(
            demand.design_flow_gpm, duration, refill, unusable, margin
        )
        st.session_state.results["demand"] = to_dict(demand)
        st.session_state.results["storage"] = to_dict(storage)

        d1, d2, d3 = st.columns(3)
        d1.metric("Caudal de diseño", f"{demand.design_flow_gpm:,.1f} gpm")
        d2.metric("Presión de diseño", f"{demand.design_pressure_psi:,.1f} psi")
        d3.metric("Reserva geométrica", f"{storage.total_volume_m3:,.1f} m³")

        g1, g2 = st.columns(2)
        with g1:
            st.plotly_chart(
                demand_components_figure(to_dict(demand)),
                use_container_width=True
            )
        with g2:
            st.plotly_chart(
                storage_breakdown_figure(to_dict(storage)),
                use_container_width=True
            )
        for observation in demand.observations + storage.observations:
            st.info(observation)

with tabs[3]:
    st.subheader("Curva y evaluación del sistema de bombeo")
    demand_data = st.session_state.results.get("demand")
    if not demand_data:
        st.info("Complete primero la demanda combinada.")
    else:
        source_type = st.radio("Fuente de agua", ["Tanque", "Red pública"], horizontal=True)
        c1, c2 = st.columns(2)
        with c1:
            if source_type == "Tanque":
                min_level_m = st.number_input(
                    "Nivel mínimo sobre el eje de bomba [m]",
                    -10.0, 50.0, 1.5, 0.1
                )
                suction_losses = st.number_input(
                    "Pérdidas hasta brida de succión [psi]",
                    0.0, 50.0, 0.25, 0.05
                )
                suction_pressure = min_level_m * 1.42233 - suction_losses
            else:
                static_psi = st.number_input("Presión estática [psi]", 1.0, 300.0, 60.0, 1.0)
                residual_psi = st.number_input("Presión residual [psi]", 0.0, 299.0, 45.0, 1.0)
                test_flow = st.number_input("Caudal de prueba [gpm]", 1.0, 10000.0, 1500.0, 50.0)
                suction_pressure = network_pressure_psi(
                    demand_data["design_flow_gpm"],
                    static_psi, residual_psi, test_flow
                )
            policy = st.selectbox(
                "Política de preselección",
                ["Nominal ≥ demanda", "Demanda ≤ 140 % nominal",
                 "Demanda ≤ 150 % nominal"]
            )
            suggested_flow = select_standard_pump_flow(
                demand_data["design_flow_gpm"], policy
            )
            nominal_flow = st.number_input(
                "Caudal nominal [gpm]", 25.0, 5000.0,
                suggested_flow, 25.0
            )
        with c2:
            nominal_pressure = st.number_input("Presión nominal neta [psi]", 1.0, 1000.0, 170.0, 5.0)
            churn_pressure = st.number_input("Presión neta a cierre [psi]", 1.0, 1200.0, 190.0, 5.0)
            pressure_150 = st.number_input("Presión neta al 150 % [psi]", 0.0, 1000.0, 115.0, 5.0)
            efficiency = st.number_input("Eficiencia estimada [%]", 20.0, 95.0, 70.0, 1.0)
            component_rating = st.number_input("Presión nominal de componentes [psi]", 50.0, 1000.0, 250.0, 10.0)

        pump = evaluate_pump(
            demand_data["design_flow_gpm"],
            demand_data["design_pressure_psi"],
            suction_pressure, nominal_flow, nominal_pressure,
            churn_pressure, pressure_150, efficiency,
            component_rating
        )
        st.session_state.results["pump"] = to_dict(pump)
        st.session_state.results["pump_inputs"] = {"source_type": source_type}

        p1, p2, p3, p4 = st.columns(4)
        p1.metric("Presión de succión", f"{suction_pressure:,.2f} psi")
        p2.metric("Presión total disponible", f"{pump.total_pressure_at_design_psi:,.1f} psi")
        p3.metric("Driver estimado", f"{pump.estimated_driver_hp:,.0f} hp")
        p4.metric("Estado", pump.status)

        st.plotly_chart(
            pump_curve_figure(to_dict(pump)),
            use_container_width=True
        )

        st.markdown("#### Tres puntos de comprobación y punto de diseño")
        q1, q2, q3, q4 = st.columns(4)
        with q1:
            st.plotly_chart(
                pump_check_gauge(
                    "0 % · Cierre", pump.check_churn,
                    f"{pump.churn_pressure_psi:.0f} psi ≤ 140 % de {pump.nominal_pressure_psi:.0f} psi"
                ), use_container_width=True
            )
        with q2:
            st.plotly_chart(
                pump_check_gauge(
                    "100 % · Nominal", pump.check_rated,
                    f"{pump.nominal_flow_gpm:.0f} gpm @ {pump.nominal_pressure_psi:.0f} psi"
                ), use_container_width=True
            )
        with q3:
            st.plotly_chart(
                pump_check_gauge(
                    "150 % · Sobrecarga", pump.check_overload,
                    f"{pump.pressure_150_psi:.0f} psi ≥ 65 % de nominal"
                ), use_container_width=True
            )
        with q4:
            st.plotly_chart(
                pump_check_gauge(
                    "Punto de diseño", pump.check_design,
                    f"{pump.design_flow_gpm:.0f} gpm @ {pump.required_system_pressure_psi:.1f} psi"
                ), use_container_width=True
            )

        st.plotly_chart(
            pump_system_schematic(to_dict(pump), source_type),
            use_container_width=True
        )

        checks_df = pd.DataFrame([
            ["0 % · cierre", pump.churn_pressure_psi,
             "≤ 140 % de la presión nominal configurada", pump.check_churn],
            ["100 % · nominal", pump.nominal_pressure_psi,
             "Punto nominal declarado", pump.check_rated],
            ["150 % · sobrecarga", pump.pressure_150_psi,
             "≥ 65 % de la presión nominal configurada", pump.check_overload],
            ["Punto de diseño", pump.total_pressure_at_design_psi,
             "Presión total ≥ requerida y Q ≤ 150 % Qn", pump.check_design]
        ], columns=["Punto", "Presión [psi]", "Criterio configurado", "Estado"])
        st.dataframe(checks_df, use_container_width=True, hide_index=True)

        if pump.observations:
            for observation in pump.observations:
                st.warning(observation)
        else:
            st.success("La candidata supera los controles preliminares configurados.")

with tabs[4]:
    st.subheader("Validación integral")
    results = st.session_state.results
    checks = []
    def add_check(module, state, detail):
        checks.append({"Módulo": module, "Estado": state, "Detalle": detail})

    sprinkler_data = results.get("sprinkler")
    standpipe_data = results.get("standpipe")
    demand_data = results.get("demand")
    storage_data = results.get("storage")
    pump_data = results.get("pump")

    add_check(
        "Rociadores",
        sprinkler_data["status"] if sprinkler_data else "PENDIENTE",
        "Área remota, cobertura y curva densidad–área."
    )
    add_check(
        "Montantes",
        standpipe_data["status"] if standpipe_data else "PENDIENTE",
        "Demanda y composición de presión en base."
    )
    add_check(
        "Demanda",
        demand_data["status"] if demand_data else "PENDIENTE",
        "Simultaneidad y presión adoptada."
    )
    add_check(
        "Reserva",
        storage_data["status"] if storage_data else "PENDIENTE",
        f"{storage_data['total_volume_m3']:.1f} m³ calculados."
        if storage_data else "No calculada."
    )
    add_check(
        "Bomba",
        pump_data["status"] if pump_data else "PENDIENTE",
        "; ".join(pump_data["observations"])
        if pump_data and pump_data["observations"]
        else "Tres puntos y punto de diseño."
    )

    validation_df = pd.DataFrame(checks)
    st.session_state.results["validation"] = validation_df.to_dict(orient="records")
    st.dataframe(validation_df, use_container_width=True, hide_index=True)
    st.plotly_chart(
        validation_status_figure(validation_df),
        use_container_width=True
    )

    if (validation_df["Estado"] == "NO CUMPLE").any():
        st.markdown(
            '<div class="status-no"><b>El proyecto presenta incumplimientos críticos.</b></div>',
            unsafe_allow_html=True
        )
    elif (validation_df["Estado"].isin(["REVISAR", "PENDIENTE"])).any():
        st.markdown(
            '<div class="status-review"><b>El proyecto requiere completar o revisar información.</b></div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div class="status-ok"><b>Todos los módulos del prototipo aparecen conformes.</b></div>',
            unsafe_allow_html=True
        )

with tabs[5]:
    st.subheader("Informe y descargas")
    results = st.session_state.results
    project = st.session_state.project

    st.markdown("#### Resumen ejecutivo")
    summary_rows = []
    for module in ["sprinkler", "standpipe", "demand", "storage", "pump"]:
        data = results.get(module)
        if data:
            result_text = {
                "sprinkler": f"{data.get('total_flow_gpm',0):.1f} gpm",
                "standpipe": f"{data.get('demand_gpm',0):.1f} gpm",
                "demand": f"{data.get('design_flow_gpm',0):.1f} gpm @ {data.get('design_pressure_psi',0):.1f} psi",
                "storage": f"{data.get('total_volume_m3',0):.1f} m³",
                "pump": f"{data.get('nominal_flow_gpm',0):.0f} gpm @ {data.get('nominal_pressure_psi',0):.0f} psi"
            }[module]
            summary_rows.append({
                "Módulo": module.capitalize(),
                "Estado": data.get("status", "—"),
                "Resultado principal": result_text
            })
    if summary_rows:
        st.dataframe(
            pd.DataFrame(summary_rows),
            use_container_width=True,
            hide_index=True
        )

    json_bytes = project_json(project, results)
    csv_bytes = flatten_results(results).to_csv(index=False).encode("utf-8")
    html_bytes = html_report(project, results)

    d1, d2, d3 = st.columns(3)
    with d1:
        st.download_button(
            "Descargar proyecto JSON", data=json_bytes,
            file_name="proyecto_rci_pro_v2.json",
            mime="application/json", use_container_width=True
        )
    with d2:
        st.download_button(
            "Descargar resultados CSV", data=csv_bytes,
            file_name="resultados_rci_pro_v2.csv",
            mime="text/csv", use_container_width=True
        )
    with d3:
        st.download_button(
            "Descargar memoria HTML", data=html_bytes,
            file_name="memoria_rci_pro_v2.html",
            mime="text/html", use_container_width=True
        )

    with st.expander("Ver paquete completo del proyecto"):
        st.json({
            "metadata": {
                **project,
                "generated_at": datetime.now().isoformat(timespec="seconds"),
                "application": "RCI PRO Web V2.0.0"
            },
            "results": results
        }, expanded=False)

    st.markdown("""
    #### Alcance de la V2
    - Curva densidad–área con punto seleccionado.
    - Esquema automático del área remota.
    - Diagramas de montante, demanda y reserva.
    - Curva de bomba con puntos 0 %, 100 %, 150 % y punto de diseño.
    - Esquema conceptual del sistema de bombeo.
    - Validación visual y memoria HTML descargable.
    - No incluye todavía un solucionador completo de redes malladas ni sustituye una curva certificada del fabricante.
    """)
