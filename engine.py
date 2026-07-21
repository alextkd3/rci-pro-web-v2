from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Any
import math

DENSITY_AREA_CURVES = {
    "Ligero": {"area_min": 1500.0, "density_min": 0.10, "area_max": 3000.0, "density_max": 0.07},
    "Ordinario 1": {"area_min": 1500.0, "density_min": 0.15, "area_max": 3000.0, "density_max": 0.12},
    "Ordinario 2": {"area_min": 1500.0, "density_min": 0.20, "area_max": 3000.0, "density_max": 0.17},
    "Extra 1": {"area_min": 2500.0, "density_min": 0.30, "area_max": 5000.0, "density_max": 0.22},
    "Extra 2": {"area_min": 2500.0, "density_min": 0.40, "area_max": 5000.0, "density_max": 0.30},
}

STANDARD_PUMP_FLOWS_GPM = [25, 50, 100, 150, 200, 250, 300, 400, 450, 500, 750, 1000, 1250, 1500, 2000, 2500, 3000, 3500, 4000, 4500, 5000]

@dataclass(frozen=True)
class SprinklerResult:
    risk: str
    base_area_ft2: float
    density_gpm_ft2: float
    system_factor: float
    qr_reduction_fraction: float
    other_factor: float
    adjusted_area_ft2: float
    length_parallel_ft: float
    sprinklers_per_branch: int
    branches: int
    operating_sprinklers: int
    included_area_ft2: float
    excess_area_ft2: float
    coverage_ft2: float
    sprinkler_flow_gpm: float
    sprinkler_pressure_psi: float
    total_flow_gpm: float
    status: str
    observations: list[str]

@dataclass(frozen=True)
class StandpipeResult:
    standpipe_class: str
    standpipes: int
    fully_sprinklered: bool
    floor_area_ft2: float
    horizontal_three_or_more: bool
    demand_gpm: float
    residual_pressure_psi: float
    elevation_pressure_psi: float
    friction_losses_psi: float
    device_losses_psi: float
    base_pressure_psi: float
    duration_min: float
    status: str
    observations: list[str]

@dataclass(frozen=True)
class DemandResult:
    configuration: str
    sprinkler_net_gpm: float
    sprinkler_with_hose_gpm: float
    standpipe_gpm: float
    design_flow_gpm: float
    sprinkler_pressure_psi: float
    standpipe_pressure_psi: float
    common_losses_psi: float
    design_pressure_psi: float
    status: str
    observations: list[str]

@dataclass(frozen=True)
class StorageResult:
    design_flow_gpm: float
    refill_gpm: float
    net_flow_gpm: float
    duration_min: float
    useful_volume_m3: float
    unusable_volume_m3: float
    margin_volume_m3: float
    total_volume_m3: float
    status: str
    observations: list[str]

@dataclass(frozen=True)
class PumpResult:
    nominal_flow_gpm: float
    nominal_pressure_psi: float
    churn_pressure_psi: float
    pressure_150_psi: float
    design_flow_gpm: float
    required_system_pressure_psi: float
    suction_pressure_psi: float
    net_pressure_at_design_psi: float
    total_pressure_at_design_psi: float
    max_system_pressure_psi: float
    demand_ratio: float
    hydraulic_power_hp: float
    estimated_input_power_hp: float
    estimated_driver_hp: float
    component_rating_psi: float
    check_churn: str
    check_rated: str
    check_overload: str
    check_design: str
    status: str
    observations: list[str]

def interpolate_density(risk: str, area_ft2: float) -> float:
    curve = DENSITY_AREA_CURVES[risk]
    a0, d0 = curve["area_min"], curve["density_min"]
    a1, d1 = curve["area_max"], curve["density_max"]
    if area_ft2 <= a0:
        return d0
    if area_ft2 >= a1:
        return d1
    return d0 + (d1 - d0) * ((area_ft2 - a0) / (a1 - a0))

