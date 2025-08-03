import numpy as np
from pyproj import Proj
import os
from eppy.modeleditor import IDF
import pandas as pd
from bs4 import BeautifulSoup
from ashrae_template_parser import parse_internal_loads, parse_schedules, parse_materials, parse_constructions, update_constructions
import geopandas as gpd
import matplotlib.pyplot as plt
from scipy.stats import gaussian_kde
import matplotlib.colors as mcolors

def calculate_local_coordinates(facades):
    """
    Convert facade coordinates to a local coordinate system where the first point
    is at (0,0) and all other points are relative to it.
    
    Args:
    facades: List of facades, each containing UTM coordinates (already in meters)
    
    Returns:
    adjusted_facades: List of facades with coordinates relative to (0,0)
    """
    # No need for geographic to Cartesian conversion since coordinates are already in UTM (meters)
    
    # Find minimum x and y to use as the origin
    min_x = min(point[0] for facade in facades for point in facade)
    min_y = min(point[1] for facade in facades for point in facade)
    
    # Adjust all coordinates relative to the minimum (making the origin at 0,0)
    adjusted_facades = [[(x - min_x, y - min_y) for x, y in facade] for facade in facades]
    
    return adjusted_facades

# this function creates a surface with the given name, coordinates, zone, boundary condition, and construction details
def create_surface(idf, name, coords, zone_name, boundary_condition, construction_name):
    surface = idf.newidfobject("BUILDINGSURFACE:DETAILED")
    surface.Name = name
    surface.Surface_Type = "Floor" if "FLOOR" in name.upper() else "Roof" if "ROOF" in name.upper() else "Wall"
    surface.Construction_Name = construction_name
    surface.Zone_Name = zone_name
    surface.Outside_Boundary_Condition = boundary_condition
    surface.Sun_Exposure = "NoSun" if "FLOOR" in name.upper() or boundary_condition == "Adiabatic" else "SunExposed"
    surface.Wind_Exposure = "NoWind" if "FLOOR" in name.upper() or boundary_condition == "Adiabatic" else "WindExposed"
    surface.View_Factor_to_Ground = 'autocalculate'
    surface.Number_of_Vertices = len(coords)
    
    for i, (x, y, z) in enumerate(coords, start=1):
        setattr(surface, f"Vertex_{i}_Xcoordinate", x)
        setattr(surface, f"Vertex_{i}_Ycoordinate", y)
        setattr(surface, f"Vertex_{i}_Zcoordinate", z)
    
    return surface

# Temporary construction holder with fake values
def create_constructions(idf):
    # Define materials
    materials = {
        "Brick": {"Roughness": "MediumRough", "Thickness": 0.1, "Conductivity": 0.89, "Density": 1920, "Specific_Heat": 790},
        "Concrete": {"Roughness": "MediumRough", "Thickness": 0.2, "Conductivity": 1.7, "Density": 2300, "Specific_Heat": 920},
        "Insulation": {"Roughness": "Rough", "Thickness": 0.05, "Conductivity": 0.04, "Density": 20, "Specific_Heat": 1000},
    }
    
    for name, props in materials.items():
        idf.newidfobject("MATERIAL", Name=name, **props)

    # Add window material using WINDOWMATERIAL:GLAZING
    idf.newidfobject("WINDOWMATERIAL:GLAZING",
                     Name="ClearGlass",
                     Optical_Data_Type="SpectralAverage",
                     Thickness=0.003,
                     Solar_Transmittance_at_Normal_Incidence=0.837,
                     Front_Side_Solar_Reflectance_at_Normal_Incidence=0.075,
                     Back_Side_Solar_Reflectance_at_Normal_Incidence=0.075,
                     Visible_Transmittance_at_Normal_Incidence=0.898,
                     Front_Side_Visible_Reflectance_at_Normal_Incidence=0.081,
                     Back_Side_Visible_Reflectance_at_Normal_Incidence=0.081,
                     Infrared_Transmittance_at_Normal_Incidence=0,
                     Front_Side_Infrared_Hemispherical_Emissivity=0.84,
                     Back_Side_Infrared_Hemispherical_Emissivity=0.84,
                     Conductivity=0.9)

    # Define constructions with multiple layers, from outside to inside
    constructions = {
        "Floor_Construction": ["Concrete", "Insulation", "Concrete"],
        "Roof_Construction": ["Concrete", "Insulation", "Concrete"],
        "Wall_Construction": ["Brick", "Insulation", "Concrete"],
        "Window_Construction": ["ClearGlass"]
    }
    
    # Add constructions to the IDF with multiple layers, the layer order is like: Outside_Layer, Layer_2, Layer_3, ...
    for name, layers in constructions.items():
        construction = idf.newidfobject("CONSTRUCTION", Name=name)
        for i, layer in enumerate(layers):
            if i == 0:
                construction.Outside_Layer = layer
            else:
                setattr(construction, f"Layer_{i+1}", layer)

def add_airflow_network(idf, cp_data, wind_angles, length, width, height, facades):
    """
    Add an airflow network to the IDF model, accounting for multiple facade strips.
    
    Args:
    idf (IDF): The IDF model object.
    cp_values (dict): Dictionary of Cp values.
    wind_angles (list): List of wind angles.
    length (float): Length of the building.
    width (float): Width of the building.
    height (float): Height of the building.
    facades (list): List of facade ordered clockwise from upper right vertex, encapsulating the geoinformation of the starting and ending points of each facade.
    """

    # Step 1: Set up AirflowNetwork:SimulationControl
    sim_control = idf.newidfobject("AIRFLOWNETWORK:SIMULATIONCONTROL")
    sim_control.Name = "AFN Simulation Control"
    sim_control.AirflowNetwork_Control = "MultizoneWithoutDistribution"
    sim_control.Wind_Pressure_Coefficient_Type = "Input"
    sim_control.Wind_Pressure_Coefficient_Type = "Input"
    sim_control.Height_Selection_for_Local_Wind_Pressure_Calculation = "ExternalNode"
    
    # Step 2: Create AirflowNetwork:MultiZone:Zone for the main zone
    zone_afn = idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:ZONE")
    zone_afn.Zone_Name = "Shoebox Zone"
    
    # Step 3: Create AirflowNetwork:MultiZone:WindPressureCoefficientArray
    wpc_array = idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:WINDPRESSURECOEFFICIENTARRAY")
    wpc_array.Name = "WPCArray"
    wpc_array.Name = "WPCArray"
    for i, angle in enumerate(wind_angles, start=1):
        setattr(wpc_array, f"Wind_Direction_{i}", angle)
    
    # Step 4: Create external nodes and WPC values (Cp)
    external_nodes = {0: [], 1: [], 2: [], 3: []}
    
    for _, row in cp_data.iterrows():
        facade_index = int(row['Facade'])  # This is already 0, 1, 2, or 3
        rel_height = row['Relative_Height']
        rel_width = row['Relative_Horizontal_Position']
        
        # Calculate actual height and horizontal position
        actual_height = row['Actual_Height']
        horizontal_pos = row['Horizontal_Position']
        
        # Create the external node
        ext_node = idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:EXTERNALNODE")
        ext_node.Name = f"Facade{facade_index}_Node_{rel_height:.2f}_{rel_width:.2f}"
        ext_node.External_Node_Height = actual_height
        external_nodes[facade_index].append(ext_node.Name)
        
        # Create Wind Pressure Coefficient Values
        wpc_values = idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:WINDPRESSURECOEFFICIENTVALUES")
        wpc_values.Name = f"Facade{facade_index}_WPCValues_{rel_height:.2f}_{rel_width:.2f}"
        wpc_values.AirflowNetworkMultiZoneWindPressureCoefficientArray_Name = "WPCArray"
        
        for j, angle in enumerate(wind_angles, start=1):
            cp_value = row[f'Cp_{angle}']
            setattr(wpc_values, f"Wind_Pressure_Coefficient_Value_{j}", cp_value)
        
        # Link the Cp values to the external node
        ext_node.Wind_Pressure_Coefficient_Curve_Name = wpc_values.Name
        
    # Step 5: Create surfaces for AirflowNetwork (wall strips only!)
    local_facades = calculate_local_coordinates(facades)

    # The third value is the offset (0 for South/West, length for East, width for North)
    facade_dimensions = {
        0: (width, height, length),  # First facade (more vertical, likely east-facing)
        1: (length, height, 0),      # Second facade (more horizontal, likely south-facing)
        2: (width, height, 0),       # Third facade (more vertical, likely west-facing)
        3: (length, height, width)   # Fourth facade (more horizontal, likely north-facing)
    }
    # Determine the number of strips based on the data
    num_strips = cp_data['Strip'].max()

    # This loop iterates over each facade, using the local coordinates
    for facade_index, (facade_length, facade_height, _) in facade_dimensions.items():
        start, end = local_facades[facade_index]
        
        # Calculate facade unit vector
        facade_vector = [end[0] - start[0], end[1] - start[1]]
        facade_length = np.sqrt(facade_vector[0]**2 + facade_vector[1]**2)
        facade_unit_vector = [v / facade_length for v in facade_vector]
        
        # Calculates the width of each strip
        strip_width = facade_length / num_strips
        
        # Create strips for the current facade
        for i in range(num_strips):
            surface = idf.newidfobject("BUILDINGSURFACE:DETAILED")
            surface.Name = f"FACADE_{facade_index}_STRIP_{i+1}"
            surface.Surface_Type = "Wall"
            surface.Construction_Name = "WALL_CONSTRUCTION"
            surface.Zone_Name = "Shoebox Zone"
            surface.Outside_Boundary_Condition = "Outdoors"
            surface.Sun_Exposure = "SunExposed"
            surface.Wind_Exposure = "WindExposed"
            surface.View_Factor_to_Ground = 'autocalculate'
            surface.Number_of_Vertices = 4
            
            # Calculate vertices for the strip using local coordinates
            strip_start = [
                start[0] + i * strip_width * facade_unit_vector[0],
                start[1] + i * strip_width * facade_unit_vector[1]
            ]
            strip_end = [
                start[0] + (i + 1) * strip_width * facade_unit_vector[0],
                start[1] + (i + 1) * strip_width * facade_unit_vector[1]
            ]

            # Define vertices (clockwise order, starting from upper-right)
            vertices = [
                [strip_end[0], strip_end[1], height],    # Upper-right
                [strip_end[0], strip_end[1], 0],         # Lower-right
                [strip_start[0], strip_start[1], 0],     # Lower-left
                [strip_start[0], strip_start[1], height] # Upper-left
            ]
            
            for j, (x, y, z) in enumerate(vertices, start=1):
                setattr(surface, f"Vertex_{j}_Xcoordinate", x)
                setattr(surface, f"Vertex_{j}_Ycoordinate", y)
                setattr(surface, f"Vertex_{j}_Zcoordinate", z)
            
            # Create AirflowNetwork:MultiZone:Surface for each strip
            afn_surface = idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:SURFACE")
            afn_surface.Surface_Name = surface.Name
            afn_surface.Leakage_Component_Name = "Wall Crack"
            afn_surface.External_Node_Name = external_nodes[facade_index][i]

    # Step 6: Create a simple crack component
    crack = idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:SURFACE:CRACK")
    crack.Name = "Wall Crack"
    # We specify the air mass flow coefficient and exponent for the crack.
    crack.Air_Mass_Flow_Coefficient_at_Reference_Conditions = 0.01
    crack.Air_Mass_Flow_Exponent = 0.65

    # Step 7: Add reference crack conditions
    idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:REFERENCECRACKCONDITIONS",
                        Name="ReferenceCrackConditions",
                        Reference_Temperature=20.0,
                        Reference_Barometric_Pressure=101325,
                        Reference_Humidity_Ratio=0.0)
    

