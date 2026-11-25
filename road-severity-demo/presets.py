"""Demo buttons: each one fills the form with a typical situation."""

PRESETS = {
    "Pedestrian hit on a fast highway in rain": dict(
        speed_kmh=100, road_class="National highway", road_type="Single carriageway (one road, two directions)",
        junction=False, urban="Rural / highway outside town", light="Dark - no street lights", weather="Raining",
        surface="Wet", hour=21, n_car=1, n_two=0, n_truck=0, n_bus=0, n_van=0, n_cycle=0, n_escooter=0, n_other=0,
        ped=True, moto=False, cyc=False, child=False, n_cas=1),
    "Two cars in a town centre": dict(
        speed_kmh=30, road_class="City or local street", road_type="Single carriageway (one road, two directions)",
        junction=True, urban="City / town", light="Daylight", weather="Clear", surface="Dry", hour=14,
        n_car=2, n_two=0, n_truck=0, n_bus=0, n_van=0, n_cycle=0, n_escooter=0, n_other=0,
        ped=False, moto=False, cyc=False, child=False, n_cas=1),
    "Truck and motorcycle on a state highway": dict(
        speed_kmh=80, road_class="State highway", road_type="Single carriageway (one road, two directions)",
        junction=False, urban="Rural / highway outside town", light="Daylight", weather="Clear", surface="Dry", hour=11,
        n_car=0, n_two=1, n_truck=1, n_bus=0, n_van=0, n_cycle=0, n_escooter=0, n_other=0,
        ped=False, moto=True, cyc=False, child=False, n_cas=1),
    "Cyclist hit in a busy street": dict(
        speed_kmh=30, road_class="City or local street", road_type="Single carriageway (one road, two directions)",
        junction=True, urban="City / town", light="Daylight", weather="Clear", surface="Dry", hour=9,
        n_car=1, n_two=0, n_truck=0, n_bus=0, n_van=0, n_cycle=1, n_escooter=0, n_other=0,
        ped=False, moto=False, cyc=True, child=False, n_cas=1),
}