def calculate_sprinklers(
    risk, selection_method, custom_area_ft2, manual_density, system_type,
    response_type, ceiling_height_ft, spacing_branch_ft,
    spacing_between_branches_ft, k_factor, minimum_pressure_psi,
    max_listed_coverage_ft2, shape_factor, other_factor,
    dry_increment_pct=30.0, qr_reduction_limit_pct=40.0
) -> SprinklerResult:
    curve = DENSITY_AREA_CURVES[risk]
    if selection_method == "Punto mínimo de área":
        base_area, density = curve["area_min"], curve["density_min"]
    elif selection_method == "Punto máximo de área":
        base_area, density = curve["area_max"], curve["density_max"]
    elif selection_method == "Área personalizada":
        base_area, density = custom_area_ft2, interpolate_density(risk, custom_area_ft2)
    elif selection_method == "Densidad y área manual":
        base_area, density = custom_area_ft2, manual_density
    else:
        raise ValueError("Método de selección inválido.")

    system_factor = 1.0 + dry_increment_pct / 100.0 if system_type in {"Seco", "Preacción"} else 1.0
    qr_reduction = 0.0
    if response_type == "Respuesta rápida" and risk in {"Ligero", "Ordinario 1", "Ordinario 2"}:
        qr_reduction = max(0.0, min(qr_reduction_limit_pct / 100.0, 0.40 - 0.04 * max(ceiling_height_ft - 10.0, 0.0)))

    adjusted_area = base_area * system_factor * (1.0 - qr_reduction) * other_factor
    length_parallel = shape_factor * math.sqrt(adjusted_area)
    sprinklers_per_branch = max(1, math.ceil(length_parallel / spacing_branch_ft))
    branches = max(1, math.ceil(adjusted_area / (sprinklers_per_branch * spacing_branch_ft * spacing_between_branches_ft)))
    operating_sprinklers = sprinklers_per_branch * branches
    coverage = spacing_branch_ft * spacing_between_branches_ft
    included_area = operating_sprinklers * coverage
    excess_area = included_area - adjusted_area
    sprinkler_flow = density * coverage
    calculated_pressure = (sprinkler_flow / k_factor) ** 2
    sprinkler_pressure = max(calculated_pressure, minimum_pressure_psi)
    total_flow = operating_sprinklers * k_factor * math.sqrt(sprinkler_pressure)

    observations = []
    if coverage > max_listed_coverage_ft2:
        observations.append("La cobertura geométrica supera la cobertura máxima declarada.")
    if included_area + 1e-9 < adjusted_area:
        observations.append("El área incluida es inferior al área hidráulica ajustada.")
    if excess_area > max(coverage, adjusted_area * 0.20):
        observations.append("El redondeo geométrico genera un exceso de área significativo.")
    if response_type == "Respuesta rápida" and qr_reduction > 0:
        observations.append("La reducción por respuesta rápida debe verificarse con la edición contractual y la autoridad competente.")
    status = "REVISAR" if any(("supera" in x or "inferior" in x) for x in observations) else "CUMPLE"

    return SprinklerResult(
        risk, base_area, density, system_factor, qr_reduction, other_factor,
        adjusted_area, length_parallel, sprinklers_per_branch, branches,
        operating_sprinklers, included_area, excess_area, coverage,
        sprinkler_flow, sprinkler_pressure, total_flow, status, observations
    )

def calculate_standpipes(
    standpipe_class, standpipes, fully_sprinklered, floor_area_ft2,
    horizontal_three_or_more, elevation_m, friction_losses_psi,
    device_losses_psi, duration_min
) -> StandpipeResult:
    standpipes = max(1, int(standpipes))
    observations = []
    if standpipe_class == "Clase II":
        remote, additions, limit, residual = 100.0, 0.0, 100.0, 65.0
    else:
        remote = 750.0 if horizontal_three_or_more else 500.0
        if standpipes <= 1:
            additions = 0.0
        elif floor_area_ft2 > 80000 and not fully_sprinklered:
            additions = 500.0 + max(standpipes - 2, 0) * 250.0
        else:
            additions = (standpipes - 1) * 250.0
        limit = 1000.0 if fully_sprinklered else 1250.0
        residual = 100.0
    demand = min(remote + additions, limit)
    elevation_pressure = elevation_m * 1.42233
    base_pressure = residual + elevation_pressure + friction_losses_psi + device_losses_psi
    if horizontal_three_or_more:
        observations.append("Se aplicó la condición de montante horizontal con tres o más conexiones.")
    if demand == limit and standpipes > 1:
        observations.append("La demanda quedó limitada por el máximo configurado.")
    status = "CUMPLE" if demand > 0 and base_pressure > 0 and duration_min > 0 else "REVISAR"
    return StandpipeResult(
        standpipe_class, standpipes, fully_sprinklered, floor_area_ft2,
        horizontal_three_or_more, demand, residual, elevation_pressure,
        friction_losses_psi, device_losses_psi, base_pressure, duration_min,
        status, observations
    )

