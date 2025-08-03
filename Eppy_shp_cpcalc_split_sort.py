import os
import geopandas as gpd
from eppy.modeleditor import IDF
import pandas as pd
from geopy import distance
import numpy as np
from cp_shp import calculate_cp_from_shapefile, calculate_geometry, calculate_points
from EP_model import create_constructions, create_minimal_model, add_airflow_network, generate_obj_file, create_and_simulate_building_model
from tqdm import tqdm

def calculate_geometric_parameters(length, width, height, perimeter_depth):
    """
    Calculate various geometric parameters of the shoebox model.
    
    Args:
    length, width, height: Dimensions of the shoebox model in meters.
    perimeter_depth: Depth of the perimeter area in meters (default is 3m).
    
    Returns:
    Dictionary of geometric parameters and ratios.
    """
    floor_area = length * width
    facade_area = 2 * (length + width) * height
    roof_area = floor_area
    volume = floor_area * height
    
    # Calculate core and perimeter areas
    core_length = max(0, length - 2 * perimeter_depth)
    core_width = max(0, width - 2 * perimeter_depth)
    core_area = core_length * core_width
    perimeter_area = floor_area - core_area
    
    # Calculate ratios
    facade_to_floor_ratio = facade_area / floor_area if floor_area > 0 else 0
    roof_to_floor_ratio = roof_area / floor_area if floor_area > 0 else 1  # Will always be 1 for a shoebox
    core_to_perimeter_ratio = core_area / perimeter_area if perimeter_area > 0 else 0
    
    return {
        "floor_area": floor_area,
        "facade_area": facade_area,
        "roof_area": roof_area,
        "volume": volume,
        "length": length,
        "width": width,
        "height": height,
        "core_area": core_area,
        "perimeter_area": perimeter_area,
        "facade_to_floor_ratio": facade_to_floor_ratio,
        "roof_to_floor_ratio": roof_to_floor_ratio,
        "core_to_perimeter_ratio": core_to_perimeter_ratio
    }

def process_building(building, epw_path, energyplus_path, output_base_path, perimeter_depth, wind_angles, num_strips, cp_values, run_simulation):
    # Extract building properties
    building_geometry = building.geometry
    height = float(building['H_mask'])
    unique_id = building['UniqueID']
    
    # Get coordinates and calculate shoebox dimensions
    coords = list(building_geometry.exterior.coords)
    length, width, height, facades = calculate_geometry(coords, height)
    
    # print(f"Building {unique_id} dimensions: Length={length:.2f}m, Width={width:.2f}m, Height={height:.2f}m")

    # Create output directory for this building
    output_directory = os.path.join(output_base_path, f"building_{unique_id}")
    os.makedirs(output_directory, exist_ok=True)

    # Extract Cp values for this building
    building_cp_values = {}
    for wind_angle, cp_df in cp_values.items():
        building_cp = cp_df[cp_df['UniqueID'] == unique_id].copy()
        building_cp_values[wind_angle] = building_cp

    # Reorganize Cp data
    reorganized_cp_data = reorganize_cp_data(building_cp_values, num_strips)
    
    # Save reorganized Cp data to CSV
    reorganized_cp_csv_path = os.path.join(output_directory, f"building_{unique_id}_cp_data_comprehensive.csv")
    reorganized_cp_data.to_csv(reorganized_cp_csv_path, index=False)
    # print(f"Comprehensive Cp data saved to: {reorganized_cp_csv_path}")

    # Create and simulate EnergyPlus model
    output_idf, obj_path = create_and_simulate_building_model(
        energyplus_path=energyplus_path,
        output_directory=output_directory,
        unique_id=unique_id,
        length=length,
        width=width,
        height=height,
        reorganized_cp_data=reorganized_cp_data,
        wind_angles=wind_angles,
        facades=facades,
        run_simulation=run_simulation,
        epw_path=epw_path
)
    # Calculate geometric parameters
    geometric_params = calculate_geometric_parameters(length, width, height, perimeter_depth)

    # Save geometric parameters to CSV using pandas
    csv_path = os.path.join(output_directory, "geometric_parameters.csv")
    df = pd.DataFrame(list(geometric_params.items()), columns=['Parameter', 'Value'])
    df['Value'] = df['Value'].round(3)
    df.to_csv(csv_path, index=False)
    # print(f"Geometric parameters saved for building {unique_id}: {csv_path}")

    return reorganized_cp_csv_path  # Return the path to the CSV file

