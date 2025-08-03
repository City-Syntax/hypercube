alpha_coeff = {
    'zh': [0.1, 0.3, 0.5, 0.7, 0.9],
    'a2': [-10.820106, -10.42328, -8.531746, -0.939153, 5.10582],
    'a1': [2.312434, 1.268783, 0.688492, -1.691138, -3.350529],
    'a0': [1.014958, 1.225354, 1.261468, 1.417505, 1.489995]
}

# 2. Plan area density (pad) coefficients:
# Description: These coefficients are used to calculate the correction factor for plan area density.
# Equation: Cf_pad(zh) = a0 + a1(pad) + a2(pad)² + a3(pad)³ (function of density of surrounding buildings)
# Usage: Select the appropriate zh range, then use the equation with the given pad value.
pad_coeff = {
    'zh_ranges': [(0.0, 0.66), (0.66, 0.76), (0.76, 0.86), (0.86, 0.96), (0.96, 1.0)],
    'a3': [-2.14966e-05, -1.775637e-05, -1.523628e-05, -1.571837e-05, -1.987115e-05],
    'a2': [2.37444e-03, 2.034996e-03, 1.788998e-03, 1.693211e-03, 1.968606e-03],
    'a1': [-0.089797, -0.081741, -0.074881, -0.06647, -0.067063],
    'a0': [0.979603, 0.995399, 1.00378, 0.994355, 0.966038]
}

# 3. Relative building height (rbh) coefficients:
# Description: These coefficients are used to calculate the correction factor for relative building height.
# Equation: Cf_rbh(zh, pad) = a0 + a1(rbh) + a2(rbh)² + a3(rbh)³
# Usage: Interpolate between zh and pad values, then use the equation with the given rbh value.
rbh_coeff = {
    0.07: {
        'pad': [0.0, 5.5, 12.5, 25.0],
        'a3': [0.0, 0.0, 0.0, -0.354662],
        'a2': [0.0, 0.0, 0.0, 1.416299],
        'a1': [0.111687, 0.303608, 0.665827, 3.925792],
        'a0': [0.848151, 0.693641, 0.450229, -3.814382]
    },
    0.2: {
        'pad': [0.0, 5.5, 12.5, 25.0],
        'a3': [0.0, 0.0, 0.0, 0.0],
        'a2': [0.0, 0.0, 0.0, 1.534332],
        'a1': [0.152862, 0.35057, 0.691757, -17.32797],
        'a0': [0.78183, 0.60962, 0.407027, 14.40045]
    },
    0.5: {
        'pad': [0.0, 5.5, 12.5, 25.0],
        'a3': [0.0, 0.0, 0.0, 2.743878],
        'a2': [0.0, 0.0, 0.0, -18.09787],
        'a1': [0.251497, 0.661656, 1.601127, 13.731616],
        'a0': [0.705487, 0.348831, -0.424487, 2.08857]
    },
    0.7: {
        'pad': [0.0, 5.5, 12.5, 25.0],
        'a3': [0.0, 0.0, 0.0, -1.213787],
        'a2': [0.0, 0.0, 0.0, 6.301881],
        'a1': [0.280233, 0.693236, 1.566717, 4.370901],
        'a0': [0.697339, 0.346922, -0.325088, -6.988637]
    },
    0.8: {
        'pad': [0.0, 5.5, 12.5, 25.0],
        'a3': [0.0, 0.0, 0.0, -0.403791],
        'a2': [0.0, 0.0, 0.0, 1.579764],
        'a1': [0.338131, 0.719554, 1.373569, 5.205654],
        'a0': [0.637794, 0.349286, -0.175915, -4.533334]
    },
    0.9: {
        'pad': [0.0, 5.5, 12.5, 25.0],
        'a3': [0.0, 0.0, 0.0, 0.0],
        'a2': [0.0, -0.155809, -0.217166, -0.733177],
        'a1': [0.436478, 1.523391, 2.2467, 6.203364],
        'a0': [0.555708, -0.266623, -0.855572, -3.94136]
    },
    0.93: {
        'pad': [0.0, 5.5, 12.5, 25.0],
        'a3': [0.0, 0.0, 0.0, 0.0],
        'a2': [0.0, -0.17031, -0.235091, -0.62338],
        'a1': [0.464299, 1.579231, 2.28368, 5.154261],
        'a0': [0.535423, -0.294406, -0.853961, -3.165345]
    }
}