def combine_demands(
    configuration, sprinkler_flow_gpm, sprinkler_pressure_psi,
    sprinkler_hose_allowance_gpm, hose_already_included_gpm,
    standpipe_flow_gpm, standpipe_pressure_psi,
    additional_common_losses_psi, manual_flow_gpm=0.0,
    manual_pressure_psi=0.0
) -> DemandResult:
    observations = []
    net_hose = max(sprinkler_hose_allowance_gpm - hose_already_included_gpm, 0.0)
    sprinkler_with_hose = sprinkler_flow_gpm + net_hose
    if configuration == "Solo rociadores":
        flow = sprinkler_with_hose
        pressure = sprinkler_pressure_psi + additional_common_losses_psi
    elif configuration == "Solo montantes":
        flow = standpipe_flow_gpm
        pressure = standpipe_pressure_psi + additional_common_losses_psi
    elif configuration == "Combinado totalmente rociado":
        flow = max(sprinkler_with_hose, standpipe_flow_gpm)
        pressure = max(sprinkler_pressure_psi, standpipe_pressure_psi) + additional_common_losses_psi
        observations.append("Se adoptó el máximo de las demandas concurrentes configuradas.")
    elif configuration == "Combinado parcialmente/no rociado":
        flow = sprinkler_with_hose + standpipe_flow_gpm
        pressure = max(sprinkler_pressure_psi, standpipe_pressure_psi) + additional_common_losses_psi
        observations.append("Se sumaron las demandas por la configuración parcial/no rociada.")
    elif configuration == "Criterio manual":
        flow, pressure = manual_flow_gpm, manual_pressure_psi
        observations.append("Se aplicó un criterio manual; debe documentarse su justificación.")
    else:
        raise ValueError("Configuración de demanda inválida.")
    return DemandResult(
        configuration, sprinkler_flow_gpm, sprinkler_with_hose, standpipe_flow_gpm,
        flow, sprinkler_pressure_psi, standpipe_pressure_psi,
        additional_common_losses_psi, pressure,
        "CUMPLE" if flow > 0 and pressure > 0 else "REVISAR", observations
    )

def calculate_storage(design_flow_gpm, duration_min, refill_gpm, unusable_pct, margin_pct) -> StorageResult:
    observations = []
    if refill_gpm > design_flow_gpm:
        observations.append("La reposición supera la demanda; confirme su disponibilidad continua.")
    net_flow = max(design_flow_gpm - refill_gpm, 0.0)
    useful = net_flow * duration_min * 0.003785411784
    pre_margin = useful / max(1.0 - unusable_pct / 100.0, 0.01)
    unusable = pre_margin - useful
    total = pre_margin * (1.0 + margin_pct / 100.0)
    margin = total - pre_margin
    return StorageResult(
        design_flow_gpm, refill_gpm, net_flow, duration_min, useful, unusable,
        margin, total, "CUMPLE" if total > 0 else "REVISAR", observations
    )

def network_pressure_psi(flow_gpm, static_psi, residual_psi, test_flow_gpm) -> float:
    if test_flow_gpm <= 0 or static_psi <= residual_psi:
        raise ValueError("La prueba de flujo no es válida.")
    return static_psi - (static_psi - residual_psi) * (flow_gpm / test_flow_gpm) ** 1.85

def pump_pressure_psi(flow_gpm, nominal_flow_gpm, churn_pressure_psi, nominal_pressure_psi, pressure_150_psi) -> float:
    if nominal_flow_gpm <= 0:
        return 0.0
    if flow_gpm <= nominal_flow_gpm:
        return churn_pressure_psi - (churn_pressure_psi - nominal_pressure_psi) * (flow_gpm / nominal_flow_gpm)
    if flow_gpm <= 1.5 * nominal_flow_gpm:
        return nominal_pressure_psi - (nominal_pressure_psi - pressure_150_psi) * ((flow_gpm - nominal_flow_gpm) / (0.5 * nominal_flow_gpm))
    return pressure_150_psi - pressure_150_psi * 0.20 * ((flow_gpm - 1.5 * nominal_flow_gpm) / (0.5 * nominal_flow_gpm))