def generate_obj_file(idf, output_path):
    vertices = []
    faces = []
    vertex_count = 0

    for surface in idf.idfobjects["BUILDINGSURFACE:DETAILED"]:
        surface_vertices = []
        for i in range(1, surface.Number_of_Vertices + 1):
            x = getattr(surface, f"Vertex_{i}_Xcoordinate")
            y = getattr(surface, f"Vertex_{i}_Ycoordinate")
            z = getattr(surface, f"Vertex_{i}_Zcoordinate")
            vertices.append(f"v {x} {y} {z}")
            surface_vertices.append(vertex_count + i)
        vertex_count += surface.Number_of_Vertices
        faces.append(f"f {' '.join(map(str, surface_vertices))}")

    with open(output_path, 'w') as f:
        f.write("\n".join(vertices))
        f.write("\n")
        f.write("\n".join(faces))

    # print(f"OBJ file generated: {output_path}")

def create_and_simulate_building_model(
    energyplus_path,
    output_directory,
    unique_id,
    length,
    width,
    height,
    reorganized_cp_data,
    wind_angles,
    facades,
    run_simulation=False,
    epw_path=None
):
    # Set EnergyPlus idd file path
    IDF.setiddname(os.path.join(energyplus_path, "Energy+.idd"))

    # Set the path for our IDF file
    output_idf = os.path.join(output_directory, "building_model.idf")

    # Create a minimal IDF file with version
    with open(output_idf, 'w') as f:
        f.write("Version,\n 24.1;")

    # Now open the minimal IDF file
    idf = IDF(output_idf)

    # Create constructions
    create_constructions(idf)

    # Create a minimal model
    create_minimal_model(idf)

    # Add airflow network with calculated Cp values
    add_airflow_network(idf, reorganized_cp_data, wind_angles, length, width, height, facades)

    # Generate OBJ file
    obj_path = os.path.join(output_directory, "building_model.obj")
    generate_obj_file(idf, obj_path)

    # Save the IDF file
    idf.save()
    # print(f"IDF file saved for building {unique_id}: {output_idf}")

    # Run the simulation if required
    if run_simulation:
        if epw_path is None:
            raise ValueError("EPW file path is required for simulation.")
        # Run the simulation
        idf = IDF(output_idf, epw_path)
        idf.run(output_directory=output_directory, readvars=True, expandobjects=True)
    #     print(f"Simulation completed for building {unique_id}. Results saved in: {output_directory}")
    # else:
    #     print(f"Simulation skipped for building {unique_id}. IDF file and 3D model created.")

    return output_idf, obj_path

# kind of template, we can update different parameters in this function to create different templates
def create_minimal_model(idf):
    # SimulationControl
    idf.newidfobject("SIMULATIONCONTROL",
                     Do_Zone_Sizing_Calculation="Yes",
                     Do_System_Sizing_Calculation="No",
                     Do_Plant_Sizing_Calculation="No",
                     Run_Simulation_for_Sizing_Periods="Yes",
                     Run_Simulation_for_Weather_File_Run_Periods="Yes")
    
    idf.newidfobject("SIZING:ZONE",
                    Zone_or_ZoneList_Name="Shoebox Zone",
                    Zone_Cooling_Design_Supply_Air_Temperature=14.0,  # Standard cooling supply temp
                    Zone_Heating_Design_Supply_Air_Temperature=35.0,  # Standard heating supply temp
                    Zone_Cooling_Design_Supply_Air_Humidity_Ratio=0.008,  # Standard humidity ratio
                    Zone_Heating_Design_Supply_Air_Humidity_Ratio=0.008,
                    Cooling_Design_Air_Flow_Method="DesignDay",
                    Heating_Design_Air_Flow_Method="DesignDay")

    # Add Site:GroundTemperature:BuildingSurface object
    ground_temp = idf.newidfobject("SITE:GROUNDTEMPERATURE:BUILDINGSURFACE")
    ground_temp.January_Ground_Temperature = 18.0
    ground_temp.February_Ground_Temperature = 18.0
    ground_temp.March_Ground_Temperature = 18.0
    ground_temp.April_Ground_Temperature = 18.0
    ground_temp.May_Ground_Temperature = 18.0
    ground_temp.June_Ground_Temperature = 18.0
    ground_temp.July_Ground_Temperature = 18.0
    ground_temp.August_Ground_Temperature = 18.0
    ground_temp.September_Ground_Temperature = 18.0
    ground_temp.October_Ground_Temperature = 18.0
    ground_temp.November_Ground_Temperature = 18.0
    ground_temp.December_Ground_Temperature = 18.0

    # Building
    idf.newidfobject("BUILDING",
                     Name="Shoebox",
                     North_Axis=0.0,
                     Terrain="Suburbs",
                     Solar_Distribution="FullExterior",
                     Maximum_Number_of_Warmup_Days=25)

    # GlobalGeometryRules, using UpperRightCorner and Clockwise to match the facade coordinates
    idf.newidfobject("GLOBALGEOMETRYRULES",
                     Starting_Vertex_Position="UpperRightCorner",
                     Vertex_Entry_Direction="Clockwise",
                     Coordinate_System="World")

    # RunPeriod
    idf.newidfobject("RUNPERIOD",
                     Name="Annual Run",
                     Begin_Month=1,
                     Begin_Day_of_Month=1,
                     End_Month=12,
                     End_Day_of_Month=31)

    # Timestep
    idf.newidfobject("TIMESTEP", Number_of_Timesteps_per_Hour=4)

    # Create a basic zone
    zone = idf.newidfobject("ZONE", Name="Shoebox Zone")

    # Simple HVAC
    idf.newidfobject("HVACTEMPLATE:THERMOSTAT",
                     Name="Simple Thermostat",
                     Heating_Setpoint_Schedule_Name="Heating Setpoint Schedule",
                     Cooling_Setpoint_Schedule_Name="Cooling Setpoint Schedule")

    idf.newidfobject("HVACTEMPLATE:ZONE:IDEALLOADSAIRSYSTEM",
                     Zone_Name=zone.Name,
                     Template_Thermostat_Name="Simple Thermostat")

    # Simple Schedules
    idf.newidfobject("SCHEDULE:CONSTANT",
                     Name="Heating Setpoint Schedule",
                     Schedule_Type_Limits_Name="Temperature_self",
                     Hourly_Value=21.0)

    idf.newidfobject("SCHEDULE:CONSTANT",
                     Name="Cooling Setpoint Schedule",
                     Schedule_Type_Limits_Name="Temperature_self",
                     Hourly_Value=25.0)

    idf.newidfobject("SCHEDULETYPELIMITS",
                     Name="Temperature_self", # to be differentiated from the default "Temperature" schedule type limits parsed from the template
                     Lower_Limit_Value=0,
                     Upper_Limit_Value=100,
                     Numeric_Type="CONTINUOUS",
                     Unit_Type="Temperature")
    
    # Add output variables, check .rdd file for all possible variables
    for var in ["Site Outdoor Air Drybulb Temperature", "Zone Air Temperature",
                "Zone Ideal Loads Zone Total Cooling Energy", "Zone Ideal Loads Zone Total Heating Energy",
                "AFN Node Temperature", "AFN Node Humidity Ratio", "AFN Node Wind Pressure", "AFN Linkage Node 1 to Node 2 Mass Flow Rate",
                "AFN Linkage Node 2 to Node 1 Mass Flow Rate", "AFN Linkage Node 1 to Node 2 Pressure Difference",
                "Zone Electric Equipment Electricity Energy",
                "Zone Ideal Loads Supply Air Total Cooling Energy",
                "Zone Ideal Loads Supply Air Total Heating Energy",
                "Zone Lights Electricity Energy",
                "Zone Other Equipment Lost Heat Energy",
                "Zone Other Equipment Total Heating Energy",
                "Zone Ventilation Fan Electricity Energy",
                "Zone People Total Heating Energy",
                ]:
        idf.newidfobject("OUTPUT:VARIABLE",
                         Key_Value="*",
                         Variable_Name=var,
                         Reporting_Frequency="Hourly")

    # Add summary reports
    idf.newidfobject("OUTPUT:TABLE:SUMMARYREPORTS",
                    Report_1_Name="AllSummary")
    
    # Add output control (HTML), csv if Column_Separator="COMMA"
    idf.newidfobject("OUTPUTCONTROL:TABLE:STYLE",
                    Column_Separator="HTML",
                    Unit_Conversion="JtoKWH")
    
    # Add SQL output with explicit options
    idf.newidfobject("OUTPUT:SQLITE",
                    Option_Type="SimpleAndTabular")
    
    # Add variable dictionary to output all possible variables in rdd file
    idf.newidfobject("OUTPUT:VARIABLEDICTIONARY")
    
    # Add DXF output control
    idf.newidfobject("OUTPUT:SURFACES:DRAWING",
                     Report_Type="DXF",
                     Report_Specifications_1="Triangulate3DFace",
                     Report_Specifications_2="UseAdjacencies")

def add_design_days_from_ddy(idf, ddy_path):
    """
    Extract and add heating (99.6%) and cooling (0.4%) design days from DDY file to IDF.
    Works with both simple and complex formats.
    
    Args:
        idf (IDF): Target IDF object to add design days to
        ddy_path (str): Path to the DDY file
        
    Returns:
        None
    
    Raises:
        ValueError: If exactly two design days cannot be found
    """
    # Load the DDY file
    ddy_idf = IDF(ddy_path)
    
    # Get all design day objects
    design_days = ddy_idf.idfobjects["SIZINGPERIOD:DESIGNDAY"]
    
    # Initialize design days
    heating_day = None
    cooling_day = None
    
    for dd in design_days:
        name = dd.Name.lower()
        
        # Simple format patterns, future climate derived using ladybug
        if "heating design day 99.6% condns db" in name:
            heating_day = dd
        elif "cooling design day 0.4% condns db=>mwb" in name:
            cooling_day = dd
            
        # Complex format patterns, current climate, downloaded from EnergyPlus
        elif "ann htg 99.6% condns db" in name:
            heating_day = dd
        elif "ann clg .4% condns db=>mwb" in name:
            cooling_day = dd
    
    # Check if we found both days
    if not (heating_day and cooling_day):
        raise ValueError("Could not extract exactly two design days.")
            
    # Add heating design day
    heating_dd = idf.newidfobject("SIZINGPERIOD:DESIGNDAY")
    for field in heating_day.fieldnames:
        setattr(heating_dd, field, getattr(heating_day, field))
        
    # Add cooling design day  
    cooling_dd = idf.newidfobject("SIZINGPERIOD:DESIGNDAY") 
    for field in cooling_day.fieldnames:
        setattr(cooling_dd, field, getattr(cooling_day, field))

