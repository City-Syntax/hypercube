import os
import numpy as np
import pandas as pd
from solar_potential import context_main
from Eppy_shp_cpcalc_split_sort import cp_main
from clustering import clustering_dbscan, clustering_kmeans, clustering_kmeans_plus_plus, clustering_agglomerative, clustering_optics, clustering_gaussian_mixture, clustering_spectral, clustering_affinity_propagation
from EP_model import create_and_simulate_segments_model
import sys
import json
from preprocessing import preprocess_shapefile

def concatenate_csv_files(solar_csv_path, cp_csv_path, output_path):
    # Read CSV files
    solar_df = pd.read_csv(solar_csv_path)
    cp_df = pd.read_csv(cp_csv_path)

    # Slice solar_df to match the number of rows in cp_df, otherwise the concatenation will fail
    solar_df_main = solar_df.iloc[:cp_df.shape[0]].copy()  # Create a copy to avoid SettingWithCopyWarning, main data
    solar_df_notes = solar_df.iloc[cp_df.shape[0]:] # End notes

    # Convert Relative_Height and Relative_Horizontal_Position to numeric, ensure they are float
    solar_df_main['Relative_Height'] = pd.to_numeric(solar_df_main['Relative_Height'], errors='coerce')
    cp_df['Relative_Height'] = pd.to_numeric(cp_df['Relative_Height'], errors='coerce')
    solar_df_main['Relative_Horizontal_Position'] = pd.to_numeric(solar_df_main['Relative_Horizontal_Position'], errors='coerce')
    cp_df['Relative_Horizontal_Position'] = pd.to_numeric(cp_df['Relative_Horizontal_Position'], errors='coerce')

    # Check Relative_Height and Relative_Horizontal_Position
    height_match = np.isclose(solar_df_main['Relative_Height'].values, cp_df['Relative_Height'].values, rtol=1e-5, atol=1e-8).all()
    position_match = np.isclose(solar_df_main['Relative_Horizontal_Position'].values, cp_df['Relative_Horizontal_Position'].values, rtol=1e-5, atol=1e-8).all()

    if not height_match:
        # print("Warning: Mismatch in Relative_Height between solar and Cp data")
        raise ValueError("Mismatch in Relative_Height between solar and Cp data")
    if not position_match:
        # print("Warning: Mismatch in Relative_Horizontal_Position between solar and Cp data")
        raise ValueError("Mismatch in Relative_Horizontal_Position between solar and Cp data")

    # Combine dataframes column-wise
    merged_df = pd.concat([solar_df_main, cp_df], axis=1)

    # Remove duplicate columns, including UniqueID, Facade_Name, Relative_Height, Relative_Horizontal_Position, Building Height, 
    merged_df = merged_df.loc[:, ~merged_df.columns.duplicated()]

    # Define the desired column order
    column_order = [
        "UniqueID", 'Class Numeric', 'Class Name', "Facade_Index", "Relative_Height", "Actual_Height",
        "Relative_Horizontal_Position", "Horizontal_Position", "Center_X", "Center_Y", "Center_Z",
        "Normal_X", "Normal_Y", "Normal_Z","Building Height", "Building Width", "Building Length", 
        "Facade Length", "Perpendicular Length", "Building Footprint Area", 'Segment Length', 'Segment Height', 'Grid Area',
        "Facade", "Facade Start", "Facade End", "Surrounding Density",
        "Surrounding Height", "Nearby Building IDs", "Global Facade Angle", "Incident Angle",
        "Solar_Potential (%)", "Obstructed_Rays", "Unobstructed_Rays", "Avg_Obstructed_Distance", 
        "Windward/Leeward", "Terrain Roughness", "Cp_0", "Cp_45", "Cp_90", "Cp_135", "Cp_180",
        "Cp_225", "Cp_270", "Cp_315"
    ]

    # Reorder columns, keeping only the ones in column_order
    merged_df = merged_df.reindex(columns=column_order)

    # Add 3 blank rows before the end notes
    blank_rows = pd.DataFrame([[None] * len(merged_df.columns)] * 3, columns=merged_df.columns)
    merged_df = pd.concat([merged_df, blank_rows, solar_df_notes], axis=0)

    # Save the concatenated CSV
    merged_df.to_csv(output_path, index=False)
    print(f"Concatenated CSV saved to: {output_path}")