# 4. Frontal aspect ratio (far) coefficients:
# Description: These coefficients are used to calculate the correction factor for frontal aspect ratio.
# Equation: Cf_far(zh, pad) = a0 + a1(far) for far < 1.0
# Usage: Interpolate between zh and pad values, then use the equation with the given far value.
far_coeff_s = {
    0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.21, 0.166, 0.102, 0.066, -0.04, -0.292],
        'a0': [0.79, 0.834, 0.898, 0.934, 1.04, 1.292],

    },
    5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.286, 0.21, 0.148, 0.156, 0.028, -0.364],
        'a0': [0.714, 0.79, 0.852, 0.844, 0.972, 1.364],
    },
    7.5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.134, 0.12, 0.054, 0.6245004e-17, 0.038, -0.352],
        'a0': [0.866, 0.88, 0.946, 1.0, 0.962, 1.352],
    },
    10: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.182, 0.046, -0.12, -0.166, -0.052, -0.428],
        'a0': [0.818, 0.954, 1.12, 1.166, 1.052, 1.428],
    },
    12.5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.1, -0.068, -0.058, -0.044, 0.032, -0.334],
        'a0': [0.9, 1.068, 1.058, 1.044, 0.968, 1.334],
    },
}

# Equation: Cf_far(zh, pad) = sqrt(a1(far) + a2/far + a3) for far > 1.0
far_coeff_l = {
    0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [-0.070887, -0.061746, -0.071734, -0.075213, -0.081452, -0.05991],
        'a2': [0.335565, 0.39232, 0.370249, 0.280472, 0.261036, 0.441293],
        'a3': [0.741492, 0.670057, 0.700161, 0.799646, 0.821341, 0.620374]
    },
    5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [-0.625867, -0.700802, -0.551417, -0.394759, -0.384892, -0.471534],
        'a2': [-3.31499, -3.691923, -2.657088, -1.857109, -1.582766, -1.938719],
        'a3': [4.938818, 5.39902, 4.208561, 3.243966, 2.964682, 3.408053]
    },
    7.5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [-0.464735, -0.484764, -0.357666, -0.430568, -0.538978, -0.295157],
        'a2': [-4.370468, -4.700937, -3.421083, -3.272576, -3.080677, -2.106807],
        'a3': [5.827134, 6.175447, 4.761667, 4.686477, 4.608249, 3.39147]
    },
    10: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [-0.445623, -0.562911, -0.303556, -0.396287, -0.326486, -0.491857],
        'a2': [-5.965503, -8.352512, -5.104654, -4.685712, -3.146084, -3.607476],
        'a3': [7.414155, 9.919405, 6.409214, 6.096834, 4.485651, 5.109896]
    },
    12.5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.39952, 0.560605, 0.460531, 0.052937, -0.17023, -0.489256],
        'a2': [-6.357705, -10.512008, -5.146305, -4.346084, -3.285382, -4.363034],
        'a3': [6.938206, 10.939653, 5.668398, 5.273574, 4.448491, 5.840238]
    },
}

# 5. Side aspect ratio (sar) coefficients:
# Description: These coefficients are used to calculate the correction factor for side aspect ratio.
# Usage: Interpolate between zh and pad values, then use the equation with the given sar value.

# for sar <= 1.0
sar_coeff_s = {
    0.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [-0.022, 0.056, -0.03, 6.245004e-17, -0.02, -0.166],
        'a0': [1.022, 0.944, 1.03, 1.0, 1.02, 1.166]
    },
    5.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.172, 0.19, 0.334, 0.438, 0.31, -0.09],
        'a0': [0.828, 0.81, 0.666, 0.562, 0.69, 1.09]
    },
    7.5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.266, 0.298, 0.46, 0.436, 0.324, -0.118],
        'a0': [0.734, 0.702, 0.54, 0.564, 0.676, 1.118]
    },
    10.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.328, 0.318, 0.8, 0.666, 0.206, -0.286],
        'a0': [0.672, 0.682, 0.2, 0.334, 0.794, 1.286]
    },
    12.5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.75, 1.104, 1.428, 1.2, 0.634, 6.245004e-17],
        'a0': [0.25, -0.104, -0.428, -0.2, 0.366, 1.0]
    }
}