"---------------------------------------------"
'''segments simulation related functions'''

def add_window_to_surface(idf, surface, window_to_wall_ratio_dict, segment_data):
    """
    Add a window to the given surface with the specified window-to-wall ratio.

    Args:
    idf: The IDF object
    surface: The surface object to add the window to
    window_to_wall_ratio_dict: The ratio of window area to wall area
    segment_data: The segment data for the surface
    
    Returns:
    window: The created window object
    """

    # Get the appropriate window-to-wall ratio based on building class
    building_class = segment_data["Class Name"]
    # Use the corresponding ratio
    wwr = window_to_wall_ratio_dict.get(building_class) 

    # Extract surface vertices
    vertices = [np.array([getattr(surface, f"Vertex_{i}_Xcoordinate"),
                          getattr(surface, f"Vertex_{i}_Ycoordinate"),
                          getattr(surface, f"Vertex_{i}_Zcoordinate")])
                for i in range(1, surface.Number_of_Vertices + 1)]

    # Calculate actual width and height of the surface
    v1 = vertices[1] - vertices[0]
    v2 = vertices[3] - vertices[0]
    width = np.linalg.norm(v1)
    height = np.linalg.norm(v2)

    # We calculate a scale_factor as the square root of the window_to_wall_ratio_dict. This is because we're scaling both 
    # dimensions (width and height), and area scales with the square of linear dimensions.
    scale_factor = wwr ** 0.5
    # We then apply this scale_factor to both the width and height of the wall to get the window dimensions.
    window_width = width * scale_factor
    window_height = height * scale_factor

    # Calculate window position (centered on the wall)
    # The window vertices are calculated using the correct orientation vectors (v1_unit and v2_unit), ensuring the window aligns properly with the surface.
    center = np.mean(vertices, axis=0)
    v1_unit = v1 / width
    v2_unit = v2 / height

    # Calculate window vertices in the same order as the wall vertices
    window_vertices = [
        center - (window_width/2)*v1_unit - (window_height/2)*v2_unit,
        center + (window_width/2)*v1_unit - (window_height/2)*v2_unit,
        center + (window_width/2)*v1_unit + (window_height/2)*v2_unit,
        center - (window_width/2)*v1_unit + (window_height/2)*v2_unit
    ]

    # Create window surface
    window = idf.newidfobject("FENESTRATIONSURFACE:DETAILED")
    window.Name = f"{surface.Name}_Window"
    window.Surface_Type = "Window"
    window.Construction_Name = "Window_Construction"
    window.Building_Surface_Name = surface.Name
    window.Number_of_Vertices = 4

    # Assign coordinates to window vertices
    for i, vertex in enumerate(window_vertices, start=1):
        setattr(window, f"Vertex_{i}_Xcoordinate", vertex[0])
        setattr(window, f"Vertex_{i}_Ycoordinate", vertex[1])
        setattr(window, f"Vertex_{i}_Zcoordinate", vertex[2])

    return window

def add_solar_screen(idf, surface, segment_data):
    """
    Add a solar screen to a surface with transmittance based on solar potential.
    
    Args:
        idf: The IDF object
        surface: The surface object to add the screen to
        segment_data: Dictionary/Series containing segment data including Solar_Potential (%)
    
    Returns:
        shading: The created shading object
    """
    # Get solar potential and convert to transmittance (90% potential = 0.9 transmittance)
    solar_potential = segment_data["Solar_Potential (%)"] / 100.0
    
    # Create schedule type limits for transmittance
    schedule_limits = idf.newidfobject(
        "ScheduleTypeLimits",
        Name="SolarFraction",
        Lower_Limit_Value=0.0,
        Upper_Limit_Value=1.0,
        Numeric_Type="Continuous",
        Unit_Type="Dimensionless"
    )
    # Create constant schedule for transmittance
    # Solar Potential 100% → transmittance 1.0 (both mean all solar gets through)
    # Solar Potential 0% → transmittance 0.0 (both mean no solar gets through)
    schedule_name = f"SolarSchedule_{surface.Name}"
    schedule = idf.newidfobject(
        "Schedule:Constant",
        Name=schedule_name,
        Schedule_Type_Limits_Name="SolarFraction",
        Hourly_Value=solar_potential # implementing the solar potential as constant transmittance for permanent shading
    )
    
    # Calculate surface normal vector
    # Get three points to define the surface plane
    p1 = np.array([getattr(surface, f"Vertex_1_Xcoordinate"),
                   getattr(surface, f"Vertex_1_Ycoordinate"),
                   getattr(surface, f"Vertex_1_Zcoordinate")])
    p2 = np.array([getattr(surface, f"Vertex_2_Xcoordinate"),
                   getattr(surface, f"Vertex_2_Ycoordinate"),
                   getattr(surface, f"Vertex_2_Zcoordinate")])
    p3 = np.array([getattr(surface, f"Vertex_3_Xcoordinate"),
                   getattr(surface, f"Vertex_3_Ycoordinate"),
                   getattr(surface, f"Vertex_3_Zcoordinate")])
    
    # Calculate vectors along the surface
    v1 = p2 - p1
    v2 = p3 - p1
    
    # Calculate normal vector using cross product
    # Add minus sign to point outward since vertices are clockwise from outside
    normal = -np.cross(v1, v2)
    # Normalize the vector
    normal = normal / np.linalg.norm(normal)
    
    # Create shading surface
    shading = idf.newidfobject("Shading:Building:Detailed")
    shading.Name = f"solarScreen_{surface.Name}"
    shading.Transmittance_Schedule_Name = schedule_name
    shading.Number_of_Vertices = surface.Number_of_Vertices
    
    # Offset distance (1mm)
    offset = 0.001
    
    # Copy vertices from the wall to the shading surface with offset along normal
    for i in range(1, surface.Number_of_Vertices + 1):
        original_point = np.array([
            getattr(surface, f"Vertex_{i}_Xcoordinate"),
            getattr(surface, f"Vertex_{i}_Ycoordinate"),
            getattr(surface, f"Vertex_{i}_Zcoordinate")
        ])
        
        # Offset point along normal vector
        offset_point = original_point + normal * offset
        
        setattr(shading, f"Vertex_{i}_Xcoordinate", offset_point[0])
        setattr(shading, f"Vertex_{i}_Ycoordinate", offset_point[1])
        setattr(shading, f"Vertex_{i}_Zcoordinate", offset_point[2])
    
    return shading

def calculate_surface_parts(coords, exposed_ratio):
    """
    Calculate coordinates for upper adiabatic, exposed, and lower adiabatic parts of a surface.
    
    Args:
    coords: List of coordinates defining the surface
    exposed_ratio: Ratio of the surface that is exposed (0 to 1)
    
    Returns:
    tuple: (upper_adiabatic_coords, exposed_coords, lower_adiabatic_coords)
    """
    vertices = [np.array(coord) for coord in coords]
    v1 = vertices[1] - vertices[0]
    v2 = vertices[3] - vertices[0]
    
    width = np.linalg.norm(v1)
    height = np.linalg.norm(v2)
    
    exposed_height = height * exposed_ratio
    
    center = np.mean(vertices, axis=0)
    v1_unit = v1 / width
    v2_unit = v2 / height
    
    # Calculate exposed portion coordinates
    exposed_coords = [
        center - (width/2)*v1_unit - (exposed_height/2)*v2_unit,
        center + (width/2)*v1_unit - (exposed_height/2)*v2_unit,
        center + (width/2)*v1_unit + (exposed_height/2)*v2_unit,
        center - (width/2)*v1_unit + (exposed_height/2)*v2_unit
    ]
    
    # Calculate upper adiabatic portion coordinates
    upper_adiabatic_coords = [
        vertices[0],
        vertices[1],
        exposed_coords[1],
        exposed_coords[0]
    ]
    
    # Calculate lower adiabatic portion coordinates
    lower_adiabatic_coords = [
        exposed_coords[3],
        exposed_coords[2],
        vertices[2],
        vertices[3]
    ]
    
    return (
        [coord.tolist() for coord in upper_adiabatic_coords],
        [coord.tolist() for coord in exposed_coords],
        [coord.tolist() for coord in lower_adiabatic_coords]
    )


# Function to apply rotation to a surface vertices
def rotate_coordinates(coords, rotation_angle):
    """
    Rotate coordinates around the z-axis.
    
    Args:
    coords: List of (x, y, z) coordinates
    rotation_angle: Angle in degrees
    
    Returns:
    List of rotated coordinates
    """
    theta = np.radians(rotation_angle)
    rotation_matrix = np.array([
        [np.cos(theta), -np.sin(theta), 0],
        [np.sin(theta), np.cos(theta), 0],
        [0, 0, 1]
    ])
    
    rotated_coords = []
    for x, y, z in coords:
        rotated = np.dot(rotation_matrix, np.array([x, y, z]))
        rotated_coords.append(tuple(rotated))
    
    return rotated_coords