def create_directories(params):
    """Create necessary directories."""
    os.makedirs(params['results_folder'], exist_ok=True)
    os.makedirs(params['processed_shapefile'], exist_ok=True)
    os.makedirs(params['context_output_dir'], exist_ok=True)
    os.makedirs(params['cp_output_dir'], exist_ok=True)
    os.makedirs(params['clustered_results_dir'], exist_ok=True)
    os.makedirs(params['segments_results_dir'], exist_ok=True)

def calculate_horizontal_strips_centers(horizontal_strips):
    """
    Calculate the normalized center points for each horizontal strip on a facade.
    
    Args:
        horizontal_strips (int): Number of horizontal strips to divide the facade into
        
    Returns:
        list: Normalized center points for each strip
    
    Example:
        >>> calculate_horizontal_strips_centers(3)
        [0.167, 0.5, 0.833]  # Center points for each of 3 equal strips
    """
    if horizontal_strips < 1:
        raise ValueError("Number of strips must be at least 1")
    
    # Calculate the height of each strip
    strip_height = 1.0 / horizontal_strips
    
    # Calculate the center point of each strip
    centers = [
        round((i * strip_height) + (strip_height / 2), 3)
        for i in range(horizontal_strips)
    ]
    
    return centers

def run_preprocessing(params):
    """Run shapefile preprocessing."""
    print("Step 0: Starting shapefile preprocessing")
    print("-" * 40)

    processed_gdf = preprocess_shapefile(
        input_path=params['shapefile_path'],
        output_path=params['processed_shapefile'],
        column_mapping=params['column_mapping'],
        regularize_flag=params['regularize_flag']
    )
    print("Shapefile preprocessing completed successfully")
    return processed_gdf

def run_solar_potential(params):
    """Run solar potential calculation."""
    print("Step 1: Starting solar potential calculation")
    print("-" * 40)

    context_main(params['processed_shapefile'], params['context_output_dir'], params['num_strips'], 
                    params['relative_heights'], params['interval_degrees'], params['show_plot'], 
                    params['max_distance'])
    print("Solar potential calculation completed successfully")

def run_cp_calculation(params):
    """Run Cp calculation."""
    print("Step 2: Starting Cp calculation")
    print("-" * 40)

    cp_main(params['cp_output_dir'], params['energyplus_path'], params['processed_shapefile'], 
            params['epw_path'], params['perimeter_depth'], params['wind_angles'], 
            params['num_strips'], params['relative_heights'], params['radius'], 
            params['terrain_roughness'], params['run_simulation'])
    print("Cp calculation completed successfully")
    print(f"Cp calculation results saved in: {params['cp_output_dir']}")

def run_concatenation(params):
    """Run CSV concatenation."""
    print("Step 3: Concatenating CSV files")
    print("-" * 40)
    solar_csv_path = os.path.join(params['context_output_dir'], "solar_potential_all_buildings.csv")
    cp_csv_path = os.path.join(params['cp_output_dir'], "all_buildings_cp_data_comprehensive.csv")
    combined_csv_path = os.path.join(params['results_folder'], "combined_cp_context_results.csv")

    concatenate_csv_files(solar_csv_path, cp_csv_path, combined_csv_path)
    print("CSV concatenation completed successfully")
    return combined_csv_path

