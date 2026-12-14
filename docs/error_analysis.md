# Error Analysis

The historical 5,000-row synthetic run reported MAE 4.6030 minutes, but its sealed-test feature CSV contained a duplicate target column. Treat that number as historical only; it is not a valid sealed-test result under the corrected split process. Re-run a clean split and evaluation before publishing current metrics. Residual analysis by zone, traffic, weather, and distance should also be completed for each newly trained model.

The model is most likely to struggle with rare combinations, festivals, heavy rain, route exceptions, and workload spikes. These are distribution and edge-case risks, not evidence of a causal mechanism.
