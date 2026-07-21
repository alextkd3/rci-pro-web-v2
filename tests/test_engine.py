from engine import (
    calculate_sprinklers, calculate_standpipes,
    combine_demands, calculate_storage, evaluate_pump
)

def test_reference_case():
    sprinkler = calculate_sprinklers(
        "Ordinario 1", "Punto mínimo de área", 1500, 0.15,
        "Húmedo", "Respuesta rápida", 12, 10, 13,
        5.6, 7, 130, 1.2, 1.0
    )
    assert sprinkler.operating_sprinklers == 8
    assert round(sprinkler.adjusted_area_ft2, 1) == 1020.0

    standpipe = calculate_standpipes(
        "Clase I", 2, True, 50000, False, 18, 20, 5, 30
    )
    assert standpipe.demand_gpm == 750
    assert round(standpipe.base_pressure_psi, 3) == 150.602

    demand = combine_demands(
        "Combinado totalmente rociado",
        sprinkler.total_flow_gpm,
        sprinkler.sprinkler_pressure_psi,
        250, 0,
        standpipe.demand_gpm,
        standpipe.base_pressure_psi,
        5
    )
    assert demand.design_flow_gpm == 750
    assert round(demand.design_pressure_psi, 3) == 155.602

    storage = calculate_storage(750, 60, 0, 5, 10)
    assert 197 < storage.total_volume_m3 < 198

    pump = evaluate_pump(
        demand.design_flow_gpm,
        demand.design_pressure_psi,
        1.883495,
        750, 170, 190, 115, 70, 250
    )
    assert pump.check_churn == "CUMPLE"
    assert pump.check_rated == "CUMPLE"
    assert pump.check_overload == "CUMPLE"
    assert pump.check_design == "CUMPLE"
