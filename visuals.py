from __future__ import annotations
from typing import Any
import pandas as pd
import plotly.graph_objects as go
from engine import DENSITY_AREA_CURVES, pump_pressure_psi

COLORS = {
    "navy": "#17365D", "teal": "#0F6B78", "blue": "#2F75B5",
    "green": "#548235", "orange": "#ED7D31", "red": "#C00000",
    "gray": "#7F8C8D"
}

def density_area_curve_figure(risk: str, selected_area: float, selected_density: float) -> go.Figure:
    curve = DENSITY_AREA_CURVES[risk]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=[curve["area_min"], curve["area_max"]],
        y=[curve["density_min"], curve["density_max"]],
        mode="lines+markers", name=f"Curva {risk}",
        line={"width": 4, "color": COLORS["teal"]}, marker={"size": 9}
    ))
    fig.add_trace(go.Scatter(
        x=[selected_area], y=[selected_density],
        mode="markers+text", name="Punto adoptado",
        marker={"size": 15, "color": COLORS["orange"], "symbol": "diamond"},
        text=[f"{selected_area:.0f} ft² · {selected_density:.3f} gpm/ft²"],
        textposition="top center"
    ))
    fig.update_layout(
        title="Curva densidad–área y punto adoptado",
        xaxis_title="Área de operación [ft²]",
        yaxis_title="Densidad [gpm/ft²]",
        template="plotly_white", height=430,
        legend={"orientation": "h", "y": -0.22},
        margin={"l": 55, "r": 25, "t": 70, "b": 80}
    )
    return fig

def remote_area_schematic(branches: int, sprinklers_per_branch: int,
                          spacing_branch_ft: float, spacing_between_ft: float,
                          adjusted_area_ft2: float, included_area_ft2: float) -> go.Figure:
    fig = go.Figure()
    width = max((sprinklers_per_branch - 1) * spacing_branch_ft, spacing_branch_ft)
    height = max((branches - 1) * spacing_between_ft, spacing_between_ft)
    for branch in range(branches):
        y = branch * spacing_between_ft
        fig.add_shape(type="line", x0=0, x1=width, y0=y, y1=y,
                      line={"color": COLORS["navy"], "width": 3})
        xs = [i * spacing_branch_ft for i in range(sprinklers_per_branch)]
        fig.add_trace(go.Scatter(
            x=xs, y=[y] * sprinklers_per_branch, mode="markers",
            marker={"size": 14, "color": COLORS["red"], "symbol": "circle-open",
                    "line": {"width": 3}},
            name="Rociadores operativos" if branch == 0 else None,
            showlegend=branch == 0,
            hovertemplate="Rociador operativo<br>x=%{x:.1f} ft<br>y=%{y:.1f} ft<extra></extra>"
        ))
    fig.add_shape(
        type="rect",
        x0=-spacing_branch_ft/2, x1=width+spacing_branch_ft/2,
        y0=-spacing_between_ft/2, y1=height+spacing_between_ft/2,
        fillcolor="rgba(47,117,181,0.12)",
        line={"color": COLORS["blue"], "width": 2, "dash": "dash"},
        layer="below"
    )
    fig.add_annotation(
        x=width/2, y=height+spacing_between_ft,
        text=f"Área ajustada: {adjusted_area_ft2:,.0f} ft² · Área incluida: {included_area_ft2:,.0f} ft²",
        showarrow=False, font={"size": 13, "color": COLORS["navy"]}
    )
    fig.update_layout(
        title="Esquema automático del área remota",
        xaxis_title="Dirección sobre ramales [ft]",
        yaxis_title="Separación entre ramales [ft]",
        template="plotly_white", height=460,
        legend={"orientation": "h", "y": -0.18},
        margin={"l": 55, "r": 25, "t": 80, "b": 70}
    )
    fig.update_yaxes(scaleanchor="x", scaleratio=1)
    return fig

def standpipe_pressure_figure(standpipe: dict[str, Any]) -> go.Figure:
    labels = ["Residual", "Elevación", "Fricción", "Dispositivos"]
    values = [
        standpipe["residual_pressure_psi"],
        standpipe["elevation_pressure_psi"],
        standpipe["friction_losses_psi"],
        standpipe["device_losses_psi"],
    ]
    fig = go.Figure()
    for label, value, color in zip(
        labels, values,
        [COLORS["teal"], COLORS["blue"], COLORS["orange"], COLORS["gray"]]
    ):
        fig.add_trace(go.Bar(
            x=["Presión en base"], y=[value], name=label,
            marker_color=color, text=[f"{value:.1f} psi"], textposition="inside"
        ))
    fig.update_layout(
        barmode="stack",
        title=f"Composición de la presión en base: {sum(values):.1f} psi",
        yaxis_title="Presión [psi]", template="plotly_white", height=420,
        legend={"orientation": "h", "y": -0.22},
        margin={"l": 55, "r": 25, "t": 70, "b": 80}
    )
    return fig

