import geopandas as gpd
import numpy as np
import pandas as pd
import math
from windward import calculate_cp_windward
from leeward import calculate_cp_leeward

def calculate_distance(pt1, pt2):
    """
    Calculate the 2D Euclidean distance between two points using their UTM coordinates.
    
    Args:
    pt1, pt2: Tuples of coordinates in (x, y) order in UTM projection (meters)
    
    Returns:
    Distance in meters.
    """
    x1, y1 = pt1
    x2, y2 = pt2
    
    # Calculate Euclidean distance
    return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)

def calculate_geometry(coords, height):
    """
    Calculate the length and width of a rectangular building from its coordinates.
    
    Args:
    coords: List of coordinate tuples in UTM projection (meters)
           Assumes input is from a shapefile where the first point is repeated at the end.
    height: Height of the building.
    
    Returns:
    length, width, height of the building footprint, and the coordinates of the four facades.
    
    Assumptions:
    - The input coordinates form a rectangle (but may be rotated).
    - The coordinates are provided in a clockwise or counterclockwise order.
    - The first coordinate is repeated at the end (closed polygon from shapefile).
    - Length is defined as the dimension more parallel to the horizon.
    - Width is defined as the dimension more perpendicular to the horizon.
    - Facades are returned in the order: width, length, width, length, starting from top-right corner clockwise.
    """
    # Remove the last coordinate if it's the same as the first (closed polygon)
    if coords[0] == coords[-1]:
        coords = coords[:-1]
    
    # Ensure we have exactly 4 unique coordinates for a rectangle
    if len(coords) != 4:
        raise ValueError(f"Input must contain exactly 4 unique coordinates for a rectangle. Got {len(coords)}.")
    
    # Calculate the gradients and lengths of all sides
    sides = []
    for i in range(4):
        j = (i + 1) % 4  # Index of the next point, wrapping around to 0 for the last point
        dx = coords[j][0] - coords[i][0]
        dy = coords[j][1] - coords[i][1]
        gradient = abs(dy / dx) if dx != 0 else float('inf')
        distance = calculate_distance(coords[i], coords[j])
        sides.append((gradient, distance, (coords[i], coords[j])))
    
    # Sort sides by gradient, so that more horizontal sides (smaller gradients) come first
    sides.sort(key=lambda x: x[0])
    
    # The two sides with the smallest gradients are more horizontal (length)
    # The other two sides are more vertical (width)
    length_sides = sides[:2]
    width_sides = sides[2:]
    
    # Calculate length and width
    length = sum(side[1] for side in length_sides) / 2
    width = sum(side[1] for side in width_sides) / 2
    
   # Find the rightmost x-coordinate
    max_x = max(c[0] for c in coords)
    
    # Get all points that share this maximum x-coordinate (usually 1 for tilted, 2 for non-tilted)
    rightmost_points = [c for c in coords if abs(c[0] - max_x) < 1e-10]  # Using small epsilon for float comparison
    
    # If we have multiple rightmost points, take the one with highest latitude, happens for non-tilted buildings
    # If we have only one rightmost point, that's our top-right, happens for tilted buildings
    top_right = max(rightmost_points, key=lambda c: c[1])
    
    # Create facades starting from top-right and moving clockwise
    reordered_facades = []
    current_point = top_right
    for _ in range(4):
        for side in sides:
            if side[2][0] == current_point:
                reordered_facades.append(side[2])
                current_point = side[2][1]
                break
    
    # Ensure the order is width, length, width, length, !!!!!starting from the top-right corner and moving clockwise.!!!!!
    if reordered_facades[0] in length_sides:
        reordered_facades = reordered_facades[1:] + [reordered_facades[0]]
    
    return length, width, height, reordered_facades

