import numpy as np
import pyvista as pv
import geopandas as gpd
import pandas as pd
import os
from pyproj import CRS
import math
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
# from cp_shp import calculate_geometry
# from EP_model import calculate_local_coordinates

def calculate_facade_normal(start, end):
    """Calculate the normal vector of a facade."""
    facade_vector = np.array([end[0] - start[0], end[1] - start[1], 0])
    normal = np.array([-facade_vector[1], facade_vector[0], 0])
    return normal / np.linalg.norm(normal)

def create_3d_buildings(shapefile_path, output_base_path, show_plot):
    """Create 3D building meshes and export to DXF with fully connected solid mesh representation."""
    # Load the shapefile
    gdf = gpd.read_file(shapefile_path)
    # Create a plotter for the entire scene
    plotter = pv.Plotter()
    # Create 3D meshes and DXF entities
    meshes = []
    for _, row in gdf.iterrows():
        try:
            poly = row.geometry
            height = row['H_mask']  # Assuming 'H_mask' is the height column
            
            # Extract coordinates
            exterior_coords = list(poly.exterior.coords)[:-1]  # Remove last point (duplicate of first)
            
            # Create vertices for the base
            vertices = np.array([(x, y, 0) for x, y in exterior_coords])
            
            # Create faces for the base, assuming a rectangular base
            # it means 4 vertices, connected in a clockwise order, 0,1,2,3 represents the indices of the vertices
            # https://docs.pyvista.org/api/core/_autosummary/pyvista.polydata.faces
            faces = np.array([4, 0, 1, 2, 3]) 
            
            # Create the base PolyData
            base = pv.PolyData(vertices, faces)
            
            # Extrude the base to create the 3D building
            building_mesh = base.extrude((0, 0, height), capping=True)
            meshes.append(building_mesh)
            
            # Add the building_mesh to the plotter
            plotter.add_mesh(building_mesh)

        except Exception as e:
            print(f"Error creating mesh for building {row['UniqueID']}: {str(e)}")
            meshes.append(None)

    # Show the plotter
    if show_plot:
        plotter.show()

    # Calculate the center of all buildings
    all_points = np.concatenate([mesh.points for mesh in meshes if mesh is not None])
    center_of_all_buildings = np.mean(all_points, axis=0)
    # Centre in plan only. calculate_segment_center subtracts x and y from the points the rays start from
    # and keeps their true height, so the meshes must keep theirs too. With the mean z subtracted as well,
    # every building sat half the mean building height below the ray origins and blocked too few rays.
    center_of_all_buildings[2] = 0
    print(f"\nCenter of all buildings: {center_of_all_buildings}")
    print("Normalizing individual meshes...")

    # Normalize individual meshes
    normalized_meshes = []
    for mesh in meshes:
        if mesh is not None:
            normalized_mesh = mesh.copy() # Copy the mesh to avoid modifying the original
            normalized_mesh.points -= center_of_all_buildings # Normalize the points
            normalized_meshes.append(normalized_mesh) # Add the normalized mesh to the list
        else:
            normalized_meshes.append(None)

    # Combine normalized meshes into a single PolyData object
    combined_mesh = pv.PolyData()
    for mesh in normalized_meshes:
        if mesh is not None:
            combined_mesh += mesh

    # Save the combined normalized mesh to an OBJ file
    output_obj = os.path.join(output_base_path, "3d_buildings_normalized.obj")
    combined_mesh.save(output_obj)
    
    return normalized_meshes, gdf, center_of_all_buildings

def visualize_rays(normal, rays, ray_length):
    fig = plt.figure(figsize=(10, 10))
    ax = fig.add_subplot(111, projection='3d')
    
    # Plot the normal vector
    ax.quiver(0, 0, 0, normal[0], normal[1], normal[2], color='r', linewidth=3, label='Normal')
    
    # Plot the rays as dashed lines with controlled length
    for ray in rays:
        scaled_ray = ray * ray_length
        ax.quiver(0, 0, 0, scaled_ray[0], scaled_ray[1], scaled_ray[2], 
                  color='b', alpha=0.2, linestyle='dashed', label='Rays')

    # Remove duplicate labels
    handles, labels = ax.get_legend_handles_labels()
    by_label = dict(zip(labels, handles))
    
    # Set labels and title
    ax.set_xlabel('X')
    ax.set_ylabel('Y')
    ax.set_zlabel('Z')
    ax.set_title('Generated Rays')
    
    # Add legend
    ax.legend(by_label.values(), by_label.keys())
    
    # Set equal aspect ratio
    ax.set_box_aspect((1, 1, 1))
    
    plt.show()

