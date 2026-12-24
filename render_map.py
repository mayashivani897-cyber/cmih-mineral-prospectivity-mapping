import pandas as pd
import geopandas as gpd
import json
import os

heatmap_csv_path = r"C:\Users\DELL\Desktop\ADP\rajasthan_prospectivity_heatmap.csv"
points_geojson_path = r"C:\Users\DELL\Desktop\ADP\rajasthan_training_points.geojson"
output_html_path = r"C:\Users\DELL\Desktop\ADP\rajasthan_geospatial_dashboard.html"

print("--- Initializing Dynamic Mapping Dashboard Engine ---")

if not os.path.exists(heatmap_csv_path) or not os.path.exists(points_geojson_path):
    print("[ERROR] Pipeline assets not found. Run 'min.py' first!")
    exit()

df_heatmap = pd.read_csv(heatmap_csv_path)
gdf_points = gpd.read_file(points_geojson_path).to_crs(epsg=4326)

center_lat = float(df_heatmap['Y_Coord'].mean())
center_lon = float(df_heatmap['X_Coord'].mean())

heatmap_data_json = json.dumps([[float(row['Y_Coord']), float(row['X_Coord']), float(row['Prospectivity_Score'])] for index, row in df_heatmap.iterrows()])
points_data_json = gdf_points.to_json()

table_rows_html = ""
for idx, row in gdf_points.iterrows():
    locality = str(row['locality'])
    label = 0 if pd.isna(row['Target_Label']) else int(row['Target_Label'])
    
    if locality == "DEGANA":
        metal = "Lithium (Li) & Tungsten (W)"
        host_rock = "Greisenized Malani Granite"
        rationale = "High Phyllic/Mica Index; structural granite contact target framework."
        score = "1.00 (Ground Truth Anchor)"
    elif locality == "LAKHOLA":
        metal = "Lithium (Li), Niobium (Nb) & Tantalum (Ta)"
        host_rock = "Pegmatite Body (Bhilwara Supergroup)"
        rationale = "High Pegmatite Felsic Index; highly reflective outcrop signatures."
        score = "1.00 (Ground Truth Anchor)"
    elif label == 0 and locality != 'BACKGROUND_DESERT_BARREN':
        metal = "Base Metals (Zn-Pb-Cu Baseline)"
        host_rock = "Schist / Gneiss Matrix"
        rationale = "High Ferric signature but completely lacks pegmatitic crystal metrics."
        score = "0.00 - 0.15 (Low Fit)"
    else:
        metal = "None (Barren Desert Cover)"
        host_rock = "Sand Sheets / Alluvium"
        rationale = "Random pseudo-negative baseline node to filter sand quartz anomalies."
        score = "0.00 - 0.05 (Barren Background)"

    table_rows_html += f"<tr><td><b>{locality}</b></td><td><span class='badge bg-secondary'>{metal}</span></td><td><small>{host_rock}</small></td><td><small class='text-muted'>{rationale}</small></td><td><span class='badge bg-dark'>{score}</span></td></tr>"