# for sar > 1.0
sar_coeff_l = {
    0.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.102648, -0.044242, -0.02005, -2.751206e-10, -0.127266, 0.176931],
        'a2': [0.307944, -0.132726, -0.06015, -5.399712e-10, -0.101574, 0.527814],
        'a3': [0.589408, 1.176968, 1.0802, 1.0, 1.22884, 0.296255]
    },
    5.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [-0.61983, -0.455586, 0.01539, 8.495999e-03, 0.03363, -0.83599],
        'a2': [-2.745612, -2.714454, -1.522998, -1.108008, -0.665862, -2.639028],
        'a3': [4.365442, 4.17004, 2.507608, 2.099512, 1.632232, 4.475018]
    },
    7.5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [-0.672534, -0.589638, 0.44217, 0.313214, 0.53643, -0.32829],
        'a2': [-4.465068, -4.571604, -2.377428, -2.334822, -1.011222, -2.984262],
        'a3': [6.137602, 6.161242, 2.935258, 3.021608, 1.474792, 4.312552]
    },
    10.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [-1.31805, -2.14576, 0.0608, 0.699422, 0.51795, -1.627836],
        'a2': [-7.924662, -11.416512, -6.2016, -3.950934, -2.521878, -6.191754],
        'a3': [10.242712, 14.562272, 7.1408, 4.251512, 3.003928, 8.81959]
    },
    12.5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [1.15625, 0.811914, 3.144588, 3.525422, 1.802288, -0.384444],
        'a2': [-5.8125, -10.848372, -2.954106, -0.048534, -0.832296, -4.326666],
        'a3': [5.65625, 11.036458, 0.809518, -2.476888, 0.030008, 5.71111]
    }
}

# 6. Wind direction (anw) coefficients:
# Description: These coefficients are used to calculate the correction factor for wind direction and horizontal position.
# Equation: Cf_anw(zh, xl) = a0 + a1(xl) + a2(xl)² + a3(xl)³
anw_coeff = {
    0.50: {
        'anw': [0.0, 10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0],
        'a3': [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, -5.984848],
        'a2': [-3.04662, -3.142447, -2.001162, -1.275862, -1.058275, -0.891626, -1.560755, -1.990676, -1.651067, 10.036713],
        'a1': [3.04662, 2.873329, 1.398438, 0.278803, -0.01627, 0.247508, 1.496049, 2.614312, 2.530479, -3.883683],    
        'a0': [0.268462, 0.38632, 0.693916, 0.935081, 0.871259, 0.428414, -0.257573, -0.994965, -1.359928, -0.778811]
    },
    0.70: {
        'anw': [0.0, 10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0],
        'a3': [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, -4.015152],
        'a2': [-2.501166, -2.665435, -1.674825, -0.869048, -0.635198, -0.667077, -1.415846, -2.064103, -1.842775, 6.670746],
        'a1': [2.501166, 2.355141, 1.008462, -0.176541, -0.467529, 3.841881e-03, 1.367316, 2.719557, 2.788363, -2.319231],
        'a0': [0.401189, 0.523287, 0.802867, 1.051723, 0.973357, 0.485571, -0.231142, -1.005524, -1.37687, -0.836434]
    },
    0.90: {
        'anw': [0.0, 10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0],
        'a3': [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, -6.959984],
        'a2': [-2.456876, -2.681034, -1.724942, -0.832512, -0.547786, -0.88711, -1.85509, -2.815851, -2.449507, 10.745338],
        'a1': [2.456876, 2.335446, 0.981305, -0.270429, -0.544942, 0.279757, 1.935973, 3.659487, 3.577449, -3.502836],
        'a0': [0.451469, 0.581156, 0.888531, 1.118564, 0.992378, 0.426546, -0.375921, -1.236923, -1.585214, -0.877273]
    }
}

import numpy as np

def calculate_derived_parameters(building_height, building_width, building_length, 
                                 surrounding_height, surrounding_density):
    """Calculate derived parameters from input data."""
    far = building_length / building_height # far = building length / building height, frontal aspect ratio
    sar = building_width / building_height # sar = building width / building height, side aspect ratio
    pad = surrounding_density * 100  # Convert to percentage, plan area density, ratio of built area to total area
    # relative building height, ratio of the height of the considered building to the height of the surrounding buildings,
    rbh = building_height / surrounding_height if surrounding_height > 0 else float('inf')
    return far, sar, pad, rbh

def calculate_reference_cp(zh): # relative vertical position zh
    """Calculate reference Cp using the explicit polynomial function."""
    a = -2.381082
    b = 2.89756
    c = -0.774649
    d = 0.745543
    
    return a * zh**3 + b * zh**2 + c * zh + d