def run_clustering(params, input_file):
    """Run clustering on the combined results."""
    print("Step 4: Starting clustering process")
    print("-" * 40)

    features = params['clustering_features_geometric'] + params['clustering_features_contextual'] + params['clustering_features_programmatic']

    # Get number of clusters from params
    n_clusters = params['num_clusters']
    
    # DBSCAN
    # DBSCAN assigns -1 to points that are not part of any cluster (noise points).
    # A large number of points in cluster -1 usually means:
    # The eps (epsilon) value is too small, Increase the eps value will expand the neighborhood for each point, potentially including more points in clusters.
    # The min_samples value is too large, Decrease the min_samples value will reduce the number of points required to form a core point, potentially creating more clusters.
    # clustering_dbscan(input_file, params['clustered_results_dir'], features, eps=1.0, min_samples=3)
    
    # K-means
    # clustering_kmeans(input_file, params['clustered_results_dir'], features, n_clusters=5)
    
    # K-means++
    clustering_kmeans_plus_plus(input_file, params['clustered_results_dir'], features, n_clusters=n_clusters, n_init="auto")
    
    # Agglomerative Clustering
    # clustering_agglomerative(input_file, params['clustered_results_dir'], features, n_clusters=5, linkage='ward')
    
    # OPTICS
    # clustering_optics(input_file, params['clustered_results_dir'], features, min_samples=5, xi=0.05, min_cluster_size=None)
    
    # Gaussian Mixture
    # clustering_gaussian_mixture(input_file, params['clustered_results_dir'], features, n_components=5, covariance_type='full')
    
    # Spectral Clustering
    # clustering_spectral(input_file, params['clustered_results_dir'], features, n_clusters=5, affinity='rbf')
    
    # Affinity Propagation
    # clustering_affinity_propagation(input_file, params['clustered_results_dir'], features, damping=0.5, max_iter=200)

    print("Clustering completed successfully")
    print(f"Clustering results saved in: {params['clustered_results_dir']}")

# Add this function at the beginning of your script, after the imports
def setup_logging(params):
    log_filename = os.path.join(params['results_folder'], f"process_log.txt")
    sys.stdout = TeeStdout(sys.stdout, open(log_filename, 'w'))

# Add this class after the setup_logging function
class TeeStdout:
    def __init__(self, stdout, file):
        self.stdout = stdout
        self.file = file

    def write(self, obj):
        self.stdout.write(obj)
        self.file.write(obj)
        self.file.flush()

    def flush(self):
        self.stdout.flush()
        self.file.flush()

def save_parameters(params):
    """
    Save parameters to a JSON file in the results folder with timestamp.
    
    Args:
        params (dict): Dictionary containing all parameters
    """
    # Create a copy of params to modify
    params_to_save = params.copy()
    
    # Convert any non-serializable objects to strings
    for key, value in params_to_save.items():
        if isinstance(value, (set, frozenset)):
            params_to_save[key] = list(value)
        elif not isinstance(value, (str, int, float, bool, list, dict, type(None))):
            params_to_save[key] = str(value)
    
    # Create filename
    filename = f'parameters.json'
    filepath = os.path.join(params['results_folder'], filename)
    
    # Save parameters to JSON file
    with open(filepath, 'w') as f:
        json.dump(params_to_save, f, indent=4)

