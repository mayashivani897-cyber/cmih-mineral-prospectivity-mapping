# Rajasthan Lithium & REE Prospectivity Mapping

A machine learning and geospatial dashboard mapping potential **lithium pegmatite** and **rare earth element (REE)** zones across the **Nagaur and Bhilwara districts of Rajasthan, India**. Developed for **Problem Statement 01** of the **Critical Minerals Innovation Hackathon 2026** (JNARDDC Nagpur).

## Live Demo
- Interactive Dashboard (GitHub Pages): `https://<your-username>.github.io/rajasthan-mineral-prospectivity/dashboard/`

## Tech Stack
- **Data & Satellite Imagery:** Sentinel-2 via Google Earth Engine API
- **Geospatial Processing:** GeoPandas, Folium
- **Modeling:** XGBoost
- **Frontend Dashboard:** HTML, Bootstrap, Leaflet, Leaflet.heat

## Repository Structure
- `notebooks/` – End-to-end GEE extraction, XGBoost training, and visualization notebooks
- `src/` – Modular Python scripts for preprocessing, training, and exporting the dashboard
- `dashboard/` – Interactive Leaflet heatmap and locality prospectivity rationale table
- `data/` – Processed GeoJSON/CSV outputs (large raw rasters excluded via `.gitignore`)

## Getting Started
```bash
git clone [https://github.com/](https://github.com/)<your-username>/rajasthan-mineral-prospectivity.git
cd rajasthan-mineral-prospectivity
pip install -r requirements.txt
