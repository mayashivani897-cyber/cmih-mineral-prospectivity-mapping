import os
import pandas as pd
import geopandas as gpd
import folium
from folium.plugins import HeatMap, MiniMap, Fullscreen, MeasureControl, Search
import branca.colormap as cm

# ---------------------------------------------------------------------------
# 1. File Paths
# ---------------------------------------------------------------------------
heatmap_csv_path = r"C:\Users\DELL\Desktop\ADP\rajasthan_prospectivity_heatmap.csv"
points_geojson_path = r"C:\Users\DELL\Desktop\ADP\rajasthan_training_points.geojson"
output_html_path = r"C:\Users\DELL\Desktop\ADP\rajasthan_interactive_prospectivity.html"

# Optional: if you have a local Rajasthan GeoJSON/Shapefile, put its path here.
# Otherwise, the script fetches an India states GeoJSON to draw the Rajasthan outline.
local_rajasthan_outline = r"C:\Users\DELL\Desktop\ADP\rajasthan_outline.geojson"
india_states_url = "https://raw.githubusercontent.com/Subhash9325/GeoJson-Data-of-Indian-States/master/Indian_States"

print("--- Loading Mineral Prospectivity Datasets ---")

if not os.path.exists(heatmap_csv_path) or not os.path.exists(points_geojson_path):
    print("[ERROR] Missing required prediction data files. Please run your 'min.py' script first.")
    raise SystemExit(1)

df_heatmap = pd.read_csv(heatmap_csv_path)
gdf_points = gpd.read_file(points_geojson_path).to_crs(epsg=4326)

# Normalize score range for colormap
score_min = float(df_heatmap["Prospectivity_Score"].min())
score_max = float(df_heatmap["Prospectivity_Score"].max())
if score_max == score_min:
    score_max = score_min + 1.0

colormap = cm.LinearColormap(
    colors=["#2c7bb6", "#abd9e9", "#ffffbf", "#fdae61", "#d7191c"],
    vmin=score_min,
    vmax=score_max,
    caption="ML Mineral Prospectivity Score (Low → High)"
)

# ---------------------------------------------------------------------------
# 2. Initialize Map Centered on India / Rajasthan
# ---------------------------------------------------------------------------
m = folium.Map(
    location=[26.5, 73.8],   # Centered on Rajasthan within India
    zoom_start=6,            # Shows India context + full Rajasthan outline
    tiles=None,
    control_scale=True
)

# Base layers
folium.TileLayer(
    tiles="CartoDB positron",
    name="Clean Light Map (India Context)",
    control=True
).add_to(m)

folium.TileLayer(
    tiles="https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
    attr="Map data: © OpenTopoMap contributors",
    name="Terrain / Topography",
    control=True
).add_to(m)

# Fixed Esri World Imagery REST URL
folium.TileLayer(
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attr="Esri World Imagery",
    name="Satellite View (Esri)",
    control=True
).add_to(m)

# ---------------------------------------------------------------------------
# 3. Draw Rajasthan Outline on the Map of India
# ---------------------------------------------------------------------------
print("Adding Rajasthan state boundary outline...")
fg_boundary = folium.FeatureGroup(name="Rajasthan State Outline", show=True)

rajasthan_loaded = False
try:
    if os.path.exists(local_rajasthan_outline):
        gdf_states = gpd.read_file(local_rajasthan_outline).to_crs(epsg=4326)
        rj_gdf = gdf_states
    else:
        gdf_states = gpd.read_file(india_states_url).to_crs(epsg=4326)
        # Match column containing state name (usually NAME_1 or st_nm)
        name_col = next(
            (c for c in ["NAME_1", "st_nm", "STATE", "state", "name"] if c in gdf_states.columns),
            None
        )
        if name_col:
            # Faint outline for all Indian states
            folium.GeoJson(
                gdf_states,
                name="India State Borders",
                style_function=lambda x: {
                    "fillColor": "#00000000",
                    "color": "#9ca3af",
                    "weight": 0.8,
                    "dashArray": "3, 3"
                }
            ).add_to(fg_boundary)
            rj_gdf = gdf_states[gdf_states[name_col].astype(str).str.contains("Rajasthan", case=False)]
        else:
            rj_gdf = gdf_states

    if not rj_gdf.empty:
        folium.GeoJson(
            rj_gdf,
            style_function=lambda x: {
                "fillColor": "#fef3c7",
                "fillOpacity": 0.12,
                "color": "#b91c1c",
                "weight": 3
            },
            tooltip="Rajasthan — Study Region (Lithium & REE Prospectivity)"
        ).add_to(fg_boundary)
        rajasthan_loaded = True
except Exception as e:
    print(f"[WARN] Could not load remote Rajasthan GeoJSON ({e}). Using bounding polygon fallback.")

if not rajasthan_loaded:
    # Approximate Rajasthan bounding box fallback if offline
    folium.Polygon(
        locations=[[23.05, 69.5], [23.05, 78.28], [30.2, 78.28], [30.2, 69.5]],
        color="#b91c1c",
        weight=2.5,
        fill=True,
        fill_color="#fef3c7",
        fill_opacity=0.1,
        tooltip="Rajasthan Approximate Bounds (Offline Fallback)"
    ).add_to(fg_boundary)

fg_boundary.add_to(m)

# ---------------------------------------------------------------------------
# 4. Scattered Prospectivity Points (Replaces narrow strip look)
# ---------------------------------------------------------------------------
print("Plotting scattered prospectivity points across Rajasthan...")
fg_scatter = folium.FeatureGroup(name="Scattered Prospectivity Grid (Points)", show=True)

