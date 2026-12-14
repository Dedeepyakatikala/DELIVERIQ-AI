from src.data.generate_synthetic_data import generate_orders


def test_seeded_generator_builds_a_later_festival_distribution_shift():
    orders = generate_orders(5_000, seed=42)
    shifted = orders.loc[orders['festival_shift'] == 1]
    earlier_festival = orders.loc[(orders['is_festival'] == 1) & (orders['festival_shift'] == 0)]

    assert len(shifted) > 0
    assert len(earlier_festival) > 0
    assert (shifted['weather_source'] == 'synthetic').all()
    assert shifted['active_rider_orders'].mean() > earlier_festival['active_rider_orders'].mean()
    assert shifted['estimated_prep_time_min'].mean() > earlier_festival['estimated_prep_time_min'].mean()
