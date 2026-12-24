# Mineral Prospectivity Mapping (CMIH 2026)

A Python-based geospatial machine learning prototype developed for **Problem Statement 01** of the **Critical Minerals Innovation Hackathon (CMIH) 2026** organized by JNARDDC Nagpur.

This project maps high-probability zones for **lithium pegmatites** and **rare earth elements (REEs)** across the **Nagaur and Bhilwara districts of Rajasthan** using satellite remote sensing and gradient-boosted decision trees.

## Tech Stack
* **Remote Sensing:** Sentinel-2 imagery via Google Earth Engine (GEE) API
* **Geospatial Processing:** GeoPandas, Shapely / Rasterio
* **Machine Learning:** XGBoost
* **Visualization:** Folium (interactive HTML prospectivity maps)

## Project Structure
* `src/` — Scripts for GEE data extraction, preprocessing, XGBoost modeling, and map generation
* `outputs/` — Exported interactive Folium map (`prospectivity_map.html`) and model evaluation plots
* `data/` — Instructions/links for reproducing the Sentinel-2 input datasets

## How to Run
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
