import geopandas as gpd
from pyproj import CRS
import math
import os
from regularize import Regularize_shapefile

# https://stackoverflow.com/questions/9186496/determining-utm-zone-to-convert-from-longitude-latitude
def get_utm_fromLatLon(lat: float, lon: float) -> int:
    """
    Determine the UTM zone number for a given latitude and longitude.
    
    Args:
        lat (float): Latitude in degrees
        lon (float): Longitude in degrees
        
    Returns:
        int: UTM zone number
        
    Raises:
        ValueError: If coordinates are invalid for UTM zone determination
    """
    #Special Cases for Norway and Svalbard
    if (lat > 55 and lat < 64 and lon > 2 and lon < 6):
        return 32
    elif (lat > 71 and lon >= 6 and lon < 9):
        return 31
    elif (lat > 71 and ((lon >= 9 and lon < 12) or (lon >= 18 and lon < 21))):
        return 33
    elif (lat > 71 and ((lon >= 21 and lon < 24) or (lon >= 30 and lon < 33))):
        return 35
    # Rest of the world
    elif (lon >= -180 and lon <= 180):
        return (math.floor((lon + 180) / 6) % 60) + 1
    else:
        raise ValueError(f'Cannot figure out UTM zone from given Lat: {lat}, Lon: {lon}.')


def project_to_utm(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """
    Project the GeoDataFrame to appropriate UTM zone based on data centroid.
    
    Args:
        gdf (gpd.GeoDataFrame): Input GeoDataFrame
        
    Returns:
        gpd.GeoDataFrame: Projected GeoDataFrame in UTM coordinates
    """
    # Ensure the CRS is projected (e.g., UTM)
    # Projected Coordinate Reference Systems (CRS), like UTM (Universal Transverse Mercator), 
    # convert geographic coordinates (latitude and longitude in degrees) into Cartesian coordinates (x, y in meters). 
    # This transformation allows for !!!accurate distance and area calculations for subsequent algorithms!!! such as accurate ray tracing.
    if not gdf.crs or not gdf.crs.is_projected:
        # Get centroid in longitude and latitude
        centroid = gdf.geometry.unary_union.centroid
        utm_zone = get_utm_fromLatLon(centroid.y, centroid.x)
        utm_crs = CRS.from_string(f"+proj=utm +zone={utm_zone} +datum=WGS84 +units=m +no_defs")
        gdf = gdf.to_crs(utm_crs)  
    return gdf 

def convert_multipolygons(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """
    Convert MultiPolygons to single Polygons by keeping the largest part.
    
    Args:
        gdf (gpd.GeoDataFrame): Input GeoDataFrame
        
    Returns:
        gpd.GeoDataFrame: GeoDataFrame with MultiPolygons converted to single Polygons
    """
    # Counter for converted MultiPolygons
    multi_count = 0
    
    # Convert MultiPolygons if exists to single Polygons after projection
    for idx, row in gdf.iterrows():
        if row.geometry.geom_type == 'MultiPolygon':
            multi_count += 1
            parts = list(row.geometry.geoms)
            # Find largest part
            largest_poly = max(parts, key=lambda p: p.area)
            gdf.at[idx, 'geometry'] = largest_poly
            # # Update area to match the new geometry
            # gdf.at[idx, 'Area'] = largest_poly.area
    
    if multi_count > 0:
        print(f"Converted {multi_count} MultiPolygons to single Polygons")
    else:
        print("No MultiPolygons found in the dataset")
    
    return gdf

def preprocess_shapefile(
    input_path: str,
    output_path: str,
    column_mapping: dict = None,
    regularize_flag: bool = False
) -> gpd.GeoDataFrame:
    """
    Preprocess a shapefile by standardizing column names, projecting to UTM, and converting MultiPolygons.
    Creates UniqueID if it doesn't exist in the original data.
    
    Args:
        input_path (str): Path to input shapefile
        output_path (str): Path to save processed shapefile
        column_mapping (dict): Dictionary mapping input column names to standard names.
            Must include mapping for 'H_mask'.
            Example: {'height': 'H_mask'}
        regularize_flag (bool): Flag to determine if geometry should be regularized
    
    Returns:
        gpd.GeoDataFrame: Processed GeoDataFrame
    
    Raises:
        ValueError: If required columns are not found in mapping
    """
    # 0. Create output directory if it doesn't exist
    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

    # 1. Regularize the geometry
    if regularize_flag:
        Regularize_shapefile(input_path, output_path, regularize_flag)
        gdf = gpd.read_file(output_path)
    else:
        gdf = gpd.read_file(input_path)

    # 2. Rename columns according to mapping if provided
    if column_mapping:
        print("\nApplying column mappings:")
        print("-" * 20)
        for original_col, new_col in column_mapping.items():
            if original_col in gdf.columns:
                print(f"Column '{original_col}' has been renamed to '{new_col}'")
            else:
                raise ValueError(f"Original column '{original_col}' not found in shapefile")
        
        gdf = gdf.rename(columns=column_mapping)
        print("-" * 20)
        # print(f"Final columns after mapping: {', '.join(gdf.columns)}\n")

    # 3. Project to UTM
    print("Projecting to appropriate UTM zone, from latitude and longitude to meters") 
    gdf = project_to_utm(gdf)
    
    # 4. Convert MultiPolygons to single Polygons
    gdf = convert_multipolygons(gdf)

    # 5. Create UniqueID and Area if they don't exist
    if 'Area' not in gdf.columns: # Need for CpCalc density calculation in cp_shp.py's calculate_surroundings()
        gdf['Area'] = gdf.geometry.area  # Area will be in square meters since we're already projected to UTM
        print(f"Created Area attribute for {len(gdf)} geometries (in square meters)")

        # Remove features with negative or zero area
        invalid_areas = gdf[gdf['Area'] <= 0]
        if not invalid_areas.empty:
            print(f"Removing {len(invalid_areas)} features with invalid (negative or zero) areas:")
            gdf = gdf[gdf['Area'] > 0]
            print(f"Remaining features after removal: {len(gdf)}")
    else:
        print("!!!Warning: Area column already exists in the shapefile, make sure it's in square meters")

    if 'UniqueID' not in gdf.columns:
        gdf['UniqueID'] = [i for i, _ in enumerate(gdf.geometry, start=1)]
        print(f"Created sequential UniqueID for {len(gdf)} geometries")
    else:
        print("!!!Warning: UniqueID column already exists in the shapefile, make sure it follows the sequential order") 
    
    # 6. Save processed shapefile
    if output_path:
        gdf.to_file(output_path)
        print(f"Saved processed shapefile to: {output_path}")
    
    return gdf

if __name__ == "__main__":
    # Example usage
    input_shapefile = "Buildings_v5_UTM_HeightM.shp"
    processed_shapefile = "processed/Building.shp"
    
    # Example column mapping
    mapping = {
        'Height_m': 'H_mask', # Original column 'yy' will be renamed to 'H_mask' in meters
        'BldType': 'class' # class should be in format like 1,RESIDENTIAL (number, type)
    }
    
    # Process the shapefile
    processed_gdf = preprocess_shapefile(
        input_path=input_shapefile,
        output_path=processed_shapefile,
        column_mapping=mapping,
        regularize_flag=True
    )