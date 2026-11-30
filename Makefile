PY ?= python

.PHONY: test theory compas dev sweep noise analyze figures all

test:      ; $(PY) -m pytest -q tests
theory:    ; $(PY) scripts/verify_theory_sympy.py && $(PY) scripts/convexity.py
compas:    ; $(PY) scripts/reproduce_compas.py
dev:       ; $(PY) scripts/run.py dev
sweep:     ; $(PY) scripts/run.py sweep --jobs 4
noise:     ; $(PY) scripts/run.py noise
analyze:   ; $(PY) scripts/analyze.py
figures:   ; $(PY) scripts/figures.py

# one command that regenerates the headline frontier figure from data
all: test theory compas dev sweep noise analyze figures
