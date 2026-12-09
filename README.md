# Swiggy Care Copilot

## Overview

A local Python capstone that predicts whether a food order will lead to a refund request, routes care tickets into six categories, and answers questions from a 12-policy synthetic handbook. The agent reads orders, calculates wallet credits, looks up policies, and remembers earlier turns within each session.

## Setup

Use Python 3.12 for the recorded environment. From the repository root:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell use `.venv\Scripts\Activate.ps1`. On macOS, XGBoost may require OpenMP (`brew install libomp`). On platforms where the pinned CPU-wheel build of PyTorch is unavailable, install the platform's CPU-compatible PyTorch build separately and record the adjusted version before rerunning the results. MiniLM downloads once from Hugging Face, runs locally on CPU, and requires no key. After it is cached, set `HF_HUB_OFFLINE=1` for offline runs.

## How to reproduce

Run from the repository root. Use `OMP_NUM_THREADS=2` and `OPENBLAS_NUM_THREADS=1` to limit CPU oversubscription where supported.

```sh
python src/generate_data.py
python -m src.data
python -m src.features
python -m src.segments
python -m src.train
python -m src.text
python -m src.rag
python -m src.agent
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

In a second terminal in the same directory, run `python -m src.api_demo` to regenerate the API log. The first model-backed requests include warm-up overhead. Timings depend on hardware. Start a fresh local server for comparable session results.

## Repository layout

| Location | Contents |
| --- | --- |
| `src/` | Data generator, reusable processing and model code, agent, CLI evaluations |
| `data/raw/` | Generator outputs |
| `data/processed/` | Cleaned orders, features, customer mapping, model table, and policy index |
| `models/` | Trained assets, configuration, and model registry |
| `prompts/` | Static prompt instructions |
| `docs/` | Data audits, evaluation tables, transcripts, and request logs |
| `app.py` | Local FastAPI application |

## Versions used

Python 3.12.16, NumPy 2.3.5, pandas 2.2.3, scikit-learn 1.8.0, XGBoost 3.4.1, PyTorch 2.15.0+cpu, sentence-transformers 6.3.0. The generated data contains 4,080 raw rows, 4,000 unique orders, 900 tickets, and 12 policies. Other direct package versions are recorded in `requirements.txt`.

## Results summary

| Component | Measured result |
| --- | --- |
| Refund champion | Tuned XGBoost, CV ROC AUC 0.7747 and test ROC AUC 0.7965 |
| Refund champion at 0.50 | Precision 0.9474, recall 0.2118, F1 0.3462 |
| Refund champion at selected threshold 0.20 | Precision 0.3878, recall 0.4471, F1 0.4153, total decision cost INR 6,540 |
| Ticket TF-IDF logistic regression | Test macro-F1 0.9500 |
| Ticket MiniLM + MLP | Test macro-F1 0.9778 |
| Policy section retrieval | hit@1 9/12, hit@3 12/12 |
| Policy fixed-size retrieval | hit@1 10/12, hit@3 11/12 |
| Policy keyword baseline | hit@1 5/12, hit@3 8/12 |
| Policy abstention | 3/3 unrelated queries refused with the development threshold |

## Model card

**Intended use.** Rank completed orders for human support review. The target is a refund request. Delays calculated using actual delivery time require that the final delivery time be known.

**Data and metrics.** The food-delivery data and policy handbook are synthetic. The hold-out metrics above come from the committed data. The two location groups were evaluated at the selected threshold. The Metro–Tier-2 gaps were 6.59 percentage points in flag rate, 0.33 in recall, 15.89 in precision, and 7.31 in false-positive rate. Tier-2 had only 18 positive test examples. The precision gap warrants further review.

**Limitations and human oversight.** Repeated customers can appear in train and test, and cleaning and segmentation use all rows by design. Threshold choice uses the test set as specified by the assignment. Section retrieval can rank the wrong policy first. The local demo keeps session information in memory and has no authentication or order-ownership verification. Before operational use, require authorization to access order details and have a person review refund eligibility, adverse decisions, and uncertain policy answers.

## Monitoring and retraining

| Signal | Trigger and action |
| --- | --- |
| Weekly refund-request rate | A shift of 3 percentage points from the training rate for two weeks triggers a label/data check and a new validation run. |
| Delivery-delay distribution | A median shift greater than 5 minutes for two weeks triggers a feature drift investigation and retraining if the change persists. |
| Ticket category mix | A 10-point mix change for a category over two weekly windows triggers relabeling and classifier reevaluation. |
| Policy section hit@1 | A change to the handbook, or a drop below 85% on a representative fresh review set, triggers index rebuild and policy answer review. |

## Versioning

Store code, pinned dependencies, policy text, report tables and small synthetic examples in Git. In production, track immutable large data snapshots, embedding indexes and model assets in DVC or an equivalent artifact store. Code alone cannot reconstruct a trained model without the exact inputs, split, dependencies, parameters and training environment. This self-contained capstone keeps the small generated artifacts with the repository for grading.

## Responsible AI checklist

| Item | Status | Evidence |
| --- | --- | --- |
| Data representativeness | Not met | The generator covers several scenarios but has no real operational sample. |
| Missing data and outliers handled | Met | `docs/data_audit.md` documents imputation and outlier flags. |
| Bias evaluated on all groups | Met for the specified groups | `docs/modelling_report.md` compares Metro and Tier-2. Other dimensions remain untested. |
| Stability under cross-validation | Met | The modelling report gives five-fold ROC AUC means and standard deviations. |
| Explainability | Met | The modelling report gives coefficient sparsity and two feature importance measures. |
| Privacy | Met for the demo | The generator uses synthetic data. Operational access controls are a prerequisite. |
| Human oversight for high-risk decisions | Met as a documented rule | Model card requires human review for adverse decisions and uncertain policy answers. |
| Continuous monitoring | Not met | Thresholds and responses are documented. The project has no operational monitor. |