def interpolate_1d(x, x_data, y_data, print_details=False, case=""):
    """
    Perform 1D linear interpolation.
    
    :param x: The point to interpolate at
    :param x_data: List of x coordinates
    :param y_data: List of y coordinates corresponding to x_data
    :param print_details: Whether to print detailed output
    :param case: The application scenario for the interpolation
    :return: Interpolated y value

    1. It clamps the input value to the given range.
    2. It finds the two nearest points for interpolation.
    3. It handles edge/out-of-range cases by returning the nearest value.
    4. It performs linear interpolation between the two nearest points.
    
    Examples:
    1. Within range interpolation:
       x_data = [1, 3, 5, 7, 9]
       y_data = [10, 30, 50, 70, 90]
       x = 4
    
    2. Out of range (clamping) case:
       x_data = [1, 3, 5, 7, 9]
       y_data = [10, 30, 50, 70, 90]
       x = 10
    """
    original_x = x
    x = max(min(x_data), min(x, max(x_data)))
    
    for i in range(len(x_data) - 1):
        # len(x_data) is 5, so this loop runs 4 times (0 to 3)
        if x_data[i] <= x <= x_data[i+1]:
            # Case 1 (x = 4): True when i = 1, as 3 <= 4 <= 5
            # Case 2 (x = 9): True when i = 3, as 7 <= 9 <= 9
            x0, x1 = x_data[i], x_data[i+1] # basically len(x_data) - 1 because here we add 1 so that we can get the next value without going out of range
            y0, y1 = y_data[i], y_data[i+1]
            break
    
    # Case 1: x0 = 3, x1 = 5, y0 = 30, y1 = 50
    # Case 2: x0 = 7, x1 = 9, y0 = 70, y1 = 90
    if print_details:
        print(f"Nearest x values: x0 = {x0}, x1 = {x1}")
        print(f"Corresponding y values: y0 = {y0}, y1 = {y1}")

    # Perform linear interpolation
    weight = (x - x0) / (x1 - x0) # (x - lower_value) / (upper_value - lower_value)
    result = (1 - weight) * y0 + weight * y1
    if print_details:
        print(f"Interpolation weight: {weight}")
        print(f"Interpolation calculation: ({1} - {weight}) * {y0} + {weight} * {y1} = {result}")
    return result
    