def reorganize_cp_data(cp_values, num_strips):
    """
    cp_values: A dictionary where keys are wind angles (0, 45, 90, 135, 180, 225, 270, 315) and values are pandas DataFrames. Each DataFrame contains:
        'UniqueID': Identifier for the building (e.g., 1468)
        'Facade': Numeric identifier for the facade (1-4)
        'Facade Start' and 'Facade End': Coordinates of facade endpoints
        'Building Height', 'Building Width', 'Building Length': Building dimensions
        'Cp Value': The pressure coefficient for that specific point and wind angle
        Other metadata columns (e.g., 'Surrounding Density', 'Terrain Roughness')

    """

    wind_angles = sorted(cp_values.keys())
    first_angle_data = next(iter(cp_values.values()))
    # below building dimensions are the same for all facades, do not even need to consider the facade difference captured by the first_angle_data
    length = first_angle_data['Building Length'].iloc[0]
    width = first_angle_data['Building Width'].iloc[0]
    height = first_angle_data['Building Height'].iloc[0]

    all_data = []

    additional_columns = ['UniqueID', 'Class Numeric', 'Class Name', 'Facade Start', 'Facade End', 'Building Height',
                          'Building Width', 'Building Length', "Facade Length", "Perpendicular Length", 'Building Footprint Area',
                          'Segment Length', 'Segment Height', 'Grid Area', 'Surrounding Density', 'Surrounding Height', 'Nearby Building IDs',
                          'Global Facade Angle', 'Incident Angle', 'Windward/Leeward',
                          'Terrain Roughness']

    # The function uses facade indices (0-3) instead of fixed cardinal directions. This matches the 'Facade' column in the original Cp data from calculate_cp_from_shapefile.
    for facade_index in range(4):  # Assuming 4 facades
        facade_data = first_angle_data[first_angle_data['Facade'] == facade_index]
        facade_length = facade_data['Facade Length'].iloc[0]
        
        for strip in range(1, num_strips + 1):
            for height_index, rel_height in enumerate(sorted(set(facade_data['Calculation Point zh'])), 1):
                rel_horiz_pos = (strip - 0.5) / num_strips
                actual_height = rel_height * height
                horiz_pos = rel_horiz_pos * facade_length

                row_data = {
                    'UniqueID': facade_data['UniqueID'].iloc[0],
                    'Facade': facade_index,
                    'Strip': strip,
                    'Height': height_index,
                    'Actual_Height': actual_height,
                    'Relative_Height': rel_height,
                    'Horizontal_Position': horiz_pos,
                    'Relative_Horizontal_Position': rel_horiz_pos,
                }

                for angle in wind_angles:
                    # For each facade, strip, and height, the function looks for matching Cp values in the original data using these criteria:
                    matching_cp = cp_values[angle][
                        (cp_values[angle]['Calculation Point zh'] == rel_height) & 
                        (cp_values[angle]['Calculation Point xl'].between(rel_horiz_pos - 0.01, rel_horiz_pos + 0.01)) &
                        (cp_values[angle]['Facade'] == facade_index)
                    ]
                    
                    if len(matching_cp) == 1:
                        row_data[f'Cp_{angle}'] = matching_cp['Cp Value'].iloc[0]
                        # preserves all the metadata from the original calculations:
                        for col in additional_columns:
                            if col in matching_cp.columns and col not in row_data:
                                row_data[col] = matching_cp[col].iloc[0]
                    elif len(matching_cp) == 0:
                        print(f"Warning: No matching Cp value found for facade {facade_index}, strip {strip}, height {height_index}, angle {angle}")
                        row_data[f'Cp_{angle}'] = np.nan
                    else:
                        print(f"Error: Multiple matching Cp values found for facade {facade_index}, strip {strip}, height {height_index}, angle {angle}")
                        row_data[f'Cp_{angle}'] = np.nan

                all_data.append(row_data)

    result_df = pd.DataFrame(all_data)
    
    column_order = ['UniqueID', 'Facade', 'Strip', 'Height', 'Actual_Height', 'Relative_Height',
                    'Horizontal_Position', 'Relative_Horizontal_Position'] + \
                   [col for col in additional_columns if col in result_df.columns and col != 'UniqueID'] + \
                   [f'Cp_{angle}' for angle in wind_angles]
    
    return result_df[column_order]

def cp_main(output_base_path, energyplus_path, shapefile_path, epw_path, perimeter_depth, wind_angles, num_strips, relative_heights, radius, terrain_roughness, run_simulation):
    # Create output directory if it doesn't exist
    os.makedirs(output_base_path, exist_ok=True)

    # Read the shapefile
    gdf = gpd.read_file(shapefile_path)

    # Calculate points
    calculation_points = calculate_points(num_strips, relative_heights)

    # Calculate Cp values for all wind angles and all buildings and all points
    cp_values = {}
    for wind_angle in wind_angles:
        print()
        print(f"Calculating Cp values for all buildings and all grids for wind angle : {wind_angle}")
        # calculate_cp_from_shapefile gives Cp values for all buildings and all points for a specific wind angle
        cp_df = calculate_cp_from_shapefile(shapefile_path, radius, terrain_roughness, wind_angle, calculation_points, num_strips, relative_heights)
        cp_values[wind_angle] = cp_df

    # Process each building and collect paths to individual CSVs
    csv_paths = []
    print("\nProcessing buildings to save Cp data, create IDF file, 3D model and geometric parameters...")
    for _, building in tqdm(list(gdf.iterrows()), desc="Processing buildings"):
        csv_path = process_building(building, epw_path, energyplus_path, output_base_path, perimeter_depth, wind_angles, 
                                    num_strips, cp_values, run_simulation)
        csv_paths.append(csv_path)

    # Combine all individual CSVs into a large CSV
    combined_df = pd.concat([pd.read_csv(csv_path) for csv_path in csv_paths], ignore_index=True)

    # Save the combined CSV in the output_base_path
    combined_csv_path = os.path.join(output_base_path, "all_buildings_cp_data_comprehensive.csv")
    combined_df.to_csv(combined_csv_path, index=False)
    print(f"Combined comprehensive Cp data for all buildings saved to: {combined_csv_path}")

    print("\nAll buildings processed successfully.")

if __name__ == "__main__":
    # Set the paths and parameters
    energyplus_path = "/Applications/EnergyPlus-24-1-0"
    epw_path = os.path.join(energyplus_path, "WeatherData", "USA_IL_Chicago-OHare.Intl.AP.725300_TMY3.epw")
    output_base_path = "results/cp_output"
    shapefile_path = "results/preprocessed_shp/preprocessed_shp.shp"
    perimeter_depth = 3  # meters
    wind_angles = [0, 45, 90, 135, 180, 225, 270, 315]
    
    # Parameters for Cp calculation
    num_strips = 4  # Number of vertical strips to divide each facade
    relative_heights = [0.167, 0.5, 0.833]  # Relative heights for Cp calculation
    radius = 100  # meters
    terrain_roughness = 0.26  # Suburban area

    # Set this to False if you want to skip the energy simulation
    run_simulation = False

    # Compared to calculate_cp_from_shapefile which only calculates Cp for ONE wind angle, cp_main (wrapper of calculate_cp_from_shapefile) does the following:
    # 1. Calculates Cp for ALL wind angles
    # 2. Allows EnergyPlus simulation for each building (building level simulation with default construction, HVAC, etc., not really useful)
    # 3. Calculates building geometries & parameters
    # 4. Organizes all results into individual & combined CSV files, all results saved in output_base_path
    cp_main(output_base_path, energyplus_path, shapefile_path, epw_path, perimeter_depth, wind_angles, num_strips, relative_heights, radius, terrain_roughness, run_simulation)