def select_standard_pump_flow(design_flow_gpm, policy) -> float:
    target = design_flow_gpm
    if policy == "Demanda ≤ 140 % nominal":
        target = design_flow_gpm / 1.4
    elif policy == "Demanda ≤ 150 % nominal":
        target = design_flow_gpm / 1.5
    for flow in STANDARD_PUMP_FLOWS_GPM:
        if flow >= target:
            return float(flow)
    return float(STANDARD_PUMP_FLOWS_GPM[-1])

def next_standard_motor_hp(required_hp) -> float:
    standards = [5, 7.5, 10, 15, 20, 25, 30, 40, 50, 60, 75, 100, 125, 150, 200, 250, 300, 350, 400, 500]
    for hp in standards:
        if hp >= required_hp:
            return float(hp)
    return math.ceil(required_hp / 50.0) * 50.0

def evaluate_pump(
    design_flow_gpm, required_system_pressure_psi, suction_pressure_psi,
    nominal_flow_gpm, nominal_pressure_psi, churn_pressure_psi,
    pressure_150_psi, pump_efficiency_pct, component_rating_psi
) -> PumpResult:
    net_design = pump_pressure_psi(
        design_flow_gpm, nominal_flow_gpm, churn_pressure_psi,
        nominal_pressure_psi, pressure_150_psi
    )
    total_design = net_design + suction_pressure_psi
    max_system = churn_pressure_psi + max(suction_pressure_psi, 0.0)
    ratio = design_flow_gpm / nominal_flow_gpm if nominal_flow_gpm > 0 else math.inf
    hydraulic_hp = design_flow_gpm * max(required_system_pressure_psi - suction_pressure_psi, 0.0) / 1714.0
    input_hp = hydraulic_hp / max(pump_efficiency_pct / 100.0, 0.01)
    driver_hp = next_standard_motor_hp(input_hp)

    check_churn = "CUMPLE" if churn_pressure_psi <= 1.40 * nominal_pressure_psi else "NO CUMPLE"
    check_rated = "CUMPLE" if nominal_pressure_psi > 0 and nominal_flow_gpm > 0 else "NO CUMPLE"
    check_overload = "CUMPLE" if pressure_150_psi >= 0.65 * nominal_pressure_psi else "NO CUMPLE"
    check_design = "CUMPLE" if ratio <= 1.50 and total_design >= required_system_pressure_psi else "NO CUMPLE"

    observations = []
    if ratio > 1.5:
        observations.append("La demanda supera el 150 % del caudal nominal.")
    elif ratio > 1.4:
        observations.append("La demanda está entre 140 % y 150 % del caudal nominal.")
    elif ratio < 0.9:
        observations.append("La bomba puede estar sobredimensionada para la demanda.")
    if check_churn == "NO CUMPLE":
        observations.append("La presión a cierre supera el 140 % de la presión nominal configurada.")
    if check_overload == "NO CUMPLE":
        observations.append("La presión al 150 % es inferior al 65 % de la presión nominal configurada.")
    if total_design < required_system_pressure_psi:
        observations.append("La presión total disponible no cubre la presión de diseño.")
    if max_system > component_rating_psi:
        observations.append("La presión máxima del sistema supera la presión nominal de los componentes.")

    critical = (
        check_churn == "NO CUMPLE"
        or check_overload == "NO CUMPLE"
        or check_design == "NO CUMPLE"
        or max_system > component_rating_psi
    )
    status = "NO CUMPLE" if critical else ("REVISAR" if observations else "CUMPLE")

    return PumpResult(
        nominal_flow_gpm, nominal_pressure_psi, churn_pressure_psi,
        pressure_150_psi, design_flow_gpm, required_system_pressure_psi,
        suction_pressure_psi, net_design, total_design, max_system, ratio,
        hydraulic_hp, input_hp, driver_hp, component_rating_psi,
        check_churn, check_rated, check_overload, check_design,
        status, observations
    )

def to_dict(value: Any) -> dict[str, Any]:
    return asdict(value)