def interpolate_2d(x, y, x_data, y_data, z_data, print_details=False, case=""):
    """
    Perform 2D linear interpolation with detailed output and clamping warnings.\n
    Beware, it interpolates y first then x, so the y should be in the inner list and x should be in the outer list!!!!!!!!!!
    
    :param x: The x coordinate to interpolate at (zh)
    :param y: The y coordinate to interpolate at (pad)
    :param x_data: List of x coordinates (zh values)
    :param y_data: List of y coordinates (pad values)
    :param z_data: 2D list of z values (Cp values) corresponding to x_data and y_data
    :param print_details: Whether to print detailed output
    :param case: The application scenario for the interpolation
    :return: Interpolated z value (Cp value)

    Example:
    x_data (zh values) = [0, 1, 2]
    y_data (pad values) = [0, 5, 10]
    z_data (Cp values) = [
        [1.0, 1.5, 2.0],
        [1.2, 1.8, 2.4],
        [1.4, 2.1, 2.8]
    ]
    
    Case 1: Within range
    x (zh) = 0.75, y (pad) = 8.0
    
    Case 2: Out of range (clamping)
    x (zh) = 2.5, y (pad) = 12
    """
    # Store original values for warning messages
    original_x, original_y = x, y
    
    # Ensure x and y are within the range of x_data and y_data
    # Case 1: x remains 0.75, y remains 8.0 (both within range)
    # Case 2: x is clamped to 2 (max of x_data), y is clamped to 10 (max of y_data)
    x = max(min(x_data), min(x, max(x_data)))
    y = max(min(y_data), min(y, max(y_data)))
    
    # Print warnings if x or y was clamped
    if print_details:
        print(f"Interpolating at zh={x}, pad={y}")
        print(f"zh_data: {x_data}")
        print(f"pad_data: {y_data}")
    
    # Find the four nearest points using nested loops
    for i in range(len(x_data) - 1): # refer to 1D interpolation for why we use len(x_data) - 1, basically we add 1 to get the next value without going out of range
        # This loop iterates through x_data indices (0 to 1 in our example)
        if x_data[i] <= x <= x_data[i+1]:
            # Case 1: True when i = 0, as 0 <= 0.75 <= 1
            # Case 2: True when i = 1, as 1 <= 2 <= 2
            for j in range(len(y_data) - 1):
                # This loop iterates through y_data indices (0 to 1 in our example)
                if y_data[j] <= y <= y_data[j+1]:
                    # Case 1: True when j = 1, as 5 <= 8.0 <= 10
                    # Case 2: True when j = 1, as 5 <= 10 <= 10
                    x0, x1 = x_data[i], x_data[i+1]
                    y0, y1 = y_data[j], y_data[j+1]
                    break
            break
    
    if print_details:
        print(f"\nStep 1: Identify the nearest tabulated values")
        print(f"For zh: zh_low = {x0}, zh_high = {x1}")
        print(f"For pad: pad_low = {y0}, pad_high = {y1}")
        
        print(f"\nStep 2: Calculate correction factors for the four corner points")
        print(f"1. (zh={x0}, pad={y0}): Cf1 = {z_data[i][j]}")
        print(f"2. (zh={x0}, pad={y1}): Cf2 = {z_data[i][j+1]}")
        print(f"3. (zh={x1}, pad={y0}): Cf3 = {z_data[i+1][j]}")
        print(f"4. (zh={x1}, pad={y1}): Cf4 = {z_data[i+1][j+1]}")
    
    # Perform bilinear interpolation
    weight_x = (x - x0) / (x1 - x0)
    weight_y = (y - y0) / (y1 - y0)
    
    if print_details:
        print(f"\nStep 3: Interpolate for pad={y} at both zh values")
        print(f"weight_pad = (pad - pad_low) / (pad_high - pad_low) = ({y} - {y0}) / ({y1} - {y0}) = {weight_y}")
    
    # Interpolate along y for x0
    # Case 1: z_x0 = 1.5 * (1 - 0.6) + 2.0 * 0.6 = 1.8
    # Case 2: z_x0 = 1.8 * (1 - 1) + 2.4 * 1 = 2.4
    z_x0 = (1 - weight_y) * z_data[i][j] + weight_y * z_data[i][j+1]
    if print_details:
        print(f"\nFor zh={x0}:")
        print(f"Cf_zh_low = (1 - weight_pad) * Cf1 + weight_pad * Cf2")
        print(f"          = (1 - {weight_y}) * {z_data[i][j]} + {weight_y} * {z_data[i][j+1]}")
        print(f"          = {z_x0}")
    
    # Interpolate along y for x1
    # Case 1: z_x1 = 1.8 * (1 - 0.6) + 2.4 * 0.6 = 2.16
    # Case 2: z_x1 = 2.1 * (1 - 1) + 2.8 * 1 = 2.8
    z_x1 = (1 - weight_y) * z_data[i+1][j] + weight_y * z_data[i+1][j+1]
    if print_details:
        print(f"\nFor zh={x1}:")
        print(f"Cf_zh_high = (1 - weight_pad) * Cf3 + weight_pad * Cf4")
        print(f"           = (1 - {weight_y}) * {z_data[i+1][j]} + {weight_y} * {z_data[i+1][j+1]}")
        print(f"           = {z_x1}")
    
    # Interpolate along x
    # Case 1: result = 1.8 * (1 - 0.75) + 2.16 * 0.75 = 2.07
    # Case 2: result = 2.4 * (1 - 1) + 2.8 * 1 = 2.8
    result = (1 - weight_x) * z_x0 + weight_x * z_x1
    if print_details:
        print(f"\nStep 4: Interpolate between zh values")
        print(f"weight_zh = (zh - zh_low) / (zh_high - zh_low) = ({x} - {x0}) / ({x1} - {x0}) = {weight_x}")
        print(f"\nFinal Cf = (1 - weight_zh) * Cf_zh_low + weight_zh * Cf_zh_high")
        print(f"         = (1 - {weight_x}) * {z_x0} + {weight_x} * {z_x1}")
        print(f"         = {result}")
    
    return result

def calculate_cf_alpha(zh, alpha):
    """Calculate correction factor for terrain roughness."""
    zh_values = alpha_coeff['zh']

    # Calculate Cp for each zh value
    cp_values = []
    for zh_val in zh_values:
        a2 = alpha_coeff['a2'][zh_values.index(zh_val)]
        a1 = alpha_coeff['a1'][zh_values.index(zh_val)]
        a0 = alpha_coeff['a0'][zh_values.index(zh_val)]
        cp_values.append(a0 + a1 * alpha + a2 * alpha**2)

    # Interpolate Cp value for the given zh
    return interpolate_1d(zh, zh_values, cp_values, print_details=False, case="calculate_cf_alpha(windward)")