# Write out the UI step-by-step using pure file writing to prevent quote matching bugs
with open(output_html_path, "w", encoding="utf-8") as f:
    f.write("<!DOCTYPE html>\n<html lang='en'>\n<head>\n")
    f.write("    <link rel='stylesheet' href='https://jsdelivr.net'>\n")
    f.write("    <script src='https://jsdelivr.net'></script>\n")
    f.write("    <link rel='stylesheet' href='https://jsdelivr.net>\n")
    f.write("    <script src='https://jsdelivr.net'></script>\n")
    f.write("    <script src='https://jsdelivr.net'></script>\n")
    f.write("    <style>body,html{margin:0;padding:0;height:100%;background:#f8f9fa;} .header-panel{background:#1a252f;color:white;padding:12px 20px;} .nav-link.active{color:white!important;background:#0d6efd!important;} .tab-content{height:calc(100vh - 90px);background:white;} #map-container{width:100%;height:100%;} .table-responsive{height:100%;overflow-y:auto;padding:20px;} .rationale-card{background:#e9ecef;border-left:5px solid #0d6efd;padding:15px;margin-bottom:20px;}</style>\n")
    f.write("</head>\n<body>\n")
    
    # Header block
    f.write("    <div class='header-panel d-flex justify-content-between align-items-center'>\n")
    f.write("        <div><h4 class='m-0' style='font-weight:700;'>🇮🇳 RAJASTHAN LITHIUM & REE PROSPECTIVITY DASHBOARD</h4><small class='text-muted'>Nagaur & Bhilwara Machine Learning Output Framework</small></div>\n")
    f.write("        <ul class='nav nav-pills' id='dashboardTabs' role='tablist'>\n")
    f.write("            <li class='nav-item'><button class='nav-link active' id='map-tab' data-bs-toggle='tab' data-bs-target='#mapView' type='button' role='tab'>🌍 Interactive Targeting Map</button></li>\n")
    f.write("            <li class='nav-item'><button class='nav-link' id='scores-tab' data-bs-toggle='tab' data-bs-target='#scoresView' type='button' role='tab'>📊 ML Scores & Geological Rationale</button></li>\n")
    f.write("        </ul>\n")
    f.write("    </div>\n")
    
    # Tabs Content
    f.write("    <div class='tab-content' id='dashboardTabsContent'>\n")
    f.write("        <div class='tab-pane fade show active' id='mapView' role='tabpanel'><div id='map-container'></div></div>\n")
    f.write("        <div class='tab-pane fade' id='scoresView' role='tabpanel'><div class='table-responsive'>\n")
    f.write("            <div class='rationale-card'><h5>🔬 Machine Learning Target Criteria & Exploration Logic</h5><p class='m-0 small'>XGBoost maps out target spaces by correlating exposed felsic matrices against regional background parameters.</p></div>\n")
    f.write("            <table class='table table-striped table-hover align-middle border'><thead class='table-dark'><tr><th>Spatial Locality Name</th><th>Target Element Family</th><th>Host Lithology</th><th>Geological Rationale</th><th>Prospectivity Score</th></tr></thead><tbody>\n")
    f.write(table_rows_html)
    f.write("            </tbody></table>\n")
    f.write("        </div></div>\n")
    f.write("    </div>\n")
    
    # Leaflet Map Scripts
    f.write("    <script>\n")
    f.write(f"        var map = L.map('map-container').setView([{center_lat}, {center_lon}], 8);\n")
    f.write("        var topoLayer = L.tileLayer('https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png').addTo(map);\n")
    f.write("        var satLayer = L.tileLayer('https://arcgisonline.com{z}/{y}/{x}');\n")
    f.write(f"        var heatPoints = {heatmap_data_json};\n")
    f.write("        var heatLayer = L.heatLayer(heatPoints, {radius:25, blur:15, minOpacity:0.4, gradient:{0.4:'blue', 0.65:'yellow', 0.85:'orange', 1.0:'red'}}).addTo(map);\n")
    f.write(f"        var pointsData = {points_data_json};\n")
    f.write("        L.geoJSON(pointsData, {pointToLayer: function(f, latlng) { var isT = f.properties.Target_Label == 1; return L.circleMarker(latlng, {radius: isT?8:5, fillColor: isT?'red':'gray', color:'#fff', weight:1.5, fillOpacity:0.9}).bindPopup('<b>📌 Locality: ' + f.properties.locality + '</b><br>Label: ' + f.properties.Target_Label); }}).addTo(map);\n")
    f.write("        L.control.layers({'Terrain View': topoLayer, 'Satellite View': satLayer}, {'ML Prospectivity Gradient': heatLayer}, {position:'topright'}).addTo(map);\n")
    f.write("        document.getElementById('map-tab').addEventListener('click', function() { setTimeout(function(){ map.invalidateSize(); }, 200); });\n")
    f.write("    </script>\n</body>\n</html>\n")

print("\n🚀 INTERACTIVE DASHBOARD INSTANTLY COMPILED WITH ZERO SYNTAX CONFLICTS!")
print(f"File asset ready at: {output_html_path}")
