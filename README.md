# Lightkurve Interactive

An interactive web application built with **Streamlit** and the **Lightkurve** library for exploring and processing light curves from TESS, Kepler, and K2.

![Lightkurve Interactive Workspace](images/lk_interactive_lc.png)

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

## Quick Example Workflow (Kepler-69 Reference)

1. **Archive Search & Data Selection:**
   Open the sidebar **Archive Search** panel, set Target Name to `Kepler-69`, select Mission `Kepler`, and click **Search MAST Archives**. Select search result entries across quarters in **0. Search Results** and click **Download** to load them into memory.

   ![Archive Search & Data Selection](images/lk_interactive_k69_data.png)

2. **Inspect Raw Light Curves:**
   Navigate to **2. Light Curve** to inspect all downloaded quarterly raw light curves for Kepler-69.

   ![Raw Light Curves Overview](images/lk_interactive_k69_all_light_curves.png)

3. **Stitch & Process Light Curve:**
   Stitch multiple quarters into a continuous light curve, apply outlier removal via sigma clipping, and detrend using Savitzky-Golay filtering (`flatten`) or normalization (`normalize`) to isolate transit signals.

   ![Stitched & Processed Light Curve](images/lk_interactive_k69_stitch_clean.png)

4. **Periodogram Analysis:**
   Navigate to **3. Periodogram**, select the periodogram method (e.g., Box Least Squares / BLS), set period bounds, and click **Compute Periodogram** to search for candidate transit periods and reference epochs ($t_0$).

   ![Periodogram Analysis](images/lk_interactive_k69_periodogram.png)

5. **Phase Folding:**
   Navigate to **4. Phase Folding** to fold the cleaned light curve on detected candidate periods with phase binning to inspect phase-folded transit profile depth and shape.

   ![Phase Folding](images/lk_interactive_k69_fold.png)

6. **Plot Collections & Export:**
   Click **Add Plot(s) to Collection** under any rendered figure to save and view dashboard cards in **5. Plot Collections**, or export executable Python scripts.

---

## License

Distributed under the [MIT License](LICENSE).
