import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import os

def load_csv_from_subfolders(main_folder, sample_percent):
    """
    Load CSV files from immediate subfolders with option to load a percentage of buildings ordered by UniqueID
    
    Parameters:
    main_folder (str): Path to the main folder containing subfolders with CSV files
    sample_percent (float): Percentage of buildings to visualize (0.0 to 1.0), selected in order of UniqueID
    """
    all_data = []
    
    # Get immediate subfolders
    subfolders = [f.path for f in os.scandir(main_folder) if f.is_dir()]
    
    # Process each subfolder
    for subfolder in subfolders:
        # Look for CSV files in the subfolder (not going deeper)
        for file in os.scandir(subfolder):
            if file.name.endswith('_energy_result.csv'):
                df = pd.read_csv(file.path)
                all_data.append(df)

    # Combine all dataframes
    if not all_data:
        raise ValueError("No CSV files found in subfolders")
    
    combined_df = pd.concat(all_data, ignore_index=True)
    # remove missing values
    combined_df = combined_df.dropna()

    # Sort by UniqueID
    combined_df = combined_df.sort_values('UniqueID')
    
    # Get total number of unique buildings
    unique_buildings = sorted(combined_df['UniqueID'].unique())
    total_buildings = len(unique_buildings)
    
    # Calculate number of buildings to include based on percentage
    if sample_percent < 1.0:
        n_buildings = int(total_buildings * sample_percent)
        # Get the first n_buildings unique building IDs (in order)
        selected_buildings = unique_buildings[:n_buildings]
        # Filter dataframe to only include selected buildings
        combined_df = combined_df[combined_df['UniqueID'].isin(selected_buildings)]
        print(f"\nSelecting {sample_percent*100}% of buildings out of {total_buildings} total buildings for visualization")
    
    # print total number of building and segments loaded
    print(f"Number of buildings loaded: {len(combined_df['UniqueID'].unique())}")
    print(f"Number of segments loaded: {len(combined_df)}")
    return combined_df

def normalize_categorical_value(value):
    """Normalize categorical values to consistent string format"""
    if isinstance(value, (int, float)):
        # Remove trailing .0 from floats that are actually integers
        if float(value).is_integer():
            return str(int(value))
        return str(value)
    return str(value)

def get_category_colors(values):
    """Get distinct colors for categorical values"""
    # Normalize and sort values
    normalized_values = sorted(set(normalize_categorical_value(v) for v in values))
    # print(f"Unique normalized values: {normalized_values}")
    
    # Create a combined color palette that's guaranteed to be large enough
    colors = (
        px.colors.qualitative.Set1 +   # 9 colors
        px.colors.qualitative.Set2 +   # 8 colors
        px.colors.qualitative.Set3     # 12 colors This gives us access to 29 distinct colors for catefory values, which should be enough for most cases
    )
    
    # If we still need more colors, use an interpolated colorscale
    if len(normalized_values) > len(colors):
        colors = px.colors.sample_colorscale('turbo', len(normalized_values))
    else:
        colors = colors[:len(normalized_values)]
    
    # Create a dictionary mapping each value to a color
    color_map = dict(zip(normalized_values, colors))
    # print(f"Color map: {color_map}")
    return color_map

