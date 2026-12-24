import geopandas as gpd
import pandas as pd
import numpy as np
import shapely

# 1. Parse Nagaur Data
nagaur_data = {
    "type": "FeatureCollection",
    "features": [
        { "type": "Feature", "properties": { "gid": 50, "locality": "DEGANA", "mineral_or": "WO3", "hostrock": "GRANITE INTRUDING PHYLLITE" }, "geometry": { "type": "Point", "coordinates": [ 74.316666671, 26.900000006 ] } }
    ]
}
nagaur_gdf = gpd.GeoDataFrame.from_features(nagaur_data["features"], crs="EPSG:4326").to_crs(epsg=32643)
# Target rare-metals / lithium-associated system
nagaur_gdf['Target_Label'] = 1 

# 2. Parse Bhilwara Data
bhilwara_features = [
    { "type": "Feature", "properties": { "gid": 41, "locality": "LAKHOLA", "mineral_or": "Nb-Ta(Columbite-Tantalite)", "hostrock": "PEGMATITE" }, "geometry": { "type": "Point", "coordinates": [ 74.299999994, 25.166666662 ] } },
    { "type": "Feature", "properties": { "gid": 193, "locality": "DEDWAS(SOUTH)", "mineral_or": "Zn-Pb", "hostrock": "GNEISS,SCHIST" }, "geometry": { "type": "Point", "coordinates": [ 74.566666665, 25.349999998 ] } },
    { "type": "Feature", "properties": { "gid": 196, "locality": "TIRANGA", "mineral_or": "Pb-Zn", "hostrock": "SCHIST AND AMPHIBOLITE" }, "geometry": { "type": "Point", "coordinates": [ 74.533333336, 25.316666669 ] } },
    { "type": "Feature", "properties": { "gid": 197, "locality": "SAMODI", "mineral_or": "Pb-Zn", "hostrock": "Qtz.-Bio.SCHIST" }, "geometry": { "type": "Point", "coordinates": [ 74.550000001, 25.349999998 ] } },
    { "type": "Feature", "properties": { "gid": 198, "locality": "GADARIAKHERA", "mineral_or": "Cu(Pb-Zn)", "hostrock": "GAR-MICA SCHIST" }, "geometry": { "type": "Point", "coordinates": [ 74.466666665, 25.233333333 ] } },
    { "type": "Feature", "properties": { "gid": 199, "locality": "GURLA", "mineral_or": "Cu", "hostrock": "SCHIST,QUARTZITE" }, "geometry": { "type": "Point", "coordinates": [ 74.48333333, 25.249999998 ] } },
    { "type": "Feature", "properties": { "gid": 200, "locality": "PUR-DARIBA", "mineral_or": "Cu", "hostrock": "SCHIST" }, "geometry": { "type": "Point", "coordinates": [ 74.516666671, 25.333333333 ] } },
    { "type": "Feature", "properties": { "gid": 405, "locality": "SATDHUDIA", "mineral_or": "Cu", "hostrock": "SCHIST AND CALC SILICATE" }, "geometry": { "type": "Point", "coordinates": [ 74.316666671, 25.233333333 ] } },
    { "type": "Feature", "properties": { "gid": 417, "locality": "RAMPURA-AGUCHA", "mineral_or": "Zn-Pb-Cu", "hostrock": "GNEISS,SCHIST" }, "geometry": { "type": "Point", "coordinates": [ 74.733333336, 25.833333334 ] } }
]
bhilwara_gdf = gpd.GeoDataFrame.from_features(bhilwara_features, crs="EPSG:4326").to_crs(epsg=32643)

# Flag Lakhola (Nb-Ta Pegmatite) as Target=1, base metals as Target=0 to act as geological contrast
bhilwara_gdf['Target_Label'] = bhilwara_gdf['mineral_or'].apply(lambda x: 1 if 'Nb-Ta' in x else 0)

# 3. Combine positive vectors
all_deposits = pd.concat([nagaur_gdf, bhilwara_gdf], ignore_index=True)

# 4. Generate Regional Pseudo-Negatives (Background Barren Space)
# We sample random background locations away from these clusters to round out the dataset
total_bounds = all_deposits.total_bounds # [minx, miny, maxx, maxy]
buffer_zones = all_deposits.geometry.buffer(5000).unary_union # 5 km buffer around known locations