def calculate_cp_from_shapefile(shapefile_path, radius, terrain_roughness, wind_angle, calculation_points, num_strips, relative_heights):
    """
    Calculate Cp values for all buildings in a shapefile and all calculation points for a specific wind angle.
    
    Args:
    shapefile_path: Path to the input shapefile
    radius: Radius for surrounding area calculation (in meters)
    terrain_roughness: Terrain roughness coefficient (α)
    wind_angle: Wind angle (degrees, 0-360)
    calculation_points: List of tuples (zh, xl) for Cp calculation
    num_strips: Number of vertical strips to divide each facade
    relative_heights: List of relative heights for Cp calculation
    """
    # Read the shapefile
    gdf = gpd.read_file(shapefile_path)
    # print(f"Loaded {len(gdf)} buildings from shapefile.")

    # Calculate building dimensions
    def calculate_building_dimensions(row):
        coords = list(row.geometry.exterior.coords)
        length, width, height, facades = calculate_geometry(coords, row['H_mask'])
        return pd.Series({'building_length': length, 'building_width': width, 'facades': facades})

    gdf[['building_length', 'building_width', 'facades']] = gdf.apply(calculate_building_dimensions, axis=1)
    # print("Calculated building dimensions.")

    # Calculate surrounding density and height
    def calculate_surroundings(geometry, gdf, radius):        
        circle_area = math.pi * radius * radius
        buffer = geometry.centroid.buffer(radius)
        nearby = gdf[gdf.geometry.intersects(buffer)]
        building_area = nearby['Area'].sum()
        density = building_area / circle_area
        density = building_area / circle_area
        # Calculate average height of nearby buildings, including the current building
        avg_height = nearby['H_mask'].mean()
        # Get the list of unique IDs for nearby buildings
        nearby_ids = nearby['UniqueID'].tolist()

        return density, avg_height, nearby_ids

    # In the main function, we need to pass gdf to calculate_surroundings
    gdf[['surrounding_density', 'surrounding_height', 'nearby_building_ids']] = gdf.apply(
        lambda row: calculate_surroundings(row.geometry, gdf, radius), 
        axis=1, result_type='expand'
    )
    print("Calculated surrounding density, height, and nearby building IDs.")

    def calculate_facade_angles(facades, wind_angle):
        """
        Calculate facade angles and incident angles between wind direction and building facades.
        
        Args:
        facades: List of facade coordinates [(x1, y1), (x2, y2)].
        wind_angle: Wind direction angle in degrees (0-360, where 0/360=N, 90=E, 180=S, 270=W).
        
        Returns:
        List of tuples (facade_angle, incident_angle) for each facade.
        """
        
        # Step 1: Calculate the building's orientation using the first facade. 
        first_facade_dx = facades[0][1][0] - facades[0][0][0]
        first_facade_dy = facades[0][1][1] - facades[0][0][1]

        # Calculate the building's orientation angle in degrees
        building_orientation = math.degrees(math.atan(first_facade_dx/first_facade_dy))
        
        # Step 2: Calculate facade angles and incident angles for each facade.
        results = []
        for i, facade in enumerate(facades):
            # Calculate the direction vector (dx, dy) for the current facade.
            dx = facade[1][0] - facade[0][0]
            dy = facade[1][1] - facade[0][1]
            
            # Calculate the facade angle relative to the building's local coordinate system.
            facade_angle = (np.degrees(np.arctan2(-dy, dx)) + 360) % 360
            
            # Adjust facade angle based on the building's orientation.
            adjusted_facade_angle = (facade_angle - building_orientation + 360) % 360
            
            # Calculate the incident angle between the wind direction and the adjusted facade angle.
            incident_angle = abs(adjusted_facade_angle - wind_angle)
            if incident_angle > 180:
                incident_angle = 360 - incident_angle # Adjust to be within 0-180 degrees
            
            # Append the results for this facade.
            results.append((adjusted_facade_angle, incident_angle))
        
        return results

    gdf['facade_angles'] = gdf['facades'].apply(lambda x: calculate_facade_angles(x, wind_angle))

    def calculate_cp(row):
        cp_values = []
        # tolerance = 1e-6  # Small tolerance to account for floating-point precision
        for facade_angle, incident_angle in row['facade_angles']:
            try:
                if 0 <= incident_angle < 90:  # less than 90 for windward, check calculate_cf_anw in windward.py
                    cp = calculate_cp_windward(
                        row['H_mask'], row['building_width'], row['building_length'],
                        row['surrounding_height'], row['surrounding_density'],
                        terrain_roughness, incident_angle,
                        calculation_points
                    )
                elif 90 <= incident_angle <= 180:  # greater than or equal to 90 for leeward, check calculate_cf_anw in leeward.py
                    cp = calculate_cp_leeward(
                        row['H_mask'], row['building_width'], row['building_length'],
                        row['surrounding_height'], row['surrounding_density'],
                        terrain_roughness, incident_angle,
                        calculation_points
                    )
                else:
                    raise ValueError(f"Invalid incident angle: {incident_angle}")
                cp_values.append(cp)
            except ValueError as e:
                print(f"Error calculating Cp for building {row['UniqueID']}, incident angle {incident_angle}: {str(e)}")
                cp_values.append({point: np.nan for point in calculation_points})
        return cp_values

    gdf['Cp_values'] = gdf.apply(calculate_cp, axis=1)

    # Prepare data for CSV output
    output_data = []
    for index, row in gdf.iterrows():
        for facade_index, (facade, (facade_angle, incident_angle), cp_values) in enumerate(zip(row['facades'], row['facade_angles'], row['Cp_values'])):

            # Calculate facade length
            facade_length = calculate_distance(facade[0], facade[1])
            
            # Determine perpendicular length
            if facade_index % 2 == 0:  # Even indices (0, 2) correspond to width facades
                perpendicular_length = row['building_length']
            else:  # Odd indices (1, 3) correspond to length facades
                perpendicular_length = row['building_width']

            # calculate grid geomery
            gird_length = facade_length / num_strips
            grid_height = row['H_mask'] / len(relative_heights)
            grid_area = gird_length * grid_height

            # Extract class information
            class_parts = row['class'].split(',')
            class_numeric = int(class_parts[0])
            class_name = ','.join(class_parts[1:]).strip()

            for point, cp_value in cp_values.items():
                output_data.append({
                    'UniqueID': row['UniqueID'],
                    'Class Numeric': class_numeric,
                    'Class Name': class_name,
                    'Facade': facade_index,
                    'Facade Start': facade[0],
                    'Facade End': facade[1],
                    'Building Height': row['H_mask'],
                    'Building Width': row['building_width'],
                    'Building Length': row['building_length'],
                    'Facade Length': facade_length,
                    'Perpendicular Length': perpendicular_length,
                    'Building Footprint Area': row['Area'],
                    'Surrounding Density': row['surrounding_density'],
                    'Surrounding Height': row['surrounding_height'],
                    'Nearby Building IDs': [int(id) for id in row['nearby_building_ids']],
                    'Global Facade Angle': facade_angle,
                    'Incident Angle': incident_angle,
                    'Windward/Leeward': 'Windward' if incident_angle < 90 else 'Leeward',
                    'Terrain Roughness': terrain_roughness,
                    'Wind Angle': wind_angle,
                    'Calculation Point zh': round(point[0], 3),
                    'Calculation Point xl': round(point[1], 3),
                    'Cp Value': cp_value,
                    'Segment Length': gird_length,
                    'Segment Height': grid_height,
                    'Grid Area': grid_area
                })

    # Create DataFrame and save to CSV
    output_df = pd.DataFrame(output_data)
    return output_df