def standpipe_schematic(standpipe: dict[str, Any], elevation_m: float) -> go.Figure:
    fig = go.Figure()
    fig.add_shape(type="line", x0=0, x1=0, y0=0, y1=elevation_m,
                  line={"color": COLORS["navy"], "width": 8})
    fig.add_shape(type="line", x0=-0.8, x1=0.8, y0=0, y1=0,
                  line={"color": COLORS["teal"], "width": 12})
    fig.add_shape(type="line", x0=0, x1=1.2, y0=elevation_m, y1=elevation_m,
                  line={"color": COLORS["orange"], "width": 6})
    fig.add_trace(go.Scatter(
        x=[0, 0, 1.2], y=[0, elevation_m, elevation_m],
        mode="markers", marker={"size": [18, 14, 18],
        "color": [COLORS["teal"], COLORS["blue"], COLORS["red"]]},
        text=["Base del montante", "Punto alto", "Conexión remota"],
        hoverinfo="text", showlegend=False
    ))
    fig.add_annotation(x=0.1, y=elevation_m/2, text=f"Δz = {elevation_m:.1f} m",
                       showarrow=False, textangle=-90)
    fig.add_annotation(
        x=0.6, y=elevation_m + max(elevation_m*0.08, 1),
        text=f"{standpipe['demand_gpm']:.0f} gpm · {standpipe['residual_pressure_psi']:.0f} psi residual",
        showarrow=False
    )
    fig.update_layout(
        title="Esquema conceptual del montante remoto",
        xaxis={"visible": False, "range": [-1.5, 2.0]},
        yaxis_title="Elevación [m]", template="plotly_white",
        height=430, margin={"l": 55, "r": 25, "t": 70, "b": 45}
    )
    return fig

def demand_components_figure(demand: dict[str, Any]) -> go.Figure:
    labels = ["Rociadores", "Rociadores + mangueras", "Montantes", "Demanda adoptada"]
    values = [
        demand["sprinkler_net_gpm"], demand["sprinkler_with_hose_gpm"],
        demand["standpipe_gpm"], demand["design_flow_gpm"]
    ]
    fig = go.Figure(go.Bar(
        x=labels, y=values,
        marker_color=[COLORS["blue"], COLORS["teal"], COLORS["orange"], COLORS["navy"]],
        text=[f"{x:.1f}" for x in values], textposition="outside"
    ))
    fig.update_layout(
        title="Comparación de demandas hidráulicas",
        yaxis_title="Caudal [gpm]", template="plotly_white",
        height=430, margin={"l": 55, "r": 25, "t": 70, "b": 80}
    )
    return fig

def storage_breakdown_figure(storage: dict[str, Any]) -> go.Figure:
    parts = [
        ("Volumen útil", storage["useful_volume_m3"], COLORS["blue"]),
        ("Volumen no utilizable", storage["unusable_volume_m3"], COLORS["gray"]),
        ("Margen", storage["margin_volume_m3"], COLORS["orange"]),
    ]
    fig = go.Figure()
    for label, value, color in parts:
        fig.add_trace(go.Bar(
            x=["Reserva geométrica"], y=[value], name=label,
            marker_color=color, text=[f"{value:.1f} m³"], textposition="inside"
        ))
    fig.update_layout(
        barmode="stack",
        title=f"Composición de la reserva: {storage['total_volume_m3']:.1f} m³",
        yaxis_title="Volumen [m³]", template="plotly_white", height=430,
        legend={"orientation": "h", "y": -0.20},
        margin={"l": 55, "r": 25, "t": 70, "b": 75}
    )
    return fig

def pump_curve_figure(pump: dict[str, Any]) -> go.Figure:
    qn = pump["nominal_flow_gpm"]
    q_values = [i * 1.6 * qn / 80 for i in range(81)]
    net_pressures = [
        pump_pressure_psi(
            q, qn, pump["churn_pressure_psi"],
            pump["nominal_pressure_psi"], pump["pressure_150_psi"]
        ) for q in q_values
    ]
    total_pressures = [p + pump["suction_pressure_psi"] for p in net_pressures]
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=q_values, y=net_pressures, mode="lines",
        name="Curva neta de bomba",
        line={"color": COLORS["navy"], "width": 4}
    ))
    fig.add_trace(go.Scatter(
        x=q_values, y=total_pressures, mode="lines",
        name="Curva total con succión",
        line={"color": COLORS["teal"], "width": 3, "dash": "dash"}
    ))
    checkpoints = [
        ("0 % · Cierre", 0.0, pump["churn_pressure_psi"], COLORS["red"]),
        ("100 % · Nominal", qn, pump["nominal_pressure_psi"], COLORS["blue"]),
        ("150 % · Sobrecarga", 1.5*qn, pump["pressure_150_psi"], COLORS["orange"]),
    ]
    for label, q, p, color in checkpoints:
        fig.add_trace(go.Scatter(
            x=[q], y=[p], mode="markers+text", name=label,
            marker={"size": 15, "color": color, "symbol": "diamond"},
            text=[label], textposition="top center"
        ))
    fig.add_trace(go.Scatter(
        x=[pump["design_flow_gpm"]],
        y=[pump["net_pressure_at_design_psi"]],
        mode="markers+text", name="Punto de diseño",
        marker={"size": 17, "color": COLORS["green"], "symbol": "star"},
        text=["Punto de diseño"], textposition="bottom center"
    ))
    fig.add_hline(
        y=pump["required_system_pressure_psi"],
        line_dash="dot", line_color=COLORS["red"],
        annotation_text=f"Presión requerida: {pump['required_system_pressure_psi']:.1f} psi",
        annotation_position="top left"
    )
    fig.add_hline(
        y=pump["component_rating_psi"],
        line_dash="dash", line_color=COLORS["gray"],
        annotation_text=f"Componentes: {pump['component_rating_psi']:.0f} psi",
        annotation_position="bottom right"
    )
    fig.update_layout(
        title="Curva de bomba y tres puntos de comprobación",
        xaxis_title="Caudal [gpm]", yaxis_title="Presión [psi]",
        template="plotly_white", height=560,
        legend={"orientation": "h", "y": -0.23},
        margin={"l": 60, "r": 30, "t": 80, "b": 110}
    )
    return fig