def calculate_cf_pad(zh, pad):
    """Calculate correction factor for plan area density."""
    if not 0 <= zh <= 1:
        raise ValueError(f"zh must be between 0 and 1, got {zh}")
    
    zh_ranges = pad_coeff['zh_ranges']
    
    # Find the appropriate range for the given zh
    for i, (low, high) in enumerate(zh_ranges):
        if low <= zh <= high:
            a3, a2, a1, a0 = pad_coeff['a3'][i], pad_coeff['a2'][i], pad_coeff['a1'][i], pad_coeff['a0'][i]
            return a0 + a1 * pad + a2 * pad**2 + a3 * pad**3
    
    # If we get here, zh wasn't in any range (shouldn't happen if 0 <= zh <= 1)
    raise ValueError(f"No coefficient range found for zh = {zh}")

def calculate_cf_rbh(zh, pad, rbh):
    """Calculate correction factor for relative building height."""
    zh_values = list(rbh_coeff.keys())
    pad_values = rbh_coeff[zh_values[0]]['pad']

    # Calculate Cp for each zh-pad combination
    cp_values = [[0 for _ in pad_values] for _ in zh_values]
    for i, zh_val in enumerate(zh_values):
        for j, pad_val in enumerate(pad_values):
            a3 = rbh_coeff[zh_val]['a3'][j]
            a2 = rbh_coeff[zh_val]['a2'][j]
            a1 = rbh_coeff[zh_val]['a1'][j]
            a0 = rbh_coeff[zh_val]['a0'][j]
            cp_values[i][j] = a0 + a1 * rbh + a2 * rbh**2 + a3 * rbh**3

    # Interpolate Cp value for the given zh and pad
    return interpolate_2d(zh, pad, zh_values, pad_values, cp_values, print_details=False, case="calculate_cf_rbh(windward)")

def calculate_cf_far(zh, xl, pad, far):
    """Calculate correction factor for frontal aspect ratio."""
    if far < 0.5 or far > 4:
        # print(f"Warning: Frontal aspect ratio (far) = {far} for (zh) = {zh}, (xl) = {xl} is outside the valid range [0.5, 4] for the cpcalc method (windward).")
        # Clamp the far value to the nearest valid value
        far = max(0.5, min(far, 4))
        # print(f"Using clamped far value: {far}")

    coeff = far_coeff_s if far <= 1.0 else far_coeff_l
    pad_values = list(coeff.keys())
    zh_values = coeff[pad_values[0]]['zh']

    # Calculate Cp for each pad-zh combination, not necesarrily will all be used for interpolate, but we calculate all to store the values
    cp_values = [[0 for _ in zh_values] for _ in pad_values]
    for i, pad_val in enumerate(pad_values):
        for j, zh_val in enumerate(zh_values):
            if far <= 1.0:
                a1 = coeff[pad_val]['a1'][j]
                a0 = coeff[pad_val]['a0'][j]
                cp_values[i][j] = a0 + a1 * far
            else:
                a1 = coeff[pad_val]['a1'][j]
                a2 = coeff[pad_val]['a2'][j]
                a3 = coeff[pad_val]['a3'][j]
                under_sqrt = a1 * far + a2 / far + a3
                if under_sqrt < 0: # should never happen, because we have clamped the far value to valid range [0.5, 4]
                    print(f"ERROR: Negative value under square root for far={far}, pad={pad}, zh={zh} during far cals(windward), aspect ratios (far, sar) should not less than 0.5 (slender) or greater than 4 (chunky).")
                    print(f"ERROR: using abs(under_sqrt) instead to handle these cases at cp_values[x][y], x(outer_range)={i}, y(inner_range)={j}") 
                    under_sqrt = abs(under_sqrt)
                cp_values[i][j] = np.sqrt(under_sqrt)                    

    # Interpolate Cp value for the given zh and pad
    # pad is x and zh is y, different from rbh because pad is outer list and zh is inner list now, so interpolate zh first then pad
    return interpolate_2d(pad, zh, pad_values, zh_values, cp_values, print_details=False, case="calculate_cf_far(windward)")

