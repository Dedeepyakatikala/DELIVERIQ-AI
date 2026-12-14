# Operations Recommendations

## What the current model suggests

The synthetic delivery-time formula makes route duration and restaurant preparation the largest direct contributors. Traffic, rainfall, rider workload, peak periods and festival demand also increase the generated target. These relationships are assumptions built into synthetic data; they are useful for exercising the product and are not evidence of causal effects in a real delivery network.

## Actions to validate with real operations data

1. **Reduce kitchen uncertainty.** Track quoted and actual preparation time by restaurant and menu period. Alert dispatch when preparation exceeds the quote, and use the measured restaurant history to update ETAs.
2. **Plan for congestion.** Compare route-time errors by zone and time of day. If observed congestion is persistent, stage riders closer to affected zones and provide customers a wider ETA range.
3. **Prepare for weather and festivals.** Compare the festival-shift slice with ordinary days. Increase rider and kitchen capacity only where real historical data confirms demand or travel-time changes.
4. **Balance rider workload.** Monitor active orders and assignment-to-pickup time. Avoid adding assignments to riders whose active workload is already associated with elevated delivery times.
5. **Review vehicle and route exceptions.** Investigate long residuals by vehicle, distance band and route provider. Separate map-provider errors from actual courier delays.

## Operating guardrails

- Use MAE and the largest-error review with the baseline before changing dispatch policies.
- Validate recommendations on recent, consented, non-personal operational aggregates. This repository contains synthetic data only.
- Treat model explanations as associations in the model, not causal claims. A late delivery can have causes not captured in the inputs.
- Monitor festival and normal-period errors separately; retrain only after the split and sealed-test process is repeated.