def create_building_visualization(df, attribute='energy'):
    """
    Create 3D visualization of building facades colored by specified attribute.
    
    Parameters:
    df (pandas.DataFrame): Input DataFrame with building data
    attribute (str): Attribute to visualize. Options:
        'energy' - Energy per area
        'cluster' - Cluster assignment
        'class' - Class assignment
        'solar' - Solar potential
        'type' - Energy data type
    """
    # Create figure
    fig = go.Figure()

    # Define attribute mapping
    attribute_map = {
        'energy': {
            'column': 'Energy_Per_Area_[kWh/m2]',
            'title': 'Energy (kWh/m²)',
            'discrete': False
        },
        'cluster': {
            'column': 'Cluster',
            'title': 'Cluster',
            'discrete': True
        },
        'class': {
            'column': 'Class Numeric',
            'title': 'Class',
            'discrete': True
        },
        'solar': {
            'column': 'Solar_Potential (%)',
            'title': 'Solar Potential (%)',
            'discrete': False
        },
        'type': {
            'column': 'Energy_Data_Type',
            'title': 'Energy Data Type',
            'discrete': True
        }
    }
    
    # Validate attribute selection
    if attribute not in attribute_map:
        raise ValueError(f"Invalid attribute. Choose from: {list(attribute_map.keys())}")
    
    # Get attribute details
    attr_details = attribute_map[attribute]
    column = attr_details['column']
    
    # # Print debug information
    # print(f"\nColumn '{column}' unique values:")
    # print(df[column].unique())
    
    # For numeric attributes, calculate min and max
    if not attr_details['discrete']:
        value_min = df[column].astype(float).min()
        value_max = df[column].astype(float).max()
    # Handle categorical variables
    else:
        color_map = get_category_colors(df[column].unique())
    
    # Process each unique building
    for building_id in df['UniqueID'].unique():
        building_data = df[df['UniqueID'] == building_id]
        
        # Process each facade
        for facade_idx in building_data['Facade_Index'].unique():
            facade_data = building_data[building_data['Facade_Index'] == facade_idx]
            
            for _, segment in facade_data.iterrows():
                # For LOCATION!
                center_x = float(segment['Center_X'])
                center_y = float(segment['Center_Y'])
                center_z = float(segment['Center_Z'])

                # For DIMENSION!
                segment_length = float(segment['Segment Length'])
                segment_height = float(segment['Segment Height'])

                # For ORIENTATION!
                normal_x = float(segment['Normal_X'])
                normal_y = float(segment['Normal_Y'])
                normal_z = float(segment['Normal_Z'])
                
                perp_x = -normal_y
                perp_y = normal_x
                perp_z = 0
                
                half_length = segment_length / 2
                half_height = segment_height / 2
                
                corners_x = [
                    center_x - half_length * perp_x - half_height * normal_z,
                    center_x + half_length * perp_x - half_height * normal_z,
                    center_x + half_length * perp_x + half_height * normal_z,
                    center_x - half_length * perp_x + half_height * normal_z
                ]
                
                corners_y = [
                    center_y - half_length * perp_y - half_height * normal_z,
                    center_y + half_length * perp_y - half_height * normal_z,
                    center_y + half_length * perp_y + half_height * normal_z,
                    center_y - half_length * perp_y + half_height * normal_z
                ]
                
                corners_z = [
                    center_z - half_height,
                    center_z - half_height,
                    center_z + half_height,
                    center_z + half_height
                ]

                # Handle coloring based on attribute type
                if attr_details['discrete']:
                    value = normalize_categorical_value(segment[column])
                    color = color_map[value]
                else:
                    # For continuous attributes, calculate normalized color
                    value = float(segment[column])
                    normalized_value = (value - value_min) / (value_max - value_min)
                    color = f'rgb({int(255*normalized_value)}, 0, {int(255*(1-normalized_value))})'

                # Add mesh surface
                fig.add_trace(go.Mesh3d(
                    x=corners_x,
                    y=corners_y,
                    z=corners_z,
                    i=[0, 0],
                    j=[1, 2],
                    k=[2, 3],
                    color=color,
                    opacity=0.7,
                    hovertemplate=(
                        f'Building: {building_id}<br>' +
                        f'Building Height: {segment["Building Height"]}<br>' +
                        f'Facade: {facade_idx}<br>' +
                        f'Energy: {segment["Energy_Per_Area_[kWh/m2]"]:.2f} kWh/m²<br>' +
                        f'GridID: {segment["GridID"]}<br>' +
                        f'Cluster: {segment["Cluster"]}<br>' +
                        f'Class: {segment["Class Name"]}_{segment["Class Numeric"]}<br>' +
                        f'Solar_Potential (%): {segment["Solar_Potential (%)"]}<br>' + 
                        f'Nearby Building IDs: {segment["Nearby Building IDs"]}<br>' + 
                        f'Energy_Data_Type: {segment["Energy_Data_Type"]}<extra></extra>'
                    )
                ))

                # Add edge lines
                edge_x = corners_x + [corners_x[0]]
                edge_y = corners_y + [corners_y[0]]
                edge_z = corners_z + [corners_z[0]]
                
                fig.add_trace(go.Scatter3d(
                    x=edge_x,
                    y=edge_y,
                    z=edge_z,
                    mode='lines',
                    line=dict(color='black', width=2),
                    showlegend=False,
                    hoverinfo='skip'
                ))

    # Update layout
    fig.update_layout(
        title=f'Segments {attr_details["title"]} Distribution',
        scene=dict(
            xaxis_title='X',
            yaxis_title='Y',
            zaxis_title='Z',
            aspectmode='data'
        ),
        showlegend=attr_details['discrete'],
        width=1500,
        height=800
    )
    
    # Add appropriate legend/colorbar based on attribute type
    # For categorical attributes
    if attr_details['discrete']:
        # Add legend for categorical values
        for value in sorted(color_map.keys()):
            fig.add_trace(go.Scatter3d(
                x=[None],
                y=[None],
                z=[None],
                mode='markers',
                marker=dict(size=10, color=color_map[value]),
                name=f'{attr_details["title"]}: {value}',
                showlegend=True
            ))
    # For continuous attributes
    else:
        # Add colorbar for numeric values (using original approach)
        # Calculate the RGB colors manually using normalized_energy to create a smooth gradient.
        fig.add_trace(go.Scatter3d(
            x=[None],
            y=[None],
            z=[None],
            mode='markers',
            marker=dict(
                colorscale=[[0, 'rgb(0,0,255)'], [1, 'rgb(255,0,0)']], # Blue to Red
                showscale=True,
                cmin=value_min,
                cmax=value_max,
                colorbar=dict(
                    title=attr_details['title'],
                    thickness=20,
                    len=0.5
                )
            ),
            showlegend=False
        ))

    return fig

# Main execution
if __name__ == "__main__":
    # Folder path
    segments_results = "results/SF/SF_1/segments_results"
    
    # Load and combine CSV data from subfolders
    combined_df = load_csv_from_subfolders(segments_results, sample_percent=0.02)

    # Create visualization with different attributes
    # Options: 'energy', 'cluster', 'class', 'solar', 'type'
    fig = create_building_visualization(combined_df, attribute='energy')
    
    # Show the plot
    fig.show()