# Lightkurve Interactive

An interactive web application built with **Streamlit** and the **Lightkurve** library for exploring and processing light curves from TESS, Kepler, and K2.

![Lightkurve Interactive Workspace](images/lk_interactive_0.png)

---

## Key Features

* **Archive Search:**
  * Search MAST for pre-processed light curves (SPOC, QLP, KEPLER, EVEREST) or Full Frame Image (FFI) Target Pixel Files (TPF).
  * Target of interest extracted from arxiv feed.

* **Target Pixel File & Aperture Photometry:**
  * Interactive pixel aperture threshold selection and background subtraction.
  * Inspection of individual cadence frames.

* **Light Curve Processing Pipeline:**
  * Outlier removal via sigma clipping and NaN filtering.
  * Detrending using Savitzky-Golay filtering (`flatten`) with optional transit protection masking, or normalization (`normalize`).

* **Periodogram Analysis:**
  * Search for periodic signals using Box Least Squares (BLS) for exoplanet transits or Lomb-Scargle for stellar variability and rotation.
  * Automated extraction of highest-power periods and reference epochs ($t_0$).

* **Phase Folding & Diagnostics:**
  * Fold light curves on candidate periods with phase binning.
  * River Plot heatmaps for transit timing variation (TTV) detection.
  * Centroid shift tracking to evaluate background false positives.

* **In-Memory Object Registry:**
  * Every downloaded or processed dataset is stored as a named object in memory.
  * Equivalent processing steps available to download as raw code 

---

## Prerequisites & Installation

1. **Clone the repository (or download the project files):**
   ```bash
   git clone https://github.com/johnwez1/lightkurve-interactive.git
   cd lightkurve-interactive
   ```

2. **Create and activate a Python virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

---

## Running the Application

Launch the Streamlit app:
```bash
streamlit run app.py
```

The app will open automatically in your browser at `http://localhost:8501`.

---

## Quick Example Workflow

1. Open the sidebar **Archive Search** panel.
2. Select **Data Mode** (e.g., `Pre-processed Light Curve`), set Target Name: `AU Mic`, Mission: `TESS`, Sector Numbers: `1`, and click **Search MAST Archives**.
3. In **0. Search Results**, select search result entries and click **Download**.
4. (Optional) Inspect pixel cutouts and extract custom aperture light curves in **1. TPF**.
5. Navigate to **2. Light Curve**, adjust parameters (outlier removal, flattening, binning), and click **Clean**.
6. Navigate to **3. Periodogram**, set method (BLS or Lomb-Scargle) and period bounds, and click **Compute Periodogram** to find candidate signals.

![Periodogram Analysis](images/lk_interactive_1.png)

7. Navigate to **4. Phase Folding** to inspect phase-folded light curve profiles.
8. Click **Add Plot(s) to Collection** under any rendered figure to save and view dashboard cards in **5. Plot Collections**.

---

## License

Distributed under the [MIT License](LICENSE).