def generate_rays(normal, interval_degrees):
    """
    Generate evenly distributed rays in a hemisphere oriented by the given normal vector.

    The generate_rays function creates evenly distributed rays over a hemisphere aligned with a given surface normal. 
    It first calculates vectors u and v based on the facade's normal, forming a local coordinate system. The function 
    then uses spherical coordinates (theta and phi) to systematically sample points on the hemisphere. For each combination of theta 
    and phi, it iteratively calculates x, y, and z coordinates, representing directions in standard 3D space. These x, y, z values, 
    along with the pre-calculated u and v vectors, are then used in the equation ray = z * normal + x * u + y * v to transform each 
    direction into the facade's local coordinate system. This process repeats at intervals specified by interval_degrees, resulting 
    in a collection of rays evenly covering the hemisphere facing the facade's normal direction.

    Parameters:
    normal (np.array): A 3D vector representing the normal direction of the surface.
    interval_degrees (int): The interval in degrees between rays. Must be a factor of 180.

    Returns:
    np.array: An array of 3D vectors representing the generated rays.
    """
    # This checks if we can evenly divide the hemisphere.
    if 90 % interval_degrees != 0:
        raise ValueError(f"The interval {interval_degrees} must be divisible by 90.")

    # Normalize the normal vector
    normal = normal / np.linalg.norm(normal)

    u = np.cross(normal, [0, 0, 1])
    u = u / np.linalg.norm(u)
    v = np.cross(normal, u)

    rays = []
    for theta in np.arange(interval_degrees, 90, interval_degrees): # limiting to 90 degrees to create a hemisphere
        for phi in np.arange(0, 360, interval_degrees):
            # These lines convert spherical coordinates (theta, phi) to Cartesian (x, y, z):
            # x and y determine the direction in the plane perpendicular to the normal.
            # z determines how much the ray aligns with the normal.
            # https://en.wikipedia.org/wiki/Spherical_coordinate_system
            x = math.sin(math.radians(theta)) * math.cos(math.radians(phi))
            y = math.sin(math.radians(theta)) * math.sin(math.radians(phi))
            z = math.cos(math.radians(theta))
            
            ray = z * normal + x * u + y * v
            rays.append(ray)

    # Include the ray along the normal direction
    rays.append(normal)

    return np.array(rays)

def ray_intersects_mesh(origin, direction, mesh):
    """
    Check if a ray intersects with a mesh.
    We've removed the max_distance parameter since filtering is done earlier.
    
    origin: The starting point of the ray (a point on the facade)
    direction: The direction of the ray
    mesh: The mesh to check for intersection

    While the ray directions are constant for a facade, this function considers the unique
    position of each point. It uses the 'origin' parameter to start the ray trace from the
    exact location of each facade point, thereby accounting for position-specific obstructions
    and maintaining accuracy while benefiting from the efficiency of pre-generated rays.
    """
    
    try:
        # Calculate end point for the ray, assuming ray has a large length
        end_point = origin + direction * 99999

        # Perform ray tracing
        # https://docs.pyvista.org/api/core/_autosummary/pyvista.polydatafilters.ray_trace
        point, _ = mesh.ray_trace(origin, end_point, first_point=True)

        if len(point) > 0: # If first intersection point is found, it has three values (x, y, z) now
            distance = np.linalg.norm(point - origin)
            return distance
        return None
    
    except Exception as e:
        print(f"Error in ray tracing: {str(e)}")
        return None