def get_templates(city):
    """Get template mappings, window ratios, and template path for the specified city."""
    # Class to template mapping
    # available templates:
    # [SecondarySchool, PrimarySchool, SmallOffice, MediumOffice, LargeOffice, SmallHotel, LargeHotel, Warehouse
    # RetailStandalone, RetailStripmall, QuickServiceRestaurant, FullServiceRestaurant, MidriseApartment, HighriseApartment
    # Hospital, Outpatient, SuperMarket, Laboratory, LargeDataCenterLowITE, LargeDataCenterHighITE, SmallDataCenterLowITE
    # SmallDataCenterHighITE, Courthouse, College]

    if city == 'SF':
        template_idf_path = "templates/3C"
        class_template_mapping = {
            "RESIDENTIAL": "HighriseApartment_90.1_2019_3C.idf",
            "COMMERCIAL": "RetailStandalone_90.1_2019_3C.idf",
            "PUBLIC_RESOURCE": "College_90.1_2019_3C.idf",
            "OTHER": "Laboratory_90.1_2019_3C.idf",
            # Add more mappings as needed
        }
        window_to_wall_ratio_dict = {
            "RESIDENTIAL": 0.35,
            "COMMERCIAL": 0.35,
            "PUBLIC_RESOURCE": 0.30,
            "OTHER": 0.25,
        }

    elif city == 'HK':
        template_idf_path = "templates/2A"
        class_template_mapping = {
            "PRIVATE_RESIDENTIAL": "HighriseApartment_90.1_2019_2A.idf",
            "NT_SMALLHOUSES": "SmallOffice_90.1_2019_2A.idf",
            "PUBLIC_RESIDENTIAL": "HighriseApartment_90.1_2019_2A.idf",
            "PUBLIC_RESOURCES": "MediumOffice_90.1_2019_2A.idf",
            "OPEN_STRUCTURES": "Warehouse_90.1_2019_2A.idf",
            "NOT_IDENTIFIED": "MediumOffice_90.1_2019_2A.idf",
        }
        window_to_wall_ratio_dict = {
            "PRIVATE_RESIDENTIAL": 0.40,
            "NT_SMALLHOUSES": 0.25,
            "PUBLIC_RESIDENTIAL": 0.35,
            "PUBLIC_RESOURCES": 0.30,
            "OPEN_STRUCTURES": 0.15,
            "NOT_IDENTIFIED": 0.30,
        }
    
    elif city == 'BL':
        template_idf_path = "templates/4A"
        class_template_mapping = {
            "INDIVIDUAL RESIDENCE": "SmallOffice_90.1_2019_4A.idf",
            "RESIDENTAL": "MidriseApartment_90.1_2019_4A.idf",
            "COMMERCE AND SERVICES": "RetailStandalone_90.1_2019_4A.idf",
            "PUBLIC SERVICES": "College_90.1_2019_4A.idf",
            "OFFICE": "MediumOffice_90.1_2019_4A.idf",
            "ANCILLARY": "SmallOffice_90.1_2019_4A.idf",
            "UNKNOWN": "MediumOffice_90.1_2019_4A.idf",
            "TRADE": "RetailStandalone_90.1_2019_4A.idf",
            "INDUSTRIAL": "Warehouse_90.1_2019_4A.idf",
            "RESIDENCE FOR COMMUNITIES": "LargeHotel_90.1_2019_4A.idf",
            "AGRICULTURE": "Warehouse_90.1_2019_4A.idf",
        }
        window_to_wall_ratio_dict = {
            "INDIVIDUAL RESIDENCE": 0.30,
            "RESIDENTAL": 0.35,
            "COMMERCE AND SERVICES": 0.40,
            "PUBLIC SERVICES": 0.35,
            "OFFICE": 0.40,
            "ANCILLARY": 0.25,
            "UNKNOWN": 0.30,
            "TRADE": 0.45,
            "INDUSTRIAL": 0.20,
            "RESIDENCE FOR COMMUNITIES": 0.35,
            "AGRICULTURE": 0.15,
        }
    
    elif city == 'PAR':
        template_idf_path = "templates/4A"
        class_template_mapping = {
            "RESIDENTIAL": "MidriseApartment_90.1_2019_4A.idf",      # Best for Haussmann-style apartments
            "MIXED_USE": "RetailStandalone_90.1_2019_4A.idf",        # Better for ground-floor retail + residential above
            "PUBLIC": "Hospital_90.1_2019_4A.idf",                    # Good match for historic public buildings
            "COMMERCIAL_OFFICE": "LargeOffice_90.1_2019_4A.idf",     # Appropriate for office districts like La Défense
            "INDUSTRIAL": "Warehouse_90.1_2019_4A.idf",              # Standard for industrial areas
        }
        window_to_wall_ratio_dict = {
            "RESIDENTIAL": 0.35,    # Typical for Parisian apartments with regular window patterns
            "MIXED_USE": 0.40,     # Accommodates retail windows while staying reasonable
            "PUBLIC": 0.35,        # Balanced for historic public buildings
            "COMMERCIAL_OFFICE": 0.40,  # Suitable for modern office buildings
            "INDUSTRIAL": 0.20,    # Standard industrial WWR
        }

    elif city == 'SG':
        template_idf_path = "templates/1A"
        class_template_mapping = {
            "RESIDENTIAL": "HighriseApartment_90.1_2019_1A.idf",       # Most SG residential are high-rise
            "MIXED_USE": "RetailStandalone_90.1_2019_1A.idf",           # Better for mixed-use as it can handle both office and retail loads
            "EDUCATION": "College_90.1_2019_1A.idf",                   # More versatile for various educational facilities
            "CIVIC": "MediumOffice_90.1_2019_1A.idf",                  # Better fit for community centers and neighborhood facilities
            "HEALTHCARE": "Outpatient_90.1_2019_1A.idf",              # More common than full hospitals
        }
        window_to_wall_ratio_dict = {
            "RESIDENTIAL": 0.40,     # Higher WWR for tropical climate
            "MIXED_USE": 0.40,      # Higher for ground floor retail visibility
            "EDUCATION": 0.30,      # Balanced for classrooms
            "CIVIC": 0.35,          # Standard for civic buildings
            "HEALTHCARE": 0.30,     # Lower for patient privacy and energy efficiency
        }

    else:
        raise ValueError(f"City '{city}' not supported. Available cities: SF, HK, BL, PAR, SG")

    return template_idf_path, class_template_mapping, window_to_wall_ratio_dict