def pump_check_gauge(title: str, status: str, detail: str) -> go.Figure:
    value = 1 if status == "CUMPLE" else 0
    color = COLORS["green"] if status == "CUMPLE" else COLORS["red"]
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=value,
        number={"font": {"size": 1}},
        title={"text": f"<b>{title}</b><br><span style='font-size:12px'>{detail}</span>"},
        gauge={
            "axis": {"range": [0, 1], "tickvals": [0, 1], "ticktext": ["NO", "SÍ"]},
            "bar": {"color": color},
            "steps": [
                {"range": [0, 0.5], "color": "#F4CCCC"},
                {"range": [0.5, 1], "color": "#D9EAD3"}
            ]
        }
    ))
    fig.update_layout(height=230, margin={"l": 25, "r": 25, "t": 70, "b": 20})
    return fig

def pump_system_schematic(pump: dict[str, Any], source_type: str) -> go.Figure:
    fig = go.Figure()
    source_label = "Tanque" if source_type == "Tanque" else "Red pública"
    nodes = [
        (0, 0, source_label, COLORS["blue"]),
        (2, 0, "Succión", COLORS["teal"]),
        (4, 0, "Bomba", COLORS["red"]),
        (6, 0, "Descarga", COLORS["orange"]),
        (8, 0, "Sistema RCI", COLORS["navy"])
    ]
    for i in range(len(nodes)-1):
        fig.add_annotation(
            x=nodes[i+1][0]-0.45, y=0,
            ax=nodes[i][0]+0.45, ay=0,
            xref="x", yref="y", axref="x", ayref="y",
            showarrow=True, arrowhead=3, arrowsize=1.2,
            arrowwidth=2.5, arrowcolor=COLORS["gray"]
        )
    for x, y, label, color in nodes:
        fig.add_trace(go.Scatter(
            x=[x], y=[y], mode="markers+text",
            marker={"size": 55, "color": color, "line": {"color": "white", "width": 2}},
            text=[label], textposition="bottom center",
            hovertemplate=f"{label}<extra></extra>", showlegend=False
        ))
    fig.add_annotation(x=2, y=0.8, text=f"P succión = {pump['suction_pressure_psi']:.2f} psi", showarrow=False)
    fig.add_annotation(x=4, y=0.8, text=f"{pump['nominal_flow_gpm']:.0f} gpm @ {pump['nominal_pressure_psi']:.0f} psi", showarrow=False)
    fig.add_annotation(x=8, y=0.8, text=f"Demanda = {pump['design_flow_gpm']:.0f} gpm @ {pump['required_system_pressure_psi']:.1f} psi", showarrow=False)
    fig.update_layout(
        title="Esquema conceptual del sistema de bombeo",
        xaxis={"visible": False, "range": [-1, 9]},
        yaxis={"visible": False, "range": [-1.2, 1.5]},
        template="plotly_white", height=330,
        margin={"l": 25, "r": 25, "t": 70, "b": 30}
    )
    return fig

def validation_status_figure(checks: pd.DataFrame) -> go.Figure:
    mapping = {"CUMPLE": 2, "REVISAR": 1, "PENDIENTE": 1, "NO CUMPLE": 0}
    colors = {"CUMPLE": COLORS["green"], "REVISAR": COLORS["orange"],
              "PENDIENTE": COLORS["gray"], "NO CUMPLE": COLORS["red"]}
    fig = go.Figure(go.Bar(
        x=checks["Módulo"],
        y=[mapping.get(x, 1) for x in checks["Estado"]],
        marker_color=[colors.get(x, COLORS["gray"]) for x in checks["Estado"]],
        text=checks["Estado"], textposition="inside"
    ))
    fig.update_layout(
        title="Estado visual de módulos",
        yaxis={"range": [0, 2.3], "tickvals": [0,1,2],
               "ticktext": ["NO CUMPLE","REVISAR","CUMPLE"]},
        template="plotly_white", height=400,
        margin={"l": 70, "r": 25, "t": 70, "b": 70}
    )
    return fig