def calculate_segment_center(facade_index, rel_height, rel_x, coords, height, center_of_all_buildings):
    """
    Calculate the center point of a facade segment using normalized building coordinates.
    
    Parameters:
    facade_index (int): Index of the facade (0-3)
    rel_height (float): Relative height of the segment (0-1)
    rel_x (float): Relative position along the facade (0-1)
    coords (list): List of building corner coordinates [(x0,y0), (x1,y1), ...]
    height (float): Height of the building
    center_of_all_buildings (np.array): Center point used for normalization
    
    Returns:
    np.array: Normalized center point coordinates [x, y, z]
    """
    # Normalize the facade coordinates, similar to the mesh normalization in create_3d_buildings
    # create_3d_buildings normalzed the building mesh (8 points), but here we normalize each facade coordinates
    norm_coords = [(x - center_of_all_buildings[0], y - center_of_all_buildings[1]) 
            for x, y in coords]
    
    # Get the start and end points of the current facade
    start_point = norm_coords[facade_index]
    end_point = norm_coords[(facade_index + 1) % 4]
    
    # Calculate the vector along the facade
    facade_vector = np.array([end_point[0] - start_point[0], 
                            end_point[1] - start_point[1]])
    
    # Calculate the position along the facade based on rel_x
    position = np.array(start_point) + rel_x * facade_vector
    
    # Calculate the final center point including height
    center = np.array([position[0], 
                      position[1], 
                      rel_height * height])
    
    return center

def calculate_solar_potential(building_mesh, other_meshes, calculation_points, max_distance, facade_rays, facade_normals, num_rays,
                              height, coords, center_of_all_buildings):
    """
    Calculate solar potential for a grid of segments on each facade of the building.
    building_mesh: The 3D mesh of the building we're analyzing.
    other_meshes: A list of 3D meshes of other buildings that might obstruct sunlight.
    calculation_points: A list of tuples (rel_height, rel_x) for analysis points.
    max_distance: The maximum distance between a facade point to surrounding buildings to perform ray tracing.
        The max_distance is in unit length. It's not necessarily meters or kilometers, but rather the same units 
        as coordinate system after normalization. It's used to limit how far the ray should extend.
    facade_rays: A dictionary of pre-generated rays for each facade.
    facade_normals: A dictionary of normal vectors for each facade.
    num_rays: The total number of rays per facade.
    """

    building_center = np.array(building_mesh.center)
    nearby_meshes = []
    
    # Filter nearby buildings first
    for other_mesh in other_meshes:
        other_center = np.array(other_mesh.center)
        distance = np.linalg.norm(other_center - building_center)
        if distance <= max_distance:
            nearby_meshes.append(other_mesh)
    
    print(f"Found {len(nearby_meshes)} buildings within {max_distance} units for ray tracing.")

    results = []
    # This line defines a list of facade orientations. The order implies that the building is assumed to be aligned with cardinal directions.
    facades = list(facade_normals.keys())

    # process each facade of the building.
    for facade_index in facades:
        rays = facade_rays[facade_index]
        normal = facade_normals[facade_index]

        for rel_height, rel_x in calculation_points:
            # Calculate segment center
            center = calculate_segment_center(facade_index, rel_height, rel_x, coords, height, center_of_all_buildings)

            obstructed_rays = 0
            total_obstructed_distance = 0

            # Iterate through each pre-generated ray on the segment.
            for ray in rays:
                # Use nearby_meshes here instead of other_meshes to save computation time for ray tracing.
                for other_mesh in nearby_meshes:  # <-- This is the key change!
                    # Check if the current ray intersects with the current mesh, starting from the center point of the current facade segment.
                    distance = ray_intersects_mesh(center, ray, other_mesh)
                    if distance is not None: # If an intersection is found
                        obstructed_rays += 1
                        total_obstructed_distance += distance
                        # for each ray, as soon as we find one mesh that intersects with it (i.e., distance is not None), we stop checking 
                        # against other meshes and move on to the next ray to save computation time.
                        break
            # Calculate the number of unobstructed rays and the solar potential as a percentage.
            unobstructed_rays = num_rays - obstructed_rays
            solar_potential = (unobstructed_rays / num_rays) * 100
            avg_obstructed_distance = total_obstructed_distance / obstructed_rays if obstructed_rays > 0 else 0

            results.append({
                'Facade_Index': facade_index,
                'Relative_Height': rel_height,
                'Relative_Horizontal_Position': rel_x,
                'Center_X': center[0],
                'Center_Y': center[1],
                'Center_Z': center[2],
                'Normal_X': normal[0],
                'Normal_Y': normal[1],
                'Normal_Z': normal[2],
                'Solar_Potential (%)': solar_potential,
                'Obstructed_Rays': obstructed_rays,
                'Unobstructed_Rays': unobstructed_rays,
                'Avg_Obstructed_Distance': avg_obstructed_distance,
            })

    return pd.DataFrame(results)

