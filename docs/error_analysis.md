# Error Analysis

The historical 5,000-row synthetic run reported MAE 4.6030 minutes, but its sealed-test feature CSV contained a duplicate target column. Treat that number as historical only; it is not a valid sealed-test result under the corrected split process. `scripts/prepare_submission.py` writes a current `error_analysis` section with residual MAE by zone, traffic, weather and distance band, plus the largest absolute errors. Inspect those slices after running the pipeline; they are synthetic-data diagnostics, not proof of real-world model behavior.

The sealed test includes a second-year festival-shift slice with stronger demand, heavier traffic and longer preparation, plus a normal-period comparison. Report both counts and MAEs beside the median baseline. The model may struggle with rare combinations, festivals, heavy rain, route exceptions, and workload spikes. These are distribution and edge-case risks, not evidence of a causal mechanism.