def add_airflow_network_segment(idf, segment_data, window_to_wall_ratio_dict, include_ventilation, building_quality, crack_values):
    """
    Add an airflow network to the IDF model for a single segment, the outer facade only.
    In summary, this function sets up a detailed airflow network for a single building segment. It creates surfaces for each wall, 
    sets up external nodes to the mid point of outer facade, assigns wind pressure coefficients based on the input data, 
    and sets up air leakage paths. This allows EnergyPlus to simulate airflow through the building segment based on wind pressures and indoor-outdoor pressure differences.

    """

    # Step 1: Set up AirflowNetwork:SimulationControl
    sim_control = idf.newidfobject("AIRFLOWNETWORK:SIMULATIONCONTROL")
    sim_control.Name = "AFN Simulation Control"
    # "MultizoneWithoutDistribution" means we're modeling multizone airflow without an HVAC distribution system.
    sim_control.AirflowNetwork_Control = "MultizoneWithoutDistribution"
    # "Input" for Wind_Pressure_Coefficient_Type means we'll provide our own wind pressure coefficients.
    sim_control.Wind_Pressure_Coefficient_Type = "Input"
    # "ExternalNode" for Height_Selection means we'll specify heights for each external node.
    sim_control.Height_Selection_for_Local_Wind_Pressure_Calculation = "ExternalNode"
    
    # Step 2: Create AirflowNetwork:MultiZone:Zone for the main zone
    zone_afn = idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:ZONE")
    zone_afn.Zone_Name = "Shoebox Zone"

    # Step 3: Create AirflowNetwork:MultiZone:WindPressureCoefficientArray
    wpc_array = idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:WINDPRESSURECOEFFICIENTARRAY")
    wpc_array.Name = "WPCArray"

    # Extract wind angles from column names
    wind_angles = [int(col.split('_')[1]) for col in segment_data.index if col.startswith('Cp_')]
    for i, angle in enumerate(wind_angles, start=1):
        setattr(wpc_array, f"Wind_Direction_{i}", angle)

    # Calculate exposed areas for each surface type
    building_height = segment_data['Building Height']
    facade_length = segment_data['Facade Length']
    perpendicular_length = segment_data['Perpendicular Length']
    segment_height = segment_data['Segment Height']
    segment_length = segment_data['Segment Length']
    segment_width = segment_data['Perpendicular Length'] / 2  # Half of the building width

    # Calculate number of horizontal and vertical strips
    num_horizontal_strips = round(building_height / segment_height)
    num_vertical_strips = round(facade_length / segment_length)

    # Define coordinates for all surfaces (floor, roof, and walls)
    surface_coords = {
        # Create Floor
        # Viewed from outside (below the zone)
        "FLOOR_LOCAL": [
            (0, segment_width, 0),    # Upper-right corner when viewed from below
            (0, 0, 0),        # Lower-right corner
            (segment_length, 0, 0),   # Lower-left corner
            (segment_length, segment_width, 0) # Upper-left corner
        ],
        # Create Ceiling
        # Viewed from outside (above the zone)
        "ROOF_LOCAL": [
            (segment_length, segment_width, segment_height),  # Upper-right corner when viewed from above
            (segment_length, 0, segment_height),      # Lower-right corner
            (0, 0, segment_height),           # Lower-left corner
            (0, segment_width, segment_height)        # Upper-left corner
        ],
        "WALL_0_LOCAL": [  # Wall 0 (First segment, more vertical, potentially east-facing in local system but not necessarily perfect cardinal direction)
            (segment_length, segment_width, segment_height),  # Upper-right
            (segment_length, segment_width, 0),       # Lower-right
            (segment_length, 0, 0),           # Lower-left
            (segment_length, 0, segment_height)       # Upper-left
        ],
        "WALL_1_LOCAL": [  # Wall 1 (Second segment, more horizontal, potentially south-facing in local system but not necessarily perfect cardinal direction)
            (segment_length, 0, segment_height),    # Upper-right
            (segment_length, 0, 0),         # Lower-right
            (0, 0, 0),              # Lower-left
            (0, 0, segment_height)          # Upper-left
        ],
        "WALL_2_LOCAL": [  # Wall 2 (Third segment, more vertical, potentially west-facing in local system but not necessarily perfect cardinal direction)
            (0, 0, segment_height),         # Upper-right
            (0, 0, 0),              # Lower-right
            (0, segment_width, 0),          # Lower-left
            (0, segment_width, segment_height)      # Upper-left
        ],
        "WALL_3_LOCAL": [  # Wall 3 (Fourth segment, more horizontal, potentially north-facing in local system but not necessarily perfect cardinal direction)
            (0, segment_width, segment_height),     # Upper-right
            (0, segment_width, 0),          # Lower-right
            (segment_length, segment_width, 0),     # Lower-left
            (segment_length, segment_width, segment_height) # Upper-left
        ]
    }

    # WALL_1_LOCAL is always the outer wall in the local coordinate system when we start from upper right corner and move clockwise
    outer_wall_name = "WALL_1_LOCAL"

    # Define exposed ratios for each surface type
    exposed_ratios = {
        "WALL_1_LOCAL": 1.0,  # Outer wall, fully exposed
        "WALL_0_LOCAL": 1 / num_vertical_strips, # perpendicular wall, 1/num_vertical_strips exposed
        "WALL_2_LOCAL": 1 / num_vertical_strips, # perpendicular wall, 1/num_vertical_strips exposed
        "WALL_3_LOCAL": 0.5,  # parallel to the outer facade, half exposed, because considering half of the building width
        "ROOF_LOCAL": 1 / num_horizontal_strips, # horizontal surfacaes, 1/num_horizontal_strips
        "FLOOR_LOCAL": 1 / num_horizontal_strips # horizontal surfacaes, 1/num_horizontal_strips
    }

    # global coordinates alignment (from local -> global), ideally four facades after rotation should form a complete building storey
    facade_index = segment_data['Facade_Index']
    rotation = (facade_index - 1) * 90  # degrees

    # Step 4: Create surfaces, external nodes, and Cp values for external and internal wall segment
    for surface_name, coords in surface_coords.items():
        exposed_ratio = exposed_ratios[surface_name]

        # Rotate coordinates before creating surfaces
        rotated_coords = rotate_coordinates(coords, rotation)

        if surface_name == "FLOOR_LOCAL":
            upper_adiabatic, ground, lower_adiabatic = calculate_surface_parts(rotated_coords, exposed_ratio)

            upper_adiabatic_floor = create_surface(idf, f"{surface_name}_UPPER_ADIABATIC", upper_adiabatic, "Shoebox Zone", "Adiabatic", "FLOOR_CONSTRUCTION")

            # ground surface
            surface = create_surface(idf, f"{surface_name}_GROUND", ground, "Shoebox Zone", "Ground", "FLOOR_CONSTRUCTION")

            lower_adiabatic_floor = create_surface(idf, f"{surface_name}_LOWER_ADIABATIC", lower_adiabatic, "Shoebox Zone", "Adiabatic", "FLOOR_CONSTRUCTION")
            continue
        
        elif surface_name == "ROOF_LOCAL":
            upper_adiabatic, exposed, lower_adiabatic = calculate_surface_parts(rotated_coords, exposed_ratio)

            upper_adiabatic_roof = create_surface(idf, f"{surface_name}_UPPER_ADIABATIC", upper_adiabatic, "Shoebox Zone", "Adiabatic", "ROOF_CONSTRUCTION")

            # exposed roof surface
            surface = create_surface(idf, f"{surface_name}_EXPOSED", exposed, "Shoebox Zone", "Outdoors", "ROOF_CONSTRUCTION")

            lower_adiabatic_roof = create_surface(idf, f"{surface_name}_LOWER_ADIABATIC", lower_adiabatic, "Shoebox Zone", "Adiabatic", "ROOF_CONSTRUCTION")
        
        elif surface_name == outer_wall_name: # Outer wall, all outdoor condition, no adiabatic parts
            surface = create_surface(idf, surface_name, rotated_coords, "Shoebox Zone", "Outdoors", "WALL_CONSTRUCTION")
            # Add window on the outer wall as subsurface since it is fenestration
            window = add_window_to_surface(idf, surface, window_to_wall_ratio_dict, segment_data)
            # Add solar screen to the outer wall to emulate shading
            screen = add_solar_screen(idf, surface, segment_data)

        else:  # Inner walls
            upper_adiabatic, exposed, lower_adiabatic = calculate_surface_parts(rotated_coords, exposed_ratio)

            upper_adiabatic_wall = create_surface(idf, f"{surface_name}_UPPER_ADIABATIC", upper_adiabatic, "Shoebox Zone", "Adiabatic", "WALL_CONSTRUCTION")

            # exposed wall part
            surface = create_surface(idf, f"{surface_name}_EXPOSED", exposed, "Shoebox Zone", "Outdoors", "WALL_CONSTRUCTION")

            lower_adiabatic_wall = create_surface(idf, f"{surface_name}_LOWER_ADIABATIC", lower_adiabatic, "Shoebox Zone", "Adiabatic", "WALL_CONSTRUCTION")

        # Create external node for all exposed part of surfaces except floor, because floor is not exposed to outdoor environment
        ext_node = idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:EXTERNALNODE")
        ext_node.Name = f"External_Node_{surface_name}"
        ext_node.External_Node_Height = segment_height / 2 if surface_name.startswith("WALL") else segment_height

        # We create AirflowNetwork:MultiZone:Surface objects for all exposed part of surfaces except floor, not just the outer wall. This ensures that 
        # all exposed part of surfaces participate in the airflow network calculations.
        afn_surface = idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:SURFACE")
        afn_surface.Surface_Name = surface.Name
        # We assign the external node name to all exposed part of surfaces except the floor, which is not exposed to the outdoor environment.
        afn_surface.External_Node_Name = ext_node.Name  # Assign the external node name
        
        # We still only assign Cp values for the outer wall. This maintains the correct wind pressure effects on the segment.
        if surface_name == outer_wall_name:
            # The outer wall should have a leakage component to represent air exchange with the outside environment.
            afn_surface.Leakage_Component_Name = "Outer Wall Crack"

            # Create AirflowNetwork:MultiZone:Surface for the window
            window_afn = idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:SURFACE")
            window_afn.Surface_Name = window.Name
            window_afn.External_Node_Name = ext_node.Name
            window_afn.Leakage_Component_Name = "Window Crack"
        
            # Create Wind Pressure Coefficient Values
            # This creates an object to hold wind pressure coefficient values for outer wall. 
            wpc_values = idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:WINDPRESSURECOEFFICIENTVALUES")
            wpc_values.Name = f"WPCValues_{surface_name}"
            wpc_values.AirflowNetworkMultiZoneWindPressureCoefficientArray_Name = "WPCArray"
            for j, angle in enumerate(wind_angles):
                cp_value = segment_data[f'Cp_{angle}']
                setattr(wpc_values, f"Wind_Pressure_Coefficient_Value_{j+1}", cp_value)

            # Link the Cp values to the external node for the outer wall
            ext_node.Wind_Pressure_Coefficient_Curve_Name = wpc_values.Name

        else:
            # For non-outer walls and roof, we now assign a "Internal Wall Crack" leakage component. This satisfies EnergyPlus's requirement for a 
            # leakage component on all surfaces and !!! enable air exchange calculations.!!!
            afn_surface.Leakage_Component_Name = "Internal Wall Crack"

            # Create dummy Wind Pressure Coefficient Values for non-outer walls
            dummy_wpc_values = idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:WINDPRESSURECOEFFICIENTVALUES")
            dummy_wpc_values.Name = f"DummyWPCValues_{surface_name}"
            dummy_wpc_values.AirflowNetworkMultiZoneWindPressureCoefficientArray_Name = "WPCArray"
            # set all Cp values to 0.0 for non-outer walls and roof to minimize their impact on wind-driven airflow.
            for j, angle in enumerate(wind_angles):
                setattr(dummy_wpc_values, f"Wind_Pressure_Coefficient_Value_{j+1}", 0.0) # cp_value = 0.0 for non-outer walls and roof
            
            # Link the dummy Cp values to the external node
            ext_node.Wind_Pressure_Coefficient_Curve_Name = dummy_wpc_values.Name

    # Step 5: Create a simple crack component

    # Validate building quality input
    if building_quality not in crack_values:
        raise ValueError(f"building_quality must be one of {list(crack_values.keys())}")

    # Get the appropriate crack values for the specified building quality
    selected_values = crack_values[building_quality]
    crack = idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:SURFACE:CRACK")
    crack.Name = "Outer Wall Crack"
    # We specify the air mass flow coefficient and exponent for the crack.
    crack.Air_Mass_Flow_Coefficient_at_Reference_Conditions = selected_values["wall"]
    crack.Air_Mass_Flow_Exponent = 0.65
    internal_crack = idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:SURFACE:CRACK")
    if include_ventilation:
        internal_crack.Air_Mass_Flow_Coefficient_at_Reference_Conditions = selected_values["wall"]  # Normal value for ventilation
        internal_crack.Name = "Internal Wall Crack"
    else:
        internal_crack.Air_Mass_Flow_Coefficient_at_Reference_Conditions = 1e-9  # Minimal value for no ventilation
        internal_crack.Name = "Internal Wall Crack"
    internal_crack.Air_Mass_Flow_Exponent = 0.65

    # Add a new crack component for the window
    window_crack = idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:SURFACE:CRACK")
    window_crack.Name = "Window Crack"
    window_crack.Air_Mass_Flow_Coefficient_at_Reference_Conditions = selected_values["window"]
    window_crack.Air_Mass_Flow_Exponent = 0.65

    # Step 6: Add reference crack conditions
    idf.newidfobject("AIRFLOWNETWORK:MULTIZONE:REFERENCECRACKCONDITIONS",
                     Name="ReferenceCrackConditions",
                     Reference_Temperature=20.0,
                     Reference_Barometric_Pressure=101325,
                     Reference_Humidity_Ratio=0.0)

