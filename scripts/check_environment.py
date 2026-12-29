"""Verificacao basica do ambiente; executar apos uv sync."""
import importlib
import sys

modules = ["pandas", "numpy", "sklearn", "imblearn", "matplotlib", "streamlit", "pyarrow", "joblib", "xgboost", "shap"]
print("Python:", sys.version.split()[0])
failures = []
for name in modules:
    try:
        mod = importlib.import_module(name)
        print(f"{name}: {getattr(mod, '__version__', 'instalado')}")
    except ImportError as exc:
        failures.append(name)
        print(f"{name}: ERRO ({exc})")
if failures:
    raise SystemExit("Dependencias ausentes: " + ", ".join(failures))
print("Dependencias basicas disponiveis.")