# Optional downsampling if CSV has >2500 rows so the browser stays snappy
df_plot = df_heatmap if len(df_heatmap) <= 2500 else df_heatmap.sample(n=2500, random_state=42)

for _, row in df_plot.iterrows():
    lat = float(row["Y_Coord"])
    lon = float(row["X_Coord"])
    score = float(row["Prospectivity_Score"])
    color = colormap(score)

    # Scale marker radius slightly by prospectivity score
    norm = (score - score_min) / (score_max - score_min)
    radius = 3 + (norm * 5)

    popup_html = f"""
    <div style="font-family: Arial, sans-serif; font-size: 12px; min-width: 170px;">
        <b>Prospectivity Point</b><br>
        <hr style="margin:4px 0;">
        <b>Score:</b> {score:.4f}<br>
        <b>Lat:</b> {lat:.5f}<br>
        <b>Lon:</b> {lon:.5f}
    </div>
    """
    folium.CircleMarker(
        location=[lat, lon],
        radius=radius,
        color=color,
        weight=0.5,
        fill=True,
        fill_color=color,
        fill_opacity=0.72,
        tooltip=f"Score: {score:.3f}",
        popup=folium.Popup(popup_html, max_width=220)
    ).add_to(fg_scatter)

fg_scatter.add_to(m)

# ---------------------------------------------------------------------------
# 5. Optional Smooth HeatMap Overlay (toggleable off by default)
# ---------------------------------------------------------------------------
print("Compiling toggleable HeatMap overlay...")
heat_data = [
    [float(row["Y_Coord"]), float(row["X_Coord"]), float(row["Prospectivity_Score"])]
    for _, row in df_heatmap.iterrows()
]

heatmap_layer = HeatMap(
    heat_data,
    name="ML Prospectivity HeatMap (Smooth)",
    radius=18,
    blur=20,
    min_opacity=0.35,
    show=False,  # Off by default so scattered points inside Rajasthan are clear
    gradient={0.2: "blue", 0.45: "cyan", 0.65: "yellow", 0.85: "orange", 1.0: "red"}
)
heatmap_layer.add_to(m)

# ---------------------------------------------------------------------------
# 6. Ground-Truth Mineral Targets & Searchable Layer
# ---------------------------------------------------------------------------
print("Overlaying ground-truth mineral target markers...")
fg_targets = folium.FeatureGroup(name="Known Rare-Metal Targets (Searchable)", show=True)
fg_background = folium.FeatureGroup(name="Background Baseline Points", show=False)

for _, row in gdf_points.iterrows():
    if row.geometry is None or row.geometry.is_empty:
        continue
    lat = row.geometry.y
    lon = row.geometry.x

    raw_locality = row.get("locality", "Unknown Locality")
    locality = "Unknown Locality" if pd.isna(raw_locality) else str(raw_locality)

    raw_label = row.get("Target_Label", 0)
    label = 0 if pd.isna(raw_label) else int(raw_label)
    if label == 1:
        folium.Marker(
            location=[lat, lon],
            tooltip=f"🎯 {locality}",
            popup=folium.Popup(
                f"<b>🎯 TARGET: {locality}</b><br>"
                f"Rare-Metal / Lithium-REE Anomaly<br>"
                f"<small>Lat: {lat:.4f}, Lon: {lon:.4f}</small>",
                max_width=280
            ),
            icon=folium.Icon(color="red", icon="star", prefix="fa")
        ).add_to(fg_targets)
    else:
        folium.CircleMarker(
            location=[lat, lon],
            radius=3.5,
            color="#374151",
            fill=True,
            fill_color="#9ca3af",
            fill_opacity=0.65,
            tooltip=f"Background: {locality}",
            popup=f"Background Baseline Point<br>{locality}"
        ).add_to(fg_background)

fg_targets.add_to(m)
fg_background.add_to(m)

# Search bar to jump straight to a locality
Search(
    layer=fg_targets,
    geom_type="Point",
    placeholder="Search target locality...",
    collapsed=False,
    search_label="tooltip",
    position="topleft"
).add_to(m)

# ---------------------------------------------------------------------------
# 7. Interactive Controls, Legend & Floating Title
# ---------------------------------------------------------------------------
colormap.add_to(m)
Fullscreen(position="topleft").add_to(m)
MeasureControl(position="bottomleft", primary_length_unit="kilometers").add_to(m)
MiniMap(toggle_display=True, position="bottomright", zoom_level_offset=-3).add_to(m)
m.add_child(folium.LatLngPopup())  # Click anywhere to inspect exact coordinates
folium.LayerControl(collapsed=False).add_to(m)

title_html = """
<div style="
    position: fixed;
    top: 12px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 9999;
    background: rgba(17, 24, 39, 0.88);
    color: #f9fafb;
    padding: 8px 18px;
    border-radius: 8px;
    font-family: Arial, sans-serif;
    box-shadow: 0 4px 12px rgba(0,0,0,0.25);
    text-align: center;
">
    <div style="font-size: 14px; font-weight: bold;">Rajasthan Lithium & REE Prospectivity Map</div>
    <div style="font-size: 11px; color: #d1d5db;">Scattered XGBoost Predictions • Nagaur & Bhilwara Study Districts</div>
</div>
"""
m.get_root().html.add_child(folium.Element(title_html))

# ---------------------------------------------------------------------------
# 8. Save HTML
# ---------------------------------------------------------------------------
m.save(output_html_path)
print(f"\n🚀 SUCCESS! Interactive map saved to: {output_html_path}")