def create_idf_for_segment(segment_folder, output_idf, segment, length, width, height, window_to_wall_ratio_dict, 
                           template_idf_path, class_template_mapping, include_ventilation, building_quality, crack_values, ddy_path):
    # Create a minimal IDF file with version
    with open(output_idf, 'w') as f:
        f.write("Version,\n 24.1;")
    
    # Now open the minimal IDF file
    idf = IDF(output_idf)
    
    # Create temporary constructions, will be updated later for actual values with different pragrmas and climate zones
    # Temporary construction holder with fake values
    # We can link the surfaces to the fake construction as a placeholder to form a complete model and later will update the construction name with the correct one
    create_constructions(idf)
    
    # Create a minimal model
    create_minimal_model(idf)

    # Add design days from DDY file
    add_design_days_from_ddy(idf, ddy_path)
    
    # Add airflow network with calculated Cp values to the outer facade only
    add_airflow_network_segment(idf, segment, window_to_wall_ratio_dict, include_ventilation, building_quality, crack_values)

    # Get the appropriate template based on the segment's class name
    segment_class = segment['Class Name']
    template_file = class_template_mapping.get(segment_class)
    full_template_path = os.path.join(template_idf_path, template_file)
    print(f"\nUsing template {template_file} for segment class {segment_class}")

    # Load the template IDF file for parsing and update the base IDF for various templates
    template_idf = IDF(full_template_path)
    # Parse internal loads and schedules and materials, and constructions
    updated_idf = parse_internal_loads(idf, template_idf)
    updated_idf = parse_schedules(updated_idf, template_idf)
    updated_idf = parse_materials(updated_idf, template_idf)
    updated_idf = parse_constructions(updated_idf, template_idf)
    # Link constructions for surfaces from fake to actual one
    updated_idf = update_constructions(updated_idf, template_idf)
    print("Parsing complete. Updated IDF saved with internal loads, schedules, materials, and constructions.")

    # Generate OBJ file
    obj_path = os.path.join(segment_folder, "segment_model.obj")
    generate_obj_file(updated_idf, obj_path)
    
    return idf

def extract_energy_data(segment_folder):
    html_file = os.path.join(segment_folder, "eplustbl.htm")
    try:
        with open(html_file, 'r') as f:
            soup = BeautifulSoup(f, 'html.parser')
            
            # Initialize results dictionary
            results = {
                'Energy_Per_Area_[kWh/m2]': None,
                'Total_Site_Energy_[kWh]': None,
                # Raw energy values
                'Heating_Energy_[kWh]': None,
                'Cooling_Energy_[kWh]': None,
                'Interior_Lighting_Energy_[kWh]': None,
                'Interior_Equipment_Energy_[kWh]': None,
                # Add peak load metrics to the results dictionary
                'Peak_Cooling_Load_[W]': None,
                'Peak_Heating_Load_[W]': None
            }
            
            # Extract Site and Source Energy data
            energy_header = soup.find('b', text='Site and Source Energy')
            if energy_header:
                energy_table = energy_header.find_next('table')
                if energy_table:
                    rows = energy_table.find_all('tr')
                    for row in rows:
                        cells = row.find_all('td')
                        if len(cells) > 2 and cells[0].text.strip() == 'Total Site Energy':
                            results['Total_Site_Energy_[kWh]'] = float(cells[1].text.strip())
                            results['Energy_Per_Area_[kWh/m2]'] = float(cells[2].text.strip())
            
            # Extract Building Area data
            area_header = soup.find('b', text='Building Area')
            if area_header:
                area_table = area_header.find_next('table')
                if area_table:
                    rows = area_table.find_all('tr')
                    for row in rows:
                        cells = row.find_all('td')
                        if len(cells) > 1 and cells[0].text.strip() == 'Net Conditioned Building Area':
                            results['Net_Conditioned_Area_[m2]'] = float(cells[1].text.strip())
            
            # Extract End Uses data
            end_uses_header = soup.find('b', text='End Uses')
            if end_uses_header:
                end_uses_table = end_uses_header.find_next('table')
                if end_uses_table:
                    rows = end_uses_table.find_all('tr')
                    
                    for row in rows:
                        cells = row.find_all('td')
                        if len(cells) >= 15:  # Updated to check for 15 columns
                            row_name = cells[0].text.strip()
                            
                            if row_name == 'Heating':
                                # or 0 ensures that even if a cell is empty, we'll get 0 instead of an error when converting to float. 
                                # Get District Heating Water value
                                results['Heating_Energy_[kWh]'] = float(cells[12].text.strip() or 0)
                                
                            elif row_name == 'Cooling':
                                # Get District Cooling value
                                results['Cooling_Energy_[kWh]'] = float(cells[11].text.strip() or 0)
                                
                            elif row_name == 'Interior Lighting':
                                # Get Electricity value
                                results['Interior_Lighting_Energy_[kWh]'] = float(cells[1].text.strip() or 0)
                                
                            elif row_name == 'Interior Equipment':
                                # Get Electricity value
                                results['Interior_Equipment_Energy_[kWh]'] = float(cells[1].text.strip() or 0)
            
            # Extract peak cooling load
            cooling_header = soup.find('b', string='Zone Sensible Cooling')
            if cooling_header:
                table = cooling_header.find_next('table')
                if table:
                    # Directly extract the value from the 2nd row, 2th column (Calculated Design Load [W])
                    row = table.find_all('tr')[1]  # Skip the header row
                    cells = row.find_all('td')
                    results['Peak_Cooling_Load_[W]'] = float(cells[1].text.strip())
            
            # Extract peak heating load
            heating_header = soup.find('b', string='Zone Sensible Heating')
            if heating_header:
                table = heating_header.find_next('table')
                if table:
                    # Directly extract the value from the 2nd row, 2th column (Calculated Design Load [W])
                    row = table.find_all('tr')[1]  # Skip the header row
                    cells = row.find_all('td')
                    results['Peak_Heating_Load_[W]'] = float(cells[1].text.strip())
            
            return results
            
    except Exception as e:
        print(f"Error extracting energy data from {html_file}: {str(e)}")
        return results  # Return dictionary with None values if error occurs

def append_metrics_to_shapefile(building_level_data, shapefile_path):
    """
    Append building-level metrics to shapefile geometries based on UniqueID matching 
    and overwrite the original shapefile.
    
    Parameters:
    -----------
    building_level_data : pandas.DataFrame
        DataFrame containing building-level metrics with UniqueID
    shapefile_path : str
        Path to the shapefile (will be overwritten with new metrics)
    
    Returns:
    --------
    None
    """
    print("\nProcessing shapefile and adding building metrics...")
    
    try:
        # Read the shapefile
        gdf = gpd.read_file(shapefile_path)
        
        # Ensure UniqueID exists in the shapefile
        if 'UniqueID' not in gdf.columns:
            raise ValueError("UniqueID column not found in shapefile")
        
        # Create a mapping of old column names to new ones
        column_mapping = {
            'Building Width': 'Width',
            'Building Length': 'Length',
            'Conditioned_Area_[m2](/2)': 'CArea_m2',
            'Building_Energy_[kWh](/2)': 'Energy_kWh',
            'EUI[kWh/m2]': 'EUI',
            'Heating_Intensity_[kWh/m2]': 'Heat_EUI',
            'Cooling_Intensity_[kWh/m2]': 'Cool_EUI',
            'Lighting_Intensity_[kWh/m2]': 'Light_EUI',
            'Equipment_Intensity_[kWh/m2]': 'Equip_EUI',
            'Peak_Cooling_Intensity_[W/m2]': 'PeakC_W/m2',
            'Peak_Heating_Intensity_[W/m2]': 'PeakH_W/m2'
        }
        
        # Select columns for merging (before renaming)
        building_metrics = building_level_data[['UniqueID'] + list(column_mapping.keys())].copy()
        
        # Merge the building metrics with the geodataframe (before renaming)
        gdf = gdf.merge(building_metrics, on='UniqueID', how='left')
        
        # Now rename the columns
        gdf = gdf.rename(columns=column_mapping)
        
        # Overwrite the original shapefile
        gdf.to_file(shapefile_path)
        print(f"Updated shapefile (overwritten): {shapefile_path}")
        
    except Exception as e:
        print(f"Error processing shapefile: {str(e)}")