pseudo_negatives = []
while len(pseudo_negatives) < 40:
    rand_pt = shapely.geometry.Point(
        np.random.uniform(total_bounds[0], total_bounds[2]),
        np.random.uniform(total_bounds[1], total_bounds[3])
    )
    if not buffer_zones.contains(rand_pt):
        pseudo_negatives.append(rand_pt)

neg_gdf = gpd.GeoDataFrame(geometry=pseudo_negatives, crs="EPSG:32643")
neg_gdf['Target_Label'] = 0
neg_gdf['locality'] = 'BACKGROUND_DESERT_BARREN'

# Final combined training array points
final_points_gdf = pd.concat([all_deposits[['locality', 'geometry', 'Target_Label']], neg_gdf], ignore_index=True)
print(f"Matrix built with {len(final_points_gdf)} locations across Nagaur and Bhilwara.")
# 5. Export to disk for visualization and modeling
# Save as CSV with X and Y coordinate columns
final_points_gdf['X_Coord'] = final_points_gdf.geometry.x
final_points_gdf['Y_Coord'] = final_points_gdf.geometry.y

# Export clean files
final_points_gdf.drop(columns='geometry').to_csv("rajasthan_training_points.csv", index=False)
final_points_gdf.to_file("rajasthan_training_points.geojson", driver="GeoJSON")

print("Successfully saved 'rajasthan_training_points.csv' and 'rajasthan_training_points.geojson' to your folder!")
# =====================================================================
# =====================================================================
# 6. EARTH ENGINE FEATURE EXTRACTION BLOCK (UPDATED WITH PROJECT ID)
# =====================================================================
import ee

print("\n--- Connecting to Google Earth Engine ---")
try:
    # Explicitly using your registered Google Cloud Project ID
    ee.Initialize(project='phonic-monolith-471008-k1')
    print("🚀 Successfully initialized Earth Engine under Project: phonic-monolith-471008-k1")
except Exception as e:
    print(f"\n[ERROR] Earth Engine could not initialize: {str(e)}")
    exit()

# Convert our UTM points back to WGS84 (Lat/Lon) so Google Earth Engine understands them
gdf_wgs84 = final_points_gdf.to_crs(epsg=4326)

print("Building cloud-free summer image composite over Rajasthan...")
aoi = ee.Geometry.MultiPoint(list(zip(gdf_wgs84.geometry.x, gdf_wgs84.geometry.y)))

# Filter for dry-season pre-monsoon imagery to capture maximum exposed rock/pegmatites
s2_collection = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
                 .filterBounds(aoi)
                 .filterDate('2025-03-01', '2025-06-30')  
                 .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 10)))

s2_image = s2_collection.median()

# Engineer Mineral Prospectivity Indices
pegmatite_idx = s2_image.expression('(B11 + B3) / (B8A + B2)', {
    'B11': s2_image.select('B11'), 'B3': s2_image.select('B3'),
    'B8A': s2_image.select('B8A'), 'B2': s2_image.select('B2')
}).rename('Pegmatite_Index')

phyllic_idx = s2_image.expression('B11 / B8A', {
    'B11': s2_image.select('B11'), 'B8A': s2_image.select('B8A')
}).rename('Phyllic_Index')

argillic_idx = s2_image.expression('B11 / B12', {
    'B11': s2_image.select('B11'), 'B12': s2_image.select('B12')
}).rename('Argillic_Index')

master_features_image = s2_image.select(['B2', 'B3', 'B4', 'B8', 'B11', 'B12']).addBands([pegmatite_idx, phyllic_idx, argillic_idx])

print("Extracting spectral values at your 50 spatial locations...")
extracted_records = []

for idx, row in gdf_wgs84.iterrows():
    point = ee.Geometry.Point([row.geometry.x, row.geometry.y])
    sample = master_features_image.sample(point, 10).first().getInfo()
    
    if sample and 'properties' in sample:
        props = sample['properties']
        props['locality'] = row['locality']
        props['Target_Label'] = row['Target_Label']
        props['X_Coord'] = row['X_Coord']
        props['Y_Coord'] = row['Y_Coord']
        extracted_records.append(props)

# Convert to final machine learning feature matrix
ml_matrix_df = pd.DataFrame(extracted_records)
ml_matrix_df.fillna(ml_matrix_df.median(numeric_only=True), inplace=True)

# Save the final matrix out to your workspace folder
output_path = r"C:\Users\DELL\Desktop\ADP\rajasthan_ml_feature_matrix.csv"
ml_matrix_df.to_csv(output_path, index=False)

