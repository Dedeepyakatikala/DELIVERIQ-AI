# AI Coding and Agent Usage

This document records actual implementation mistakes encountered during development. It does not claim mistakes that did not occur.

## 1. Incorrect generator entry point

**Suggestion/generated state:** The synthetic generator module was created under `src/data`, while the initial run command used `scripts/generate_synthetic_data.py`, which did not exist.

**Why incorrect:** It broke the documented script entry point and prevented data generation.

**Detection:** The command returned `No such file or directory` before running the pipeline.

**Correction:** Added a `scripts/generate_synthetic_data.py` wrapper that calls the module's `main()` function.

## 2. Missing script package path

**Suggestion/generated state:** The wrapper imported `src.data.generate_synthetic_data` directly.

**Why incorrect:** When Python executes a file in `scripts/`, the repository root is not always inserted into `sys.path`, producing `ModuleNotFoundError: No module named 'src'`.

**Detection:** The wrapper run failed in script mode.

**Correction:** Inserted the repository root into `sys.path` in the wrapper before importing `src`.

## 3. DatetimeIndex `.dt` misuse

**Suggestion/generated state:** Synthetic timestamp construction returned a `DatetimeIndex`, and the generator called `timestamps.dt.hour`.

**Why incorrect:** `.dt` is an accessor for Series, while the result was a `DatetimeIndex`.

**Detection:** The generation run raised `AttributeError: 'DatetimeIndex' object has no attribute 'dt'`.

**Correction:** Wrapped timestamp construction in `pd.Series(...)` so the pandas datetime API was valid.

## 4. Dependency alignment mistake

**Suggestion/generated state:** The initial environment had FastAPI 0.104.1 with Pydantic 2.5.0 and lacked `pydantic-settings`.

**Why incorrect:** The settings module could not import, and the package versions were not aligned with the pinned requirements.

**Detection:** API test collection failed with `ModuleNotFoundError: pydantic_settings`.

**Correction:** Installed `pydantic-settings`, FastAPI 0.115.12, Starlette 0.46.2, and the database HTTP dependencies.