from matplotlib.ticker import MaxNLocator
def visualize_eui_distribution(building_level_df, num_bins, output_dir=None):
    """Generate stacked EUI distribution visualization showing subcategories."""
    # Define colors for each subcategory
    category_colors = {
        'Heating': 'red',
        'Cooling': 'blue',
        'Lighting': 'yellow',
        'Equipment': 'gray'
    }
    
    # Create visualization directory if saving plots
    if output_dir:
        plot_dir = os.path.join(output_dir, 'eui_distribution_figures')
        os.makedirs(plot_dir, exist_ok=True)
    
    for building_class in sorted(building_level_df['Class Name'].unique()):
        fig, ax = plt.subplots(figsize=(12, 7))
        
        # Set black background
        ax.set_facecolor('black')
        fig.patch.set_facecolor('black')
        
        class_data = building_level_df[building_level_df['Class Name'] == building_class]
        eui_values = class_data['EUI[kWh/m2]']
        n_buildings = len(class_data)
    
        if len(eui_values) == 0:
            print(f"Warning: No valid EUI values for {building_class}")
            plt.close(fig)
            continue
        
        bins = np.linspace(0, max(eui_values) * 1.05 + 1e-6, num_bins + 1)  # Added offset only at upper end
        counts, bins, _ = ax.hist(eui_values, bins=bins)
        ax.clear()

        # For each bin, calculate the proportion of each subcategory
        bin_indices = np.digitize(eui_values, bins, right=True) - 1
        bin_indices[bin_indices == -1] = 0  # Ensure values below the first bin are included
        bin_indices[bin_indices == len(bins) - 1] = len(bins) - 2  # Include values on the last edge

        bottom = np.zeros(len(counts))
        
        for category, color in category_colors.items():
            category_proportions = class_data[f'{category}_Intensity_[kWh/m2]'] / class_data['EUI[kWh/m2]']
            next_counts = np.zeros(len(counts))
            
            # For each bin, calculate the height for this category
            for i in range(len(counts)):
                bin_mask = bin_indices == i
                if np.any(bin_mask):
                    next_counts[i] = counts[i] * np.mean(category_proportions[bin_mask])
            
            ax.bar(bins[:-1], next_counts, width=np.diff(bins)[0],
                  bottom=bottom, alpha=0.7, label=category,
                  color=color, edgecolor='white', linewidth=0.5)
            bottom += next_counts
        
        # Calculate KDE for smooth curve
        if len(eui_values) > 1:
            kde = gaussian_kde(eui_values)
            x_range = np.linspace(0, max(bins), 200)  # Modified: Start x_range from 0
            kde_values = kde(x_range)
            scaling_factor = max(counts) / max(kde_values) if max(kde_values) > 0 else 1
            ax.plot(x_range, kde_values * scaling_factor, '-',
                   color='white', label='Density Curve',
                   linewidth=2)
        
        # Calculate and add weighted mean line
        weighted_mean = class_data['Building_Energy_[kWh](/2)'].sum() / class_data['Conditioned_Area_[m2](/2)'].sum()
        ax.axvline(x=weighted_mean, color='white', linestyle='--', 
                  label=f'Mean EUI: {weighted_mean:.1f} kWh/m²')
        
        # Customize plot
        ax.set_xlabel('EUI [kWh/m²]', fontsize=12, color='white')
        ax.set_ylabel('Number of Buildings', fontsize=12, color='white')
        ax.set_title(f'Distribution of Energy Use Intensity by Category\n{building_class} Buildings (n={n_buildings})',
                    fontsize=14, pad=20, color='white')
        
        # Explicitly set x-axis to start from 0
        ax.set_xlim(left=0)
        ax.set_ylim(bottom=0)
        
        # Style the plot
        ax.spines['bottom'].set_color('white')
        ax.spines['top'].set_color('white')
        ax.spines['left'].set_color('white')
        ax.spines['right'].set_color('white')
        ax.tick_params(colors='white')
        ax.grid(True, linestyle='--', alpha=0.3, color='white')
        
        # Customize legend
        ax.legend(fontsize=10, framealpha=0.8, facecolor='black', 
                 edgecolor='white', labelcolor='white')
        
        # Set y-axis to integer ticks
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        plt.tight_layout()
        
        if output_dir:
            output_path = os.path.join(plot_dir, f'eui_distribution_{building_class.lower()}.png')
            plt.savefig(output_path, dpi=300, bbox_inches='tight', 
                       facecolor='black', edgecolor='none')
            plt.close()
        else:
            plt.show()

def visualize_peak_loads_distribution(building_level_df, num_bins, output_dir=None):
    """Generate peak heating and cooling load distribution visualization for each building class."""
    
    # Create visualization directory if saving plots
    if output_dir:
        plot_dir = os.path.join(output_dir, 'peak_loads_distribution_figures')
        os.makedirs(plot_dir, exist_ok=True)
    
    for building_class in sorted(building_level_df['Class Name'].unique()):
        fig, ax = plt.subplots(figsize=(12, 7))
        
        # Set black background
        ax.set_facecolor('black')
        fig.patch.set_facecolor('black')
        
        class_data = building_level_df[building_level_df['Class Name'] == building_class]
        heating_values = class_data['Peak_Heating_Intensity_[W/m2]']
        cooling_values = class_data['Peak_Cooling_Intensity_[W/m2]']
        n_buildings = len(class_data)
        
        if len(heating_values) == 0 or len(cooling_values) == 0:
            print(f"Warning: No valid peak load values for {building_class}")
            plt.close(fig)
            continue
        
        # Calculate combined range for both heating and cooling
        max_value = max(max(heating_values), max(cooling_values))
        bins = np.linspace(0, max_value * 1.05 + 1e-6, num_bins + 1)
        
        # Plot histograms
        ax.hist(heating_values, bins=bins, alpha=0.7, color='red', 
               label='Heating', edgecolor='white', linewidth=0.5)
        ax.hist(cooling_values, bins=bins, alpha=0.7, color='blue',
               label='Cooling', edgecolor='white', linewidth=0.5)
        
        # Calculate and plot KDE for both heating and cooling
        if len(heating_values) > 1:
            try:
                kde_heating = gaussian_kde(heating_values)
                x_range = np.linspace(0, max_value, 200)
                kde_values_heating = kde_heating(x_range)
                # Scale KDE to match histogram height
                counts_heating, _ = np.histogram(heating_values, bins=bins)
                scaling_factor = max(counts_heating) / max(kde_values_heating) if max(kde_values_heating) > 0 else 1
                ax.plot(x_range, kde_values_heating * scaling_factor, '-',
                    color='pink', label='Heating Density',
                    linewidth=2)
            except np.linalg.LinAlgError:
                print(f"Note: Skipping heating KDE for {building_class} - likely due to insufficient variation (e.g. all zeros)")

        if len(cooling_values) > 1:
            try:
                kde_cooling = gaussian_kde(cooling_values)
                kde_values_cooling = kde_cooling(x_range)
                # Scale KDE to match histogram height
                counts_cooling, _ = np.histogram(cooling_values, bins=bins)
                scaling_factor = max(counts_cooling) / max(kde_values_cooling) if max(kde_values_cooling) > 0 else 1
                ax.plot(x_range, kde_values_cooling * scaling_factor, '-',
                    color='lightblue', label='Cooling Density',
                    linewidth=2)
            except np.linalg.LinAlgError:
                print(f"Note: Skipping cooling KDE for {building_class} - likely due to insufficient variation (e.g. all zeros)")
        
        # Calculate and add weighted mean lines, the the effect is proportional to the area of the building
        # For heating: total peak load divided by total area
        weighted_heating_mean = (class_data['Peak_Heating_Load_[W](/2)'].sum() / 
                               class_data['Conditioned_Area_[m2](/2)'].sum())
        
        # For cooling: total peak load divided by total area
        weighted_cooling_mean = (class_data['Peak_Cooling_Load_[W](/2)'].sum() / 
                               class_data['Conditioned_Area_[m2](/2)'].sum())
        
        ax.axvline(x=weighted_heating_mean, color='pink', linestyle='--', 
                  label=f'Mean Heating: {weighted_heating_mean:.1f} W/m²')
        ax.axvline(x=weighted_cooling_mean, color='lightblue', linestyle='--',
                  label=f'Mean Cooling: {weighted_cooling_mean:.1f} W/m²')
        
        # Customize plot
        ax.set_xlabel('Peak Load Intensity [W/m²]', fontsize=12, color='white')
        ax.set_ylabel('Number of Buildings', fontsize=12, color='white')
        ax.set_title(f'Distribution of Peak Load Intensities\n{building_class} Buildings (n={n_buildings})',
                    fontsize=14, pad=20, color='white')
        
        # Explicitly set x-axis to start from 0
        ax.set_xlim(left=0)
        ax.set_ylim(bottom=0)
        
        # Style the plot
        ax.spines['bottom'].set_color('white')
        ax.spines['top'].set_color('white')
        ax.spines['left'].set_color('white')
        ax.spines['right'].set_color('white')
        ax.tick_params(colors='white')
        ax.grid(True, linestyle='--', alpha=0.3, color='white')
        
        # Customize legend
        ax.legend(fontsize=10, framealpha=0.8, facecolor='black', 
                 edgecolor='white', labelcolor='white')
        
        # Set y-axis to integer ticks
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        plt.tight_layout()
        
        if output_dir:
            output_path = os.path.join(plot_dir, f'peak_loads_distribution_{building_class.lower()}.png')
            plt.savefig(output_path, dpi=300, bbox_inches='tight', 
                       facecolor='black', edgecolor='none')
            plt.close()
        else:
            plt.show()