def set_parameters():
    """Set all parameters for the entire process."""
    params = {
        # Common parameters
        'city': 'SG',  # options: 'SF', 'HK', 'PAR', 'BL', 'SG' the template idf files are different for different cities
        'shapefile_path': 'shp/Singapore/3_Processed_Single/buildings_processed_single.shp',
        'results_folder': "results/SG/SG_7_future_SSP5-8.5_2050",
        'epw_path': "weather file_future/SG_Future/SGP_-_SINGAPORE_Ensemble_ssp585_2050.epw",
        'ddy_path': "weather file_future/SG_Future/sgp_-_singapore_ensemble_ssp585_2050.ddy",
        'energyplus_path': "/Applications/EnergyPlus-24-1-0",
        'num_strips': 4,
        'relative_heights': calculate_horizontal_strips_centers(3),  # This will generate centers for each strip, e.g., [0.167, 0.5, 0.833] for 3 strips

        # Preprocessing parameters
        'column_mapping': {
            'HEIGHT_M': 'H_mask', # Original column 'yy' will be renamed to 'H_mask' in meters
            'PROPERTY_C': 'class' # class should be in format like 2,RESIDENTIAL (number, type)
        },

        'regularize_flag': True,  # Regularize the geometry

        # Solar potential parameters
        'interval_degrees': 30,
        'show_plot': False,
        'max_distance': 50, # The maximum distance to check for intersections. It's used to limit how far the ray should extend.

        # Cp calculation parameters
        'perimeter_depth': 3, # Depth of the perimeter area in meters. used to calculate the building geometric parameters
        'wind_angles': [0, 45, 90, 135, 180, 225, 270, 315],
        'radius': 50, #  Radius for surrounding density, avg_height, nearby_ids calculation
        'terrain_roughness': 0.26,
        'run_simulation': False, # building level simulation with default constructions etc., not facade level, not required/useful normally

        # Clustering parameters
        'num_clusters': 15,       
        'clustering_features_geometric': ['Relative_Height', 'Relative_Horizontal_Position', 'Building Height', 'Facade Length', 'Perpendicular Length',
                                          'Segment Length', 'Segment Height'],
        'clustering_features_contextual': ['Surrounding Density', 'Surrounding Height', 'Incident Angle', 'Solar_Potential (%)','Avg_Obstructed_Distance',
                                           'Facade', 'Windward/Leeward',
                                           'Cp_0', 'Cp_45', 'Cp_90', 'Cp_135', 'Cp_180', 'Cp_225', 'Cp_270', 'Cp_315'],
        'clustering_features_programmatic': ['Class Numeric'],
        
        # segments simulation parameters
        'create_all_idfs': False, # False to create the idf files for representative segments only for simulation

        # Natual ventilation parameters
        "include_ventilation": True,  # Add natural ventilation to the model
        "building_quality": "leaky",  # Add building quality parameter, only matters when include_ventilation is True
        'crack_values_mapping': { # Building crack coefficients mapping
            "high_performance": {
                "wall": 0.001,
                "window": 0.001
            },
            "average": {
                "wall": 0.003,
                "window": 0.01
            },
            "leaky": {
                "wall": 0.01, # default in energyplus inputoutput reference
                "window": 0.03
            } # https://bigladdersoftware.com/epx/docs/8-0/input-output-reference/page-029.html#field-air-mass-flow-coefficient-at-reference-conditions
        },       

        # Visualization parameters
        'viz_num_bins': 20,  # Number of bins for histograms
    }

    # Get templates and paths for the specified city
    params['template_idf_path'], params['class_template_mapping'], params['window_to_wall_ratio_dict'] = get_templates(params['city'])

    # Derive additional paths
    params['processed_shapefile'] = os.path.join(params['results_folder'], "processed_shp")
    params['context_output_dir'] = os.path.join(params['results_folder'], "context_output")
    params['cp_output_dir'] = os.path.join(params['results_folder'], "cp_output")
    params['clustered_results_dir'] = os.path.join(params['results_folder'], "clustered_results")
    params['segments_results_dir'] = os.path.join(params['results_folder'], "segments_results")

    return params