def process_all_buildings(gdf, building_meshes, calculation_points, interval_degrees, max_distance, 
                          center_of_all_buildings):
    """
    Process all buildings and return a combined DataFrame.

    gdf: A GeoDataFrame containing building information.
    building_meshes: A list of 3D meshes representing buildings.
    calculation_points: A list of tuples (rel_height, rel_x) for analysis points.
    interval_degrees: The interval in degrees between rays for ray tracing.
    max_distance: The maximum distance between a facade point to surrounding buildings to perform ray tracing.
    """
    all_results = []
    total_buildings = len(gdf)

    for (i, row) in gdf.iterrows():
        building_mesh = building_meshes[i]
        unique_id = row['UniqueID']
        
        if building_mesh is None:
            print(f"Skipping building {unique_id} due to mesh creation failure")
            continue

        # Get the facade coords, have not been normalzed
        coords = list(row.geometry.exterior.coords)

        # Calculate facade normals and generate rays
        x_coords, y_coords = zip(*coords)
        length = max(x_coords) - min(x_coords)
        width = max(y_coords) - min(y_coords)
        height = row['H_mask']

        # Define facades (assuming rectangular shape)
        facades = [
            (coords[0], coords[1]),
            (coords[1], coords[2]),
            (coords[2], coords[3]),
            (coords[3], coords[0])
        ]

        # Calculate building dimensions
        facade_normals = {}
        facade_rays = {}
        for idx, (start, end) in enumerate(facades):
            facade_vector = np.array([end[0] - start[0], end[1] - start[1], 0])
            normal = np.array([-facade_vector[1], facade_vector[0], 0])
            normal = normal / np.linalg.norm(normal)
            
            facade_normals[idx] = normal
            facade_rays[idx] = generate_rays(normal, interval_degrees)
        num_rays = len(next(iter(facade_rays.values())))

        # Other building meshes excluding the current building
        other_meshes = [mesh.copy() for j, mesh in enumerate(building_meshes) if j != i and mesh is not None]
        
        try:
            solar_potential_df = calculate_solar_potential(building_mesh, other_meshes, calculation_points, max_distance, facade_rays, facade_normals, num_rays,
                                                           height, coords, center_of_all_buildings)
            solar_potential_df['UniqueID'] = unique_id
            solar_potential_df['Building Height'] = height
            all_results.append(solar_potential_df)
            print(f"Processed building {unique_id} ({i + 1}/{total_buildings})")
        except Exception as e:
            print(f"Error processing building {unique_id}: {str(e)}")
    
    if all_results:
        return pd.concat(all_results, ignore_index=True)
    else:
        return pd.DataFrame()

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