def create_and_simulate_segments_model(
    output_directory,
    clustering_results_directory,
    epw_path,
    ddy_path,
    energyplus_path,
    template_idf_path,
    shapefile_path,
    class_template_mapping,
    building_quality, 
    crack_values,
    window_to_wall_ratio_dict,
    viz_num_bins,
    run_simulation=True,
    create_all_idfs=True,
    include_ventilation=False):
    
    """Create and simulate EnergyPlus models for building segments for different classes."""
    print("Step 5: Starting energy simulation for building segments for different classes")
    print("-" * 40)
    
    # Set EnergyPlus idd file path
    IDF.setiddname(os.path.join(energyplus_path, "Energy+.idd"))
    
    # Ensure the output directory exists
    os.makedirs(output_directory, exist_ok=True)

    # Get all subdirectories in the clustering results directory
    class_directories = [d for d in os.listdir(clustering_results_directory) if os.path.isdir(os.path.join(clustering_results_directory, d))]

    class_summaries = []

    for class_dir in class_directories:
        class_path = os.path.join(clustering_results_directory, class_dir)
        csv_files = [f for f in os.listdir(class_path) if f.endswith('.csv')]
        
        if not csv_files:
            print(f"No CSV file found in {class_path}")
            continue
        
        csv_file = csv_files[0]  # Assume there's only one CSV file per class directory
        class_output_directory = os.path.join(output_directory, class_dir)
        os.makedirs(class_output_directory, exist_ok=True)

        # Step 1: Read segment data from CSV and calculate volume
        segments_data = pd.read_csv(os.path.join(class_path, csv_file))
    
        # Calculate volume directly for all segments at once
        length = segments_data['Segment Length']
        width = segments_data['Perpendicular Length'] / 2 # we have another segment on the opposite side
        height = segments_data['Segment Height']
        segments_data['Segment_Volume_[m3]'] = length * width * height
        segments_data['Segment_Floor_Area_[m2]'] = length * width
    
        # Add a new column to flag energy data type
        segments_data['Energy_Data_Type'] = pd.NA
        segments_data['Heating_Energy_[kWh]'] = pd.NA
        segments_data['Cooling_Energy_[kWh]'] = pd.NA
        segments_data['Interior_Lighting_Energy_[kWh]'] = pd.NA
        segments_data['Interior_Equipment_Energy_[kWh]'] = pd.NA
        # Add initialization for peak load columns
        segments_data['Peak_Cooling_Load_[W]'] = pd.NA
        segments_data['Peak_Heating_Load_[W]'] = pd.NA

        # Step 2: Identify unique clusters
        unique_clusters = segments_data['Cluster'].unique()
    
        # Step 3: Prepare IDF for all segments and identify median segment for each cluster
        median_segments = []

        for cluster in unique_clusters: # process each cluster
            cluster_data = segments_data[segments_data['Cluster'] == cluster]
            if len(cluster_data) > 0:
                # Sort by volume and select the middle element
                cluster_data_sorted = cluster_data.sort_values('Segment_Volume_[m3]')
                median_index = len(cluster_data_sorted) // 2
                median_segment = cluster_data_sorted.iloc[median_index]
                median_segments.append(median_segment)

                # if create_all_idfs is False, only create IDF for the median segment otherwise create for all segments
                segments_to_process = cluster_data if create_all_idfs else pd.DataFrame([median_segment])
            
                for _, segment in segments_to_process.iterrows():
                    segment_folder = os.path.join(class_output_directory, f"cluster_{segment['Cluster']}_segment_{segment['GridID']}")
                    os.makedirs(segment_folder, exist_ok=True)
                    output_idf = os.path.join(segment_folder, "segment_model.idf")

                    # extract the segment dimensions
                    segment_length = segment['Segment Length']
                    segment_width = segment['Perpendicular Length'] / 2 # we have another segment on the opposite side
                    segment_height = segment['Segment Height']
        
                    # Create and save IDF file
                    idf = create_idf_for_segment(segment_folder, output_idf, segment, segment_length, segment_width, segment_height, 
                                                 window_to_wall_ratio_dict, template_idf_path, class_template_mapping, include_ventilation, 
                                                 building_quality, crack_values, ddy_path)
                    idf.save()
                    print(f"IDF file saved for {'median ' if not create_all_idfs else ''}segment {segment['GridID']} in cluster {segment['Cluster']}")
            else:
                print(f"Warning: Cluster {cluster} is empty.")
    
        # Step 4: Simulate median segments if run_simulation is True
        if run_simulation:
            for median_segment in median_segments:
                segment_folder = os.path.join(class_output_directory, f"cluster_{median_segment['Cluster']}_segment_{median_segment['GridID']}")
                output_idf = os.path.join(segment_folder, "segment_model.idf")
                
                try:
                    # Run the simulation
                    idf = IDF(output_idf, epw_path)
                    idf.run(output_directory=segment_folder, readvars=True, expandobjects=True)
                    print(f"Simulation completed for median segment {median_segment['GridID']} in cluster {median_segment['Cluster']}. Results saved in: {segment_folder}")
                    
                    # Extract energy data from simulation results
                    energy_data = extract_energy_data(segment_folder)
                    
                    if energy_data['Energy_Per_Area_[kWh/m2]'] is not None and energy_data['Total_Site_Energy_[kWh]'] is not None:
                        # Update segments_data with energy information for the median segment
                        median_id = median_segment['GridID']
                        segments_data.loc[segments_data['GridID'] == median_id, 'Total_Site_Energy_[kWh]'] = energy_data['Total_Site_Energy_[kWh]']
                        segments_data.loc[segments_data['GridID'] == median_id, 'Heating_Energy_[kWh]'] = energy_data['Heating_Energy_[kWh]']
                        segments_data.loc[segments_data['GridID'] == median_id, 'Cooling_Energy_[kWh]'] = energy_data['Cooling_Energy_[kWh]']
                        segments_data.loc[segments_data['GridID'] == median_id, 'Interior_Lighting_Energy_[kWh]'] = energy_data['Interior_Lighting_Energy_[kWh]']
                        segments_data.loc[segments_data['GridID'] == median_id, 'Interior_Equipment_Energy_[kWh]'] = energy_data['Interior_Equipment_Energy_[kWh]']
                        segments_data.loc[segments_data['GridID'] == median_id, 'Energy_Per_Area_[kWh/m2]'] = energy_data['Energy_Per_Area_[kWh/m2]']
                        segments_data.loc[segments_data['GridID'] == median_id, 'Energy_Data_Type'] = 'Median'
                        # Add peak load data
                        segments_data.loc[segments_data['GridID'] == median_id, 'Peak_Cooling_Load_[W]'] = energy_data['Peak_Cooling_Load_[W]']
                        segments_data.loc[segments_data['GridID'] == median_id, 'Peak_Heating_Load_[W]'] = energy_data['Peak_Heating_Load_[W]']
                    else:
                        raise ValueError(f"Energy data extraction failed for median segment {median_segment['GridID']} in cluster {median_segment['Cluster']}")
                except Exception as e:
                    raise ValueError(f"Error simulating segment {median_segment['GridID']} in cluster {median_segment['Cluster']}: {str(e)}")

        # Step 5: Interpolate energy data for other segments in the same cluster
        for cluster in unique_clusters:
            cluster_data = segments_data[segments_data['Cluster'] == cluster]
            median_segment_data = cluster_data[cluster_data['Total_Site_Energy_[kWh]'].notna()]  # median segment already has simulated energy data
            
            if len(median_segment_data) == 1:
                median_segment = median_segment_data.iloc[0] # extract the median segment
                
                # Identify segments without energy data
                interpolated_segments = cluster_data[cluster_data['Total_Site_Energy_[kWh]'].isna()].copy()
                
                if not interpolated_segments.empty:
                    # Volume ratio for interpolation
                    volume_ratio = interpolated_segments['Segment_Volume_[m3]'] / median_segment['Segment_Volume_[m3]']
                    
                    # Interpolate Total_Site_Energy
                    segments_data.loc[interpolated_segments.index, 'Total_Site_Energy_[kWh]'] = \
                        median_segment['Total_Site_Energy_[kWh]'] * volume_ratio
                        
                    # Interpolate all subcategories
                    segments_data.loc[interpolated_segments.index, 'Heating_Energy_[kWh]'] = \
                        median_segment['Heating_Energy_[kWh]'] * volume_ratio
                    segments_data.loc[interpolated_segments.index, 'Cooling_Energy_[kWh]'] = \
                        median_segment['Cooling_Energy_[kWh]'] * volume_ratio
                    segments_data.loc[interpolated_segments.index, 'Interior_Lighting_Energy_[kWh]'] = \
                        median_segment['Interior_Lighting_Energy_[kWh]'] * volume_ratio
                    segments_data.loc[interpolated_segments.index, 'Interior_Equipment_Energy_[kWh]'] = \
                        median_segment['Interior_Equipment_Energy_[kWh]'] * volume_ratio
                    
                    # Calculate Energy_Per_Area for interpolated segments
                    segments_data.loc[interpolated_segments.index, 'Energy_Per_Area_[kWh/m2]'] = \
                        segments_data.loc[interpolated_segments.index, 'Total_Site_Energy_[kWh]'] / segments_data.loc[interpolated_segments.index, 'Segment_Floor_Area_[m2]']
                    
                    # Interpolate Peak Load values
                    segments_data.loc[interpolated_segments.index, 'Peak_Cooling_Load_[W]'] = \
                        median_segment['Peak_Cooling_Load_[W]'] * volume_ratio
                    segments_data.loc[interpolated_segments.index, 'Peak_Heating_Load_[W]'] = \
                        median_segment['Peak_Heating_Load_[W]'] * volume_ratio
                    
                    # Mark the data type as interpolated
                    segments_data.loc[interpolated_segments.index, 'Energy_Data_Type'] = 'Interpolated'
            else:
                print(f"Warning: No energy data available for interpolation in cluster {cluster}")

        # Step 6: Calculate sums and average
        sum_total_site_energy = segments_data['Total_Site_Energy_[kWh]'].sum() / 2
        sum_floor_area = segments_data['Segment_Floor_Area_[m2]'].sum() / 2
        sum_heating_energy = segments_data['Heating_Energy_[kWh]'].sum() / 2
        sum_cooling_energy = segments_data['Cooling_Energy_[kWh]'].sum() / 2
        sum_lighting_energy = segments_data['Interior_Lighting_Energy_[kWh]'].sum() / 2
        sum_equipment_energy = segments_data['Interior_Equipment_Energy_[kWh]'].sum() / 2
        sum_peak_cooling = segments_data['Peak_Cooling_Load_[W]'].sum() / 2
        sum_peak_heating = segments_data['Peak_Heating_Load_[W]'].sum() / 2

        # Calculate average energy per area correctly
        avg_energy_per_area = sum_total_site_energy / sum_floor_area
        avg_heating_intensity = sum_heating_energy / sum_floor_area
        avg_cooling_intensity = sum_cooling_energy / sum_floor_area
        avg_lighting_intensity = sum_lighting_energy / sum_floor_area
        avg_equipment_intensity = sum_equipment_energy / sum_floor_area
        avg_peak_cooling = sum_peak_cooling / sum_floor_area
        avg_peak_heating = sum_peak_heating / sum_floor_area

        # Append class summary to the list, these area class level values/summaries
        class_summaries.append({
            'Class': class_dir,
            'Number_of_Buildings': len(segments_data['UniqueID'].unique()),
            'Total_Site_Energy_[kWh](/2)': sum_total_site_energy,
            'Floor_Area_[m2](/2)': sum_floor_area,
            'Avg_Energy_Per_Area_[kWh/m2]': avg_energy_per_area,
            'Heating_Intensity_[kWh/m2]': avg_heating_intensity,
            'Cooling_Intensity_[kWh/m2]': avg_cooling_intensity,
            'Lighting_Intensity_[kWh/m2]': avg_lighting_intensity,
            'Equipment_Intensity_[kWh/m2]': avg_equipment_intensity,
            # Add peak load intensities
            'Peak_Cooling_Intensity_[W/m2]': avg_peak_cooling,
            'Peak_Heating_Intensity_[W/m2]': avg_peak_heating
        })

        # Step 7: Save the updated CSV
        output_csv = os.path.join(class_output_directory, f"{class_dir}_energy_result.csv")
        
        # Reorder last columns for energy metrics followed by peak loads
        # Keep the original order of columns except for the last 4 columns and reorder the last 4 columns
        segments_data = segments_data[segments_data.columns[:-4].tolist() + [segments_data.columns[-2], segments_data.columns[-1], segments_data.columns[-4], segments_data.columns[-3]]]
        # Save the final dataframe to CSV
        segments_data.to_csv(output_csv, index=False)
        print(f"\nUpdated CSV with energy data, sums, and average saved: {output_csv}")

        # Print sums and average to console
        print(f"\nClass: {class_dir}")
        print(f"Sum of Total Site Energy: {sum_total_site_energy:.2f} kWh")
        print(f"Sum of Floor Area: {sum_floor_area:.2f} m2")
        print(f"Average Energy Per Area: {avg_energy_per_area:.2f} kWh/m2")
        print(f"Finished processing class {class_dir}")
        print("-" * 20)

    # Above is class level processing, below is overall summary and building level processing
    # After the above loop for each class, add the overall summary calculation and output (weighted averages)
    # Create a summary dataframe
    summary_df = pd.DataFrame(class_summaries)

    # Calculate overall totals and average
    overall_total_energy = summary_df['Total_Site_Energy_[kWh](/2)'].sum()
    overall_floor_area = summary_df['Floor_Area_[m2](/2)'].sum()
    overall_avg_energy_per_area = overall_total_energy / overall_floor_area

    # Calculate weighted averages for subcategory intensities
    overall_heating_intensity = (summary_df['Heating_Intensity_[kWh/m2]'] * summary_df['Floor_Area_[m2](/2)']).sum() / overall_floor_area
    overall_cooling_intensity = (summary_df['Cooling_Intensity_[kWh/m2]'] * summary_df['Floor_Area_[m2](/2)']).sum() / overall_floor_area
    overall_lighting_intensity = (summary_df['Lighting_Intensity_[kWh/m2]'] * summary_df['Floor_Area_[m2](/2)']).sum() / overall_floor_area
    overall_equipment_intensity = (summary_df['Equipment_Intensity_[kWh/m2]'] * summary_df['Floor_Area_[m2](/2)']).sum() / overall_floor_area
    # Add weighted averages for peak load intensities
    overall_peak_cooling = (summary_df['Peak_Cooling_Intensity_[W/m2]'] * summary_df['Floor_Area_[m2](/2)']).sum() / overall_floor_area
    overall_peak_heating = (summary_df['Peak_Heating_Intensity_[W/m2]'] * summary_df['Floor_Area_[m2](/2)']).sum() / overall_floor_area

    # Add overall row to the summary dataframe
    overall_row = pd.DataFrame({
        'Class': ['Overall'],
        'Number_of_Buildings': [summary_df['Number_of_Buildings'].sum()],
        'Total_Site_Energy_[kWh](/2)': [overall_total_energy],
        'Floor_Area_[m2](/2)': [overall_floor_area],
        'Avg_Energy_Per_Area_[kWh/m2]': [overall_avg_energy_per_area],
        'Heating_Intensity_[kWh/m2]': [overall_heating_intensity],
        'Cooling_Intensity_[kWh/m2]': [overall_cooling_intensity],
        'Lighting_Intensity_[kWh/m2]': [overall_lighting_intensity],
        'Equipment_Intensity_[kWh/m2]': [overall_equipment_intensity],
        # Add peak load weighted averages
        'Peak_Cooling_Intensity_[W/m2]': [overall_peak_cooling],
        'Peak_Heating_Intensity_[W/m2]': [overall_peak_heating]
    })
    summary_df = pd.concat([summary_df, overall_row], ignore_index=True).round(2)

    # Save the summary to a new CSV file
    summary_csv_path = os.path.join(output_directory, "overall_class_summary.csv")
    summary_df.to_csv(summary_csv_path, index=False)
    print(f"Overall class summary saved to: {summary_csv_path}")

    # Print the final total energy, floor area, and average energy
    print("\nOverall Summary:")
    print(f"Total Site Energy: {overall_total_energy:.2f} kWh")
    print(f"Total Floor Area: {overall_floor_area:.2f} m2")
    print(f"Average Energy Per Area: {overall_avg_energy_per_area:.2f} kWh/m2")
    print("\n!!!Note: The total site energy and floor area are halved because the building volume is considered twice.")
    print("!!!No influence on the average energy per area EUI.")

    # Building-level aggregation
    print("\nCalculating building-level metrics...")
    all_segments_data = []
    
    # Collect data from each class's energy result CSV
    for class_dir in class_directories:
        class_output_directory = os.path.join(output_directory, class_dir)
        energy_result_csv = os.path.join(class_output_directory, f"{class_dir}_energy_result.csv")
        
        if os.path.exists(energy_result_csv):
            class_data = pd.read_csv(energy_result_csv)
            all_segments_data.append(class_data)
        else:
            ValueError(f"Energy result CSV not found for class {class_dir}")
    
    if all_segments_data:
        # Combine all segments data
        combined_segments = pd.concat(all_segments_data, ignore_index=True)
        # print("\nDebug building-level aggregation:")
        # print(f"Total segments: {len(combined_segments)}")
        
        # Select and filter required columns from combined segments data
        selected_columns = ['UniqueID', 'Class Numeric', 'Class Name', 'Building Height', 
                          'Building Width', 'Building Length', 'Segment_Floor_Area_[m2]', 
                          'Total_Site_Energy_[kWh]',
                          'Heating_Energy_[kWh]', 'Cooling_Energy_[kWh]', 
                          'Interior_Lighting_Energy_[kWh]', 'Interior_Equipment_Energy_[kWh]',
                          'Peak_Cooling_Load_[W]', 'Peak_Heating_Load_[W]']
        building_data = combined_segments[selected_columns].copy()
        
        # Group by UniqueID and aggregate, summing up energy values for each building
        building_level = building_data.groupby('UniqueID').agg({
            'Class Numeric': 'first',
            'Class Name': 'first',
            'Building Height': 'first',
            'Building Width': 'first',
            'Building Length': 'first',
            'Segment_Floor_Area_[m2]': 'sum',
            'Total_Site_Energy_[kWh]': 'sum',
            'Heating_Energy_[kWh]': 'sum',
            'Cooling_Energy_[kWh]': 'sum',
            'Interior_Lighting_Energy_[kWh]': 'sum',
            'Interior_Equipment_Energy_[kWh]': 'sum',
            'Peak_Cooling_Load_[W]': 'sum',
            'Peak_Heating_Load_[W]': 'sum'
        }).reset_index()

        # print(f"Number of buildings after groupby: {len(building_level)}")

        # Rename the column first before halving
        building_level = building_level.rename(columns={
            'Segment_Floor_Area_[m2]': 'Conditioned_Area_[m2]',
            'Total_Site_Energy_[kWh]': 'Building_Energy_[kWh]',
            'Heating_Energy_[kWh]': 'Heating_Energy_[kWh]',
            'Cooling_Energy_[kWh]': 'Cooling_Energy_[kWh]',
            'Interior_Lighting_Energy_[kWh]': 'Lighting_Energy_[kWh]',
            'Interior_Equipment_Energy_[kWh]': 'Equipment_Energy_[kWh]',
            'Peak_Cooling_Load_[W]': 'Peak_Cooling_Load_[W]',
            'Peak_Heating_Load_[W]': 'Peak_Heating_Load_[W]'
        })
        
        # Half the floor area and total energy (because building volume is considered twice)
        building_level['Conditioned_Area_[m2](/2)'] = building_level['Conditioned_Area_[m2]'] / 2
        building_level['Building_Energy_[kWh](/2)'] = building_level['Building_Energy_[kWh]'] / 2
        building_level['Heating_Energy_[kWh](/2)'] = building_level['Heating_Energy_[kWh]'] / 2
        building_level['Cooling_Energy_[kWh](/2)'] = building_level['Cooling_Energy_[kWh]'] / 2
        building_level['Lighting_Energy_[kWh](/2)'] = building_level['Lighting_Energy_[kWh]'] / 2
        building_level['Equipment_Energy_[kWh](/2)'] = building_level['Equipment_Energy_[kWh]'] / 2
        building_level['Peak_Cooling_Load_[W](/2)'] = building_level['Peak_Cooling_Load_[W]'] / 2
        building_level['Peak_Heating_Load_[W](/2)'] = building_level['Peak_Heating_Load_[W]'] / 2

        # Calculate total EUI and subcategory intensities using the halved areas
        area_halved = building_level['Conditioned_Area_[m2](/2)']
        
        # Calculate main EUI
        building_level['EUI[kWh/m2]'] = building_level['Building_Energy_[kWh](/2)'] / area_halved
        
        # Calculate subcategory intensities at building level, basically the half has no influence on the intensity, just for consistency
        building_level['Heating_Intensity_[kWh/m2]'] = building_level['Heating_Energy_[kWh](/2)'] / area_halved
        building_level['Cooling_Intensity_[kWh/m2]'] = building_level['Cooling_Energy_[kWh](/2)'] / area_halved
        building_level['Lighting_Intensity_[kWh/m2]'] = building_level['Lighting_Energy_[kWh](/2)'] / area_halved
        building_level['Equipment_Intensity_[kWh/m2]'] = building_level['Equipment_Energy_[kWh](/2)'] / area_halved
        # Add peak load intensities at building level
        building_level['Peak_Cooling_Intensity_[W/m2]'] = building_level['Peak_Cooling_Load_[W](/2)'] / area_halved
        building_level['Peak_Heating_Intensity_[W/m2]'] = building_level['Peak_Heating_Load_[W](/2)'] / area_halved

        # Save building-level results
        building_level_path = os.path.join(output_directory, "building_level_summary.csv")
        building_level.round(2).to_csv(building_level_path, index=False)
        print(f"Building-level summary saved to: {building_level_path}")

    # Append building-level metrics to shapefile
    if shapefile_path:  # Only process if shapefile path is provided
        append_metrics_to_shapefile(building_level, shapefile_path)

    # Create visualization of EUI distribution
    print("\nCreating EUI distribution visualization...")
    try:
        visualize_eui_distribution(
            building_level_df=building_level,  # Use the building-level summary CSV
            num_bins=viz_num_bins,  # You can adjust the number of bins
            output_dir=output_directory,  # Save in the same output directory
        )
        print("Successfully generated EUI distribution visualization")
    except Exception as e:
        print(f"Warning: Could not generate EUI visualization: {str(e)}")

    # Create visualization of peak loads distribution
    print("\nCreating peak loads distribution visualization...")
    try:
        visualize_peak_loads_distribution(
            building_level_df=building_level,  # Use the building-level summary CSV
            num_bins=viz_num_bins,  # You can adjust the number of bins
            output_dir=output_directory,  # Save in the same output directory
        )
        print("Successfully generated peak loads distribution visualization")
    except Exception as e:
        print(f"Warning: Could not generate peak loads visualization: {str(e)}")

# Example usage:
if __name__ == "__main__":
    
    params = {
    # HK templates
    'class_template_mapping': {
        "PRIVATE_RESIDENTIAL": "MidriseApartment_90.1_2019_2A.idf",
        "NT_SMALLHOUSES": "RetailStripmall_90.1_2019_2A.idf",
        "PUBLIC_RESIDENTIAL": "MidriseApartment_90.1_2019_2A.idf",
        "PUBLIC_RESOURCES": "LargeHotel_90.1_2019_2A.idf",
        "OPEN_STRUCTURES": "Warehouse_90.1_2019_2A.idf",
        "NOT_IDENTIFIED": "MidriseApartment_90.1_2019_2A.idf",
        # Add more mappings as needed
    },
    # Window to wall ratio dictionary
    'window_to_wall_ratio_dict': {
        "PRIVATE_RESIDENTIAL": 0.25,
        "NT_SMALLHOUSES": 0.40,
        "PUBLIC_RESIDENTIAL": 0.35,
        "PUBLIC_RESOURCES": 0.35,
        "OPEN_STRUCTURES": 0.30,
        "NOT_IDENTIFIED": 0.25,
    },

    # Building crack coefficients mapping
    'crack_values_mapping': {
        "high_performance": {
            "wall": 0.001,
            "window": 0.001
        },
        "average": {
            "wall": 0.003,
            "window": 0.01
        },
        "leaky": {
            "wall": 0.01, # default in energyplus inputoutput reference, but too high for new construction
            "window": 0.03
        } # https://bigladdersoftware.com/epx/docs/8-0/input-output-reference/page-029.html#field-air-mass-flow-coefficient-at-reference-conditions
    },  
    }

    create_and_simulate_segments_model(
        output_directory="segments_results",
        clustering_results_directory="clustered_results",
        epw_path="weather file/USA_IL_Chicago-OHare.Intl.AP.725300_TMY3.epw",
        ddy_path="weather file/USA_IL_Chicago-OHare.Intl.AP.725300_TMY3.ddy",
        energyplus_path="/Applications/EnergyPlus-24-1-0",
        template_idf_path="templates/2A",
        shapefile_path="processed_shp/processed_shp.shp",
        class_template_mapping=params['class_template_mapping'],
        building_quality="average",
        crack_values=params['crack_values_mapping'],
        window_to_wall_ratio_dict=params['window_to_wall_ratio_dict'],
        viz_num_bins=20,
        run_simulation=True,
        create_all_idfs=False,
        include_ventilation=False
    )