def main():
    # Set parameters
    params = set_parameters()

    # Create directories
    create_directories(params)

    # Save parameters
    save_parameters(params)

    # Setup logging
    setup_logging(params)

    print("Starting combined preprocessing, solar potential, Cp calculation, clustering processes and segments energy simulation")

    # Track overall start time
    total_start_time = pd.Timestamp.now()

    # Step 0, Run preprocessing
    print()
    step0_start = pd.Timestamp.now()
    processed_gdf = run_preprocessing(params)
    step0_end = pd.Timestamp.now()

    # Step 1, Run solar potential calculation
    print()
    step1_start = pd.Timestamp.now()
    run_solar_potential(params)
    step1_end = pd.Timestamp.now()

    # Step 2, Run Cp calculation
    print()
    step2_start = pd.Timestamp.now()
    run_cp_calculation(params)
    step2_end = pd.Timestamp.now()

    # Step 3, Run concatenation
    print()
    step3_start = pd.Timestamp.now()
    combined_csv_path = run_concatenation(params)
    step3_end = pd.Timestamp.now()

    # Step 4, Run clustering
    print()
    step4_start = pd.Timestamp.now()
    run_clustering(params, combined_csv_path)
    step4_end = pd.Timestamp.now()

    # Step 5, Run building segments simulation.
    print()
    step5_start = pd.Timestamp.now()
    create_and_simulate_segments_model(
        output_directory=params['segments_results_dir'],
        clustering_results_directory=params['clustered_results_dir'],
        epw_path=params['epw_path'],
        ddy_path=params['ddy_path'],
        energyplus_path=params['energyplus_path'],
        template_idf_path=params['template_idf_path'],
        shapefile_path=params['processed_shapefile'],
        class_template_mapping=params['class_template_mapping'],
        building_quality=params['building_quality'],
        crack_values=params['crack_values_mapping'],
        window_to_wall_ratio_dict=params['window_to_wall_ratio_dict'],
        viz_num_bins=params['viz_num_bins'],
        run_simulation=True,
        create_all_idfs=params['create_all_idfs'],
        include_ventilation=params['include_ventilation']
    )
    step5_end = pd.Timestamp.now()

    print("-" * 40)
    print("Combined solar potential, Cp calculation, clustering processes and segments energy simulation completed")

    # Calculate total time
    total_end_time = pd.Timestamp.now()

    print("\nTime taken for each step:")
    print("-" * 40)
    print(f"Step 0 - Preprocessing: {step0_end - step0_start}")
    print(f"Step 1 - Solar potential: {step1_end - step1_start}")
    print(f"Step 2 - Cp calculation: {step2_end - step2_start}")
    print(f"Step 3 - Concatenation: {step3_end - step3_start}")
    print(f"Step 4 - Clustering: {step4_end - step4_start}")
    print(f"Step 5 - Segments simulation: {step5_end - step5_start}")
    print("-" * 40)
    print(f"Total time taken: {total_end_time - total_start_time}")

if __name__ == "__main__":
    np.random.seed(0)
    main()