print(f"\n🚀 SUCCESS! Final ML dataset created with features.")
print(f"File saved to: {output_path}")
# =====================================================================
# 7. MACHINE LEARNING & PROSPECTIVITY HEATMAP BLOCK (APPENDED)
# =====================================================================
import xgboost as xgb
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import roc_auc_score
import os

print("\n--- Training Machine Learning Model (XGBoost) ---")

# 1. Prepare Features and Targets
# List the spectral bands and indices extracted from Sentinel-2
feature_columns = ['B2', 'B3', 'B4', 'B8', 'B11', 'B12', 'Pegmatite_Index', 'Phyllic_Index', 'Argillic_Index']

# Drop row records missing core spectral values if any exist
ml_matrix_df.dropna(subset=feature_columns, inplace=True)

X = ml_matrix_df[feature_columns].values
y = ml_matrix_df['Target_Label'].values

if len(np.unique(y)) < 2:
    print("[ERROR] Imbalanced data setup. Ensure both target points (1) and background points (0) are present.")
    exit()

# 2. Stratified Cross-Validation to evaluate model health
cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
cv_scores = []

for train_idx, val_idx in cv.split(X, y):
    X_tr, X_va = X[train_idx], X[val_idx]
    y_tr, y_va = y[train_idx], y[val_idx]
    
    # Scale positive weights because lithium deposits are rarer than background desert pixels
    ratio = float(np.sum(y_tr == 0)) / np.sum(y_tr == 1)
    
    fold_model = xgb.XGBClassifier(
        n_estimators=150,
        max_depth=4,
        learning_rate=0.05,
        scale_pos_weight=ratio,
        subsample=0.8,
        eval_metric='logloss'
    )
    fold_model.fit(X_tr, y_tr)
    preds = fold_model.predict_proba(X_va)[:, 1]
    cv_scores.append(roc_auc_score(y_va, preds))

print(f"🎯 Model Cross-Validation ROC-AUC Score: {np.mean(cv_scores):.2f} (Target: >0.80)")

# 3. Train final model on complete dataset
final_ratio = float(np.sum(y == 0)) / np.sum(y == 1)
final_model = xgb.XGBClassifier(
    n_estimators=200,
    max_depth=4,
    learning_rate=0.05,
    scale_pos_weight=final_ratio,
    subsample=0.8,
    eval_metric='logloss'
)
final_model.fit(X, y)

# 4. Generate Regional Heatmap Grid via Earth Engine
print("\nGenerating regional prospectivity map layers...")
# Construct a dense grid of coordinates encompassing our district study limits
bbox = gdf_wgs84.total_bounds # [minx, miny, maxx, maxy]
x_coords = np.linspace(bbox[0], bbox[2], 100) # 100x100 spatial verification matrix
y_coords = np.linspace(bbox[1], bbox[3], 100)

grid_points = []
for x in x_coords:
    for y in y_coords:
        grid_points.append(ee.Geometry.Point([x, y]))

# Batch-extract features for grid to create map image array
print("Sampling predictive imagery grid parameters in the cloud...")
grid_records = []
# Grouping into batches to respect Earth Engine limits
for i in range(0, len(grid_points), 500):
    batch = grid_points[i:i+500]
    fc = ee.FeatureCollection(batch)
    # Extract median spectral attributes over grid points
    samples = master_features_image.sampleRegions(collection=fc, scale=30, geometries=True).getInfo()
    
    for feature in samples['features']:
        props = feature['properties']
        coords = feature['geometry']['coordinates']
        props['X_Coord'] = coords[0]
        props['Y_Coord'] = coords[1]
        grid_records.append(props)

grid_df = pd.DataFrame(grid_records)
grid_df.dropna(subset=feature_columns, inplace=True)

# Run prediction across every pixel in the regional grid
grid_features = grid_df[feature_columns].values
grid_df['Prospectivity_Score'] = final_model.predict_proba(grid_features)[:, 1]

# Save prospectivity prediction coordinate layer out to hard drive
heatmap_csv_path = r"C:\Users\DELL\Desktop\ADP\rajasthan_prospectivity_heatmap.csv"
grid_df[['X_Coord', 'Y_Coord', 'Prospectivity_Score']].to_csv(heatmap_csv_path, index=False)

print(f"\n🎉 PROJECT COMPLETE!")
print(f"Final targeting heatmap values saved to: {heatmap_csv_path}")
print("You can import this CSV into QGIS to visualize your prospective Lithium/REE mineral fairways!")