def calculate_cf_sar(zh, xl, pad, sar):
    """Calculate correction factor for side aspect ratio."""
    if sar < 0.5 or sar > 4:
        # print(f"Warning: Side aspect ratio (sar) = {sar} for (zh) = {zh}, (xl) = {xl} is outside the valid range [0.5, 4] for the cpcalc method (windward).")
        # Clamp the sar value to the nearest valid value
        sar = max(0.5, min(sar, 4))
        # print(f"Using clamped sar value: {sar}")

    coeff = sar_coeff_s if sar <= 1.0 else sar_coeff_l
    pad_values = list(coeff.keys())
    zh_values = coeff[pad_values[0]]['zh']

    # Calculate Cp for each pad-zh combination, not necesarrily will all be used for interpolate, but we calculate all to store the values
    cp_values = [[0 for _ in zh_values] for _ in pad_values]
    for i, pad_val in enumerate(pad_values):
        for j, zh_val in enumerate(zh_values):
            if sar <= 1.0:
                a1 = coeff[pad_val]['a1'][j]
                a0 = coeff[pad_val]['a0'][j]
                cp_values[i][j] = a0 + a1 * sar
            else:
                a1 = coeff[pad_val]['a1'][j]
                a2 = coeff[pad_val]['a2'][j]
                a3 = coeff[pad_val]['a3'][j]
                under_sqrt = a1 * sar + a2 / sar + a3
                if under_sqrt < 0: # should never happen, because we have clamped the sar value to valid range [0.5, 4]
                    print(f"ERROR: Negative value under square root for sar={sar}, pad={pad}, zh={zh} during sar cals(windward), aspect ratios (far, sar) should not less than 0.5 (slender) or greater than 4 (chunky)..")
                    print(f"ERROR: using abs(under_sqrt) instead to handle these cases at cp_values[x][y], x(outer_range)={i}, y(inner_range)={j}") 
                    under_sqrt = abs(under_sqrt)
                cp_values[i][j] = np.sqrt(under_sqrt)

    # Interpolate Cp value for the given zh and pad
    # pad is x and zh is y, different from rbh because pad is outer list and zh is inner list now, so interpolate zh first then pad
    return interpolate_2d(pad, zh, pad_values, zh_values, cp_values, print_details=False, case="calculate_cf_sar(windward)")

def calculate_cf_anw(zh, anw, xl):
    """Calculate correction factor for wind direction using 2D interpolation."""
    # 0° ≤ anw < 90°
    if not 0 <= anw < 90:
        raise ValueError("Wind angle (anw) for windward cals must be between 0 and 90 degrees.")

    zh_values = list(anw_coeff.keys())
    anw_values = anw_coeff[zh_values[0]]['anw']

    # Calculate Cp for each anw-zh combination
    cp_values = [[0 for _ in anw_values] for _ in zh_values]
    for i, zh_val in enumerate(zh_values):
        for j, anw_val in enumerate(anw_values):
            a3 = anw_coeff[zh_val]['a3'][j]
            a2 = anw_coeff[zh_val]['a2'][j]
            a1 = anw_coeff[zh_val]['a1'][j]
            a0 = anw_coeff[zh_val]['a0'][j]
            cp_values[i][j] = a0 + a1 * xl + a2 * xl**2 + a3 * xl**3

    # print(f"calculate_cf_anw: zh={zh}, xl={xl}, anw={anw}")
    # print(f"zh_values: {zh_values}")
    # print(f"anw_values: {anw_values}")
    # print(f"cp_values shape: {len(cp_values)}x{len(cp_values[0])}")

    # Interpolate Cp value for the given anw and zh
    return interpolate_2d(zh, anw, zh_values, anw_values, cp_values, print_details=False, case="calculate_cf_anw(windward)")

def calculate_final_cp(reference_cp, cf_alpha, cf_pad, cf_rbh, cf_far, cf_sar, cf_anw):
    """Calculate the final Cp value by multiplying the reference Cp with all correction factors."""
    return reference_cp * cf_alpha * cf_pad * cf_rbh * cf_far * cf_sar * cf_anw