def calculate_points(num_strips, relative_heights):
    calculation_points = []
    # Calculate relative x coordinates for each strip
    # This creates a list of relative x-coordinates for the center of each strip.
    # Example: If num_strips = 4, this will produce [0.125, 0.375, 0.625, 0.875].
    relative_x_coords = [(i + 0.5) / num_strips for i in range(num_strips)]
    for rel_x in relative_x_coords:
        for rel_height in relative_heights:
            calculation_points.append((rel_height, rel_x))
    return calculation_points

# Example usage
if __name__ == "__main__":
    # Define input parameters
    shapefile_path = "preprocessed_shp.shp"
    radius = 100  # meters
    terrain_roughness = 0.26  # Suburban area
    wind_angle = 45  # degrees, N=0 or 360,E=90,S=180,W=270 based on energuplus, for one wind direction
    num_strips = 4  # Number of vertical strips to divide each facade
    relative_heights = [0.167, 0.5, 0.833]  # Relative heights for Cp calculation
    calculation_points = calculate_points(num_strips, relative_heights)

    # Run the main function
    # Calculate Cp values for all buildings in a shapefile and all calculation points for a specific wind angle.
    calculate_cp_from_shapefile(shapefile_path, radius, terrain_roughness, wind_angle, calculation_points, num_strips, relative_heights)