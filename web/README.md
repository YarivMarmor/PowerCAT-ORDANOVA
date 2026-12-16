# PowerCAT / ORDANOVA — Streamlit research preview

Deploy `YarivMarmor/PowerCAT-ORDANOVA`, branch `streamlit-web-preview`, main file `web/streamlit_app.py`, Python 3.12; no Secrets.

From the repository root:
    pip install -r web/requirements.txt
    streamlit run web/streamlit_app.py
    python -m unittest discover -s web -p test_web.py

The original v0.5.2 core, validation, and Matplotlib chart routines remain untouched. The UI includes all ten bundled examples; I,K,Y or I,J,K,Y frequency table upload, design review and confirmation, ordinal/nominal Monte Carlo parameters and progress, observed decomposition and preliminary inference, CSV export including run settings, PDF/CDF (empirical and reflected KDE), component selection, range/zoom, histogram and smoothing controls, and PNG/SVG/PDF export. Graph configuration does not rerun the simulation.

Limits: 250 KB input, 2,000 factorial cells, 10 million observations, 50,000 iterations, and 20 million iteration × factorial cells per run. These limits are web-only; original batch size is preserved for seeded parity. Uploads are handled by the original path-based parser using a temporary file which is deleted after parsing. Use nonsensitive data only.

Research preview, not a scientifically validated inferential tool. One-way simulation and Monte Carlo p-values, critical values and power remain under VBA validation; unbalanced two-way designs are rejected. Cloud preview tests compare all ten bundled examples against the desktop engine with the same seed and confirm observed wine reference values, graph generation, resource guards, and Streamlit interaction. The original Windows application is unaffected.