def context_main(shapefile_path, output_base_path, num_strips, relative_heights, interval_degrees, show_plot, max_distance):
    # Create output directory
    os.makedirs(output_base_path, exist_ok=True)

    # Calculate points
    calculation_points = calculate_points(num_strips, relative_heights)

    # Create 3D meshes and attempt to export to DXF
    building_meshes, gdf, center_of_all_buildings = create_3d_buildings(shapefile_path, output_base_path, show_plot)
    total_buildings = len(building_meshes)
    print(f"\nTotal buildings loaded: {total_buildings}")
    
    # Process all buildings
    all_results_df = process_all_buildings(gdf, building_meshes, calculation_points, interval_degrees, max_distance, 
                                           center_of_all_buildings)
    
    # Save all results to a single CSV file
    if not all_results_df.empty:
        processed_buildings = all_results_df['UniqueID'].nunique()
        output_file = os.path.join(output_base_path, "solar_potential_all_buildings.csv")
        
        # Write the main data to CSV
        all_results_df.to_csv(output_file, index=False)
        
        # Calculate summary statistics
        total_segments = num_strips * len(relative_heights) * 4 * processed_buildings  # Assuming 4 facades per building
        avg_solar_potential = all_results_df['Solar_Potential (%)'].mean()
        avg_obstructed_rays = all_results_df['Obstructed_Rays'].mean()
        avg_unobstructed_rays = all_results_df['Unobstructed_Rays'].mean()
        # mean of none zero values
        avg_obstructed_distance = all_results_df[all_results_df['Avg_Obstructed_Distance'] > 0]['Avg_Obstructed_Distance'].mean()
        
        # Ensure all numeric columns are float
        numeric_columns = ['Solar_Potential (%)', 'Obstructed_Rays', 'Unobstructed_Rays', 'Avg_Obstructed_Distance']
        for col in numeric_columns:
            all_results_df[col] = all_results_df[col].astype(float)
        # Write to CSV with specific float format
        all_results_df.to_csv(output_file, index=False, float_format='%.4f')

        # Append summary statistics to the CSV
        with open(output_file, 'a') as f:
            f.write('\n\nSummary Statistics:\n')
            f.write(f'Total segments:,{total_segments}\n')
            f.write(f'Average Solar Potential:,{avg_solar_potential:.2f}%\n')
            f.write(f'Average Obstructed Rays:,{avg_obstructed_rays:.2f}\n')
            f.write(f'Average Unobstructed Rays:,{avg_unobstructed_rays:.2f}\n')
            f.write(f'Average Obstructed Distance:,{avg_obstructed_distance:.2f}\n')
            f.write(f'Max Distance:,{max_distance}\n')
        
        print(f"\nSolar potential results for all buildings saved to {output_file}")
        print(f"Successfully processed: {processed_buildings} buildings")
        print(f"Skipped: {total_buildings - processed_buildings} buildings")
        
        # Print summary statistics
        print("\nSummary Statistics:")
        print(f"Total segments: {num_strips} (strips) x {len(relative_heights)} (heights) x 4 (facades) x {processed_buildings} (buildings) = {total_segments}")
        print(f"Average Solar Potential: {avg_solar_potential:.2f}%")
        print(f"Average Obstructed Rays: {avg_obstructed_rays:.2f}")
        print(f"Average Unobstructed Rays: {avg_unobstructed_rays:.2f}")
        print(f"Average Obstructed Distance: {avg_obstructed_distance:.2f} units")
        print(f"Max Distance: {max_distance} units")
    else:
        print("\nNo buildings were successfully processed.")

if __name__ == "__main__":
    # shapefile_path = "processed.shp"
    # output_base_path = ""
    # num_strips = 4 # Number of vertical strips to divide each facade into
    # relative_heights = [0.167, 0.5, 0.833]  # Example relative heights
    # interval_degrees = 30  # Interval in degrees between rays for ray tracing, 1°, 2°, 3°, 5°, 6°, 9°, 10°, 15°, 18°, 30°, 45°, 90°
    # show_plot = False # show 3D plot of buildings
    # max_distance = 50  # Maximum distance between a facade point to surrounding buildings to perform ray tracing
    # np.random.seed(0)  # Set random seed for reproducibility
    # context_main(shapefile_path, output_base_path, num_strips, relative_heights, interval_degrees, show_plot, max_distance)

    # ------------------------------------------------

    # Example usage for generating rays and visualizing them
    # 'South': np.array([0, -1, 0]),
    # 'East': np.array([1, 0, 0]),
    # 'North': np.array([0, 1, 0]),
    # 'West': np.array([-1, 0, 0])
    normal = np.array([1, 0, 0])  # Normal pointing in positive x direction, east facade
    rays = generate_rays(normal, 30)
    visualize_rays(normal, rays, 0.1)