def calculate_cp_windward(building_height, building_width, building_length, 
                 surrounding_height, surrounding_density,
                 terrain_roughness, wind_angle, 
                 calculation_points):
    """
    Calculate Cp values for given building and environmental parameters.
    
    :param building_height: Height of the building (m)
    :param building_width: Width of the building (m)
    :param building_length: Length of the building (m)
    :param surrounding_height: Average height of surrounding buildings (m) within the considered circular area
    :param surrounding_density: Density of surrounding buildings (0-1), total building area / total land area
    :param terrain_roughness: Terrain roughness coefficient (α)
    :param wind_angle: Wind incident angle (degrees)
    :param calculation_points: List of tuples (zh, xl) for each point to calculate Cp
    :return: Dictionary of Cp values for each calculation point
    """
    
    # Step 1: Calculate derived parameters
    far, sar, pad, rbh = calculate_derived_parameters(building_height, building_width, building_length, 
                                                      surrounding_height, surrounding_density)
    
    # Step 2: Calculate reference Cp for each point
    reference_cps = {}
    for point in calculation_points:
        zh, xl = point
        reference_cp = calculate_reference_cp(zh)
        reference_cps[point] = reference_cp

    # # Optionally, print the results for clarity
    # print("Reference Cp values:")
    # for point, cp in reference_cps.items():
    #     print(f"Point (zh={point[0]}, xl={point[1]}): Reference Cp = {cp:.4f}")
    
    # Step 3: Calculate correction factors for each point, function similar to Step 2 but in dictionary comprehension
    # zh is clamped in range [0.1, 0.9]
    cf_alphas = {(zh, xl): calculate_cf_alpha(zh, terrain_roughness) for zh, xl in calculation_points}
    # tables give range 0-1 so no need to clamp
    cf_pads = {(zh, xl): calculate_cf_pad(zh, pad) for zh, xl in calculation_points}
    # pad values are clapmed in range [0, 25], zh_values are clamped in range [0.07, 0.93]
    cf_rbhs = {(zh, xl): calculate_cf_rbh(zh, pad, rbh) for zh, xl in calculation_points}
    # pad values are clamped in range [0, 12.5], zh_values are clamped in range [0.07, 0.93], for far>1, under_sqrt could be negative and set to abs(under_sqrt) if so
    cf_fars = {(zh, xl): calculate_cf_far(zh, xl, pad, far) for zh, xl in calculation_points}
    # pad values are clamped in range [0, 12.5], zh_values are clamped in range [0.07, 0.93], for sar>1, under_sqrt could be negative and set to abs(under_sqrt) if so
    cf_sars = {(zh, xl): calculate_cf_sar(zh, xl, pad, sar) for zh, xl in calculation_points}
    cf_anws = {(zh, xl): calculate_cf_anw(zh, wind_angle, xl) for zh, xl in calculation_points} 
    
    # Step 4: Calculate final Cp values
    final_cps = {}
    # extract the reference_cp, cf_alpha, cf_pad, cf_rbh, cf_far, cf_sar, cf_anw for each point
    for point in calculation_points:
        zh, xl = point # relative vertical position (zh), relative horizontal position (xl),
        ref_cp = reference_cps[point]
        cf_alpha = cf_alphas[point]
        cf_pad = cf_pads[point]
        cf_rbh = cf_rbhs[point]
        cf_far = cf_fars[point]
        cf_sar = cf_sars[point]
        cf_anw = cf_anws[point]
        
        final_cps[point] = calculate_final_cp(ref_cp, cf_alpha, cf_pad, cf_rbh, cf_far, cf_sar, cf_anw)
    
    return final_cps

# Example usage
if __name__ == "__main__":
    # Example input parameters
    building_height = 30  # Height of the building (m)
    building_width = 20  # Width of the building (m)
    building_length = 40  # Length of the building (m)
    surrounding_height = 25  # Average height of surrounding buildings (m) within the considered circular area
    surrounding_density = 0.2  # 0-1, Density of surrounding buildings (0-1), total building area / total land area
    terrain_roughness = 0.26  # Suburban area, will be corrected based on zh
    # # Velocity profile exponent (α) values:
    # # Description: These are typical values for the velocity profile exponent based on terrain type.
    # alpha_values = {
    #     0.12: "level surface with very small obstructions, grassland",
    #     0.26: "rolling or level surface broken by numerous obstructions such as trees or small houses",
    #     0.34: "heterogeneous surface with structures larger than one storey",
    #     0.38: "heavily built-up metropolitan area"
    # }
    wind_angle = 45  # degrees, must be between 0 and 90 for windward side
    # (zh, xl) pairs, all should within [0, 1], zh is the relative height, xl is the horizontal displacement
    calculation_points = [(0.1, 0.5), (0.5, 0.5), (0.9, 0.5)]  

    # Calculate Cp values
    cp_values = calculate_cp_windward(building_height, building_width, building_length,
                             surrounding_height, surrounding_density,
                             terrain_roughness, wind_angle,
                             calculation_points)

    # Print results
    print("Calculated Cp values:")
    for point, cp in cp_values.items():
        print(f"Point (zh={point[0]}, xl={point[1]}): Cp = {cp:.4f}")