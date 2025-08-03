# 1. Terrain roughness (α) coefficients:
# Description: These coefficients are used to calculate the correction factor for terrain roughness.
# Equation: Cf_α(zh) = a0 + a1(α) + a2(α)²
# Usage: Interpolate between zh values, then use the equation with the given α value.
alpha_coeff = {
    'zh': [0.1, 0.3, 0.5, 0.7, 0.9],
    'a2': [-14.368685, -13.490491, -8.775919, -4.662405, 2.382908],
    'a1': [4.520431, 4.101437, 1.322245, -0.929782, -4.837467],
    'a0': [0.0667639, 0.706052, 1.088822, 1.395398, 1.940878]
}

# 2. Plan area density (pad) coefficients:
# Description: These coefficients are used to calculate the correction factor for plan area density.
# Equation: Cf_pad(zh) = a0 + a1(pad) + a2(pad)² + a3(pad)³ + a4(pad)⁴ + a5(pad)⁵
# Usage: Select the appropriate zh value, then use the equation with the given pad value.
pad_coeff = {
    'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
    'a5': [9.118209e-08, 5.934754e-08, 5.052791e-08, 5.595805e-08, 5.553558e-08, 6.211419e-08],
    'a4': [-1.050363e-05, -6.708652e-06, -5.537346e-06, -6.121612e-06, -5.931215e-06, -6.759794e-06],
    'a3': [3.932533e-04, 2.340744e-04, 1.722449e-04, 1.8897e-04, 1.719758e-04, 2.024378e-04],
    'a2': [-4.734698e-03, -1.943067e-03, -3.926684e-04, -3.177597e-04, 3.013991e-04, 1.182029e-04],
    'a1': [-0.015304, -0.031483, -0.046517, -0.051446, -0.059971, -0.065764],
    'a0': [1.047295, 1.043295, 1.034663, 1.032759, 1.037969, 1.033975]
}

# 3. Relative building height (rbh) coefficients:
# Description: These coefficients are used to calculate the correction factor for relative building height.
# Equation: Cf_rbh(zh, pad) = a0 + a1(rbh) + a2(rbh)²
# Usage: Select the appropriate zh and pad values, then use the equation with the given rbh value.
rbh_coeff = {
    0.07: {
        'pad': [0.00, 5.00, 6.25, 12.50],
        'a2': [0.0, 0.0, 0.0, 0.0],
        'a1': [0.547959, 0.625743, 0.859533, 1.710552],
        'a0': [0.465538, 0.308268, 0.107587, -0.681624]
    },
    0.20: {
        'pad': [0.00, 5.00, 6.25, 12.50],
        'a2': [0.0, 0.0, 0.123639, 0.080103],
        'a1': [0.473757, 0.636732, 0.432008, 1.471191],
        'a0': [0.527487, 0.294108, 0.44064, -0.547645]
    },
    0.40: {
        'pad': [0.00, 5.00, 6.25, 12.50],
        'a2': [-0.043739, 0.054539, 0.100427, 0.175853],
        'a1': [0.599345, 0.299349, 0.35117, 0.568029],
        'a0': [0.427938, 0.645489, 0.483096, 0.223168]
    },
    0.60: {
        'pad': [0.00, 5.00, 6.25, 12.50],
        'a2': [-0.069086, 0.029377, 0.066082, 0.145046],
        'a1': [0.793503, 0.402683, 0.524015, 0.567979],
        'a0': [0.287883, 0.594877, 0.376383, 0.264523]
    },
    0.80: {
        'pad': [0.00, 5.00, 6.25, 12.50],
        'a2': [-0.036376, 0.011009, -1.58012e-03, 0.09395],
        'a1': [0.781825, 0.55164, 1.127839, 1.114736],
        'a0': [0.258777, 0.435343, -0.084281, -0.111437]
    },
    0.93: {
        'pad': [0.00, 5.00, 6.25, 12.50],
        'a2': [2.138076e-03, 0.03126, 0.102993, 0.202243],
        'a1': [0.655048, 0.526521, 0.946754, 1.119405],
        'a0': [0.38064, 0.418668, -0.122071, -0.353569]
    }
}

# 4. Frontal aspect ratio (far) coefficients:
# Description: These coefficients are used to calculate the correction factor for frontal aspect ratio.
# Equation: Cf_far(zh, pad) = a0 + a1(far) for far < 1.0
# Usage: Select the appropriate zh and pad values, then use the equation with the given far value.
far_coeff_s = {
    0.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.77, 0.694, 0.624, 0.6, 0.666, 0.55],
        'a0': [0.23, 0.306, 0.376, 0.4, 0.334, 0.45],
    },
    5.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [1.31, 1.096, 1.048, 1.096, 1.142, 1.042],
        'a0': [-0.31, -0.096, -0.048, -0.096, -0.142, -0.042],
    },
    7.5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [1.32, 1.17, 1.142, 1.17, 1.292, 1.25],
        'a0': [-0.32, -0.17, -0.142, -0.17, -0.292, -0.25],
    },
    10.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [1.302, 1.166, 1.12, 1.25, 1.428, 1.428],
        'a0': [-0.302, -0.166, -0.12, -0.25, -0.428, -0.428],
    },
    12.5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [1.366, 1.174, 1.166, 1.244, 1.4, 1.412],
        'a0': [-0.366, -0.174, -0.166, -0.244, -0.4, -0.412],
    },
}

# Equation: Cf_far(zh, pad) = sqrt(a1(far) + a2/far + a3) for far > 1.0
far_coeff_l = {
    0.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.391319, 0.208852, 0.176644, 0.222872, 0.352525, 0.409298],
        'a2': [0.275277, 0.045117, 0.135403, 0.219437, 0.51124, 0.101415],
        'a3': [0.305879, 0.727577, 0.657545, 0.5177, 0.095033, 0.461285]
    },
    5.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.313066, 0.262845, 0.198393, 0.202255, 0.266436, 0.378433],
        'a2': [1.29096, 1.187068, 0.852449, 0.824728, 0.989084, 0.831703],
        'a3': [-0.679717, -0.511316, -0.107538, -0.109405, -0.34636, -0.27258]
    },
    7.5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.355636, 0.256393, 0.195066, 0.179345, 0.248347, 0.286457],
        'a2': [1.865418, 1.501845, 1.248485, 1.132885, 1.426085, 1.200878],
        'a3': [-1.293254, -0.83996, -0.513001, -0.406631, -0.79038, -0.562477]
    },
    10.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.162696, 0.14259, 0.072493, 0.062272, 0.116832, 0.111723],
        'a2': [1.401255, 1.382313, 1.036706, 0.956828, 1.191314, 0.959598],
        'a3': [-0.650645, -0.611037, -0.199349, -0.131138, -0.445541, -0.190495]
    },
    12.5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.187639, 0.113114, 0.090391, 0.058215, 0.138563, 0.115601],
        'a2': [1.532033, 1.30869, 1.096843, 0.921987, 1.304438, 1.108345],
        'a3': [-0.830662, -0.518821, -0.281639, -0.086177, -0.561468, -0.337801]
    },
}

# 5. Side aspect ratio (sar) coefficients:
# Description: These coefficients are used to calculate the correction factor for side aspect ratio.
# Equation: Cf_sar(zh, pad) = a0 + a1(sar) for sar < 1.0
# Usage: Select the appropriate zh and pad values, then use the equation with the given sar value.
sar_coeff_s = {
    0.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [-0.462, -0.444, -0.5, -0.6, -0.666, -0.986],
        'a0': [1.462, 1.444, 1.5, 1.6, 1.666, 1.986]
    },
    5.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.62, 0.484, 0.286, 0.322, 0.358, 0.124],
        'a0': [0.38, 0.516, 0.714, 0.678, 0.642, 0.876]
    },
    7.5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.56, 0.416, 0.358, 0.378, 0.416, 6.245004e-17],
        'a0': [0.44, 0.584, 0.642, 0.622, 0.584, 1.0]
    },
    10.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.418, 0.374, 0.28, 0.334, 0.286, 0.058],
        'a0': [0.582, 0.626, 0.72, 0.666, 0.714, 0.942]
    },
    12.5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [0.586, 0.392, 0.208, 0.088, 0.2, -0.118],
        'a0': [0.414, 0.608, 0.792, 0.912, 0.8, 1.118]
    }
}

# Equation: Cf_sar(zh, pad) = sqrt(a1(sar) + a2/sar + a3) for sar > 1.0
sar_coeff_l = {
    0.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [1.549121, 1.293432, 0.818276, 0.622491, 0.431822, 1.15475],
        'a2': [4.008955, 3.376296, 2.757414, 2.463733, 2.206986, 3.567738],
        'a3': [-4.558076, -3.669728, -2.575691, -2.086225, -1.638808, -3.722488]
    },
    5.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [1.234668, 1.086419, 1.110227, 1.248462, 1.158504, 0.924129],
        'a2': [3.821814, 3.381557, 3.330677, 3.745386, 3.817008, 3.214321],
        'a3': [-4.056482, -3.467976, -3.440903, -3.993848, -3.975512, -3.13845]
    },
    7.5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [1.6176, 1.405914, 1.39227, 1.446764, 1.541118, 1.395],
        'a2': [4.7352, 4.082196, 4.047642, 4.209078, 4.623354, 4.185],
        'a3': [-5.352801, -4.48811, -4.439912, -4.655842, -5.164472, -4.58]
    },
    10.0: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [1.728091, 1.675056, 1.632, 1.623354, 2.133661, 2.099225],
        'a2': [5.065453, 4.762584, 4.6368, 4.746708, 5.767382, 5.670099],
        'a3': [-5.793544, -5.437641, -5.2688, -5.370063, -6.900996, -6.769291]
    },
    12.5: {
        'zh': [0.07, 0.20, 0.40, 0.60, 0.80, 0.93],
        'a1': [2.249115, 2.121972, 1.99874, 2.373076, 2.133851, 2.204859],
        'a2': [6.239501, 5.826368, 5.578012, 6.268238, 5.94792, 6.021059],
        'a3': [-7.488376, -6.948252, -6.576709, -7.641063, -7.081692, -7.225708]
    }
}

# 6. Wind direction (anw) coefficients:
# Description: These coefficients are used to calculate the correction factor for wind direction and horizontal position.
# Equation: Cf_anw(zh, xl) = a0 + a1(xl) + a2(xl)² + a3(xl)³ + a4(xl)⁴
anw_coeff = {
    0.50: {
        'anw': [90.0, 110.0, 130.0, 160.0, 180.0],
        'a4': [0.0, 0.0, 0.0, 0.0, 0.0],
        'a3': [9.325952, 2.526807, 0.200855, 0.861888, 4.145989e-16],
        'a2': [-16.031002, -5.145221, -1.520047, -1.966841, -0.107692],
        'a1': [6.08061, 3.28289, 1.734472, 1.561282, 0.107692],
        'a0': [2.162909, 1.400238, 1.275364, 0.923007, 0.975846]
    },
    0.70: {
        'anw': [90.0, 110.0, 130.0, 160.0, 180.0],
        'a4': [0.0, 0.0, 0.0, 0.0, 0.0],
        'a3': [11.862859, 1.79934, -0.069542, 1.003108, 3.88578e-16],
        'a2': [-19.086364, -2.526981, 0.404196, -0.873077, 0.449883],
        'a1': [6.79763, 1.326103, 0.124611, 0.398465, -0.449883],
        'a0': [2.204853, 1.631755, 1.506259, 1.093671, 1.102028]
    },
    0.90: {
        'anw': [90.0, 110.0, 130.0, 160.0, 180.0],
        'a4': [-13.234266, -18.269231, -9.985431, -8.458625, -6.555944],
        'a3': [47.482906, 38.486402, 17.831974, 17.902681, 13.106061],
        'a2': [-48.637238, -24.083741, -8.056789, -10.191521, -7.364394],
        'a1': [13.933178, 4.338003, 0.346156, 1.433689, 0.809767],
        'a0': [2.493133, 1.973497, 1.844014, 1.232881, 1.244049]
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
    a = -0.079239
    b = 0.542317
    c = -0.496769
    d = -0.331533
    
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
    # Ensure x is within the range of x_data
    # Case 1 (x = 4): No change, 4 is within range
    # Case 2 (x = 10): x is clamped to 9 (max of x_data)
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
    # Case 1: weight = (4 - 3) / (5 - 3) = 0.5, basically 50% its distance to the upper value, so lower and upper values both have 50% influence
    # Case 2: weight = (9 - 7) / (9 - 7) = 1.0, basically 100% its distance to the upper value, so only upper value has influence
    weight = (x - x0) / (x1 - x0) # (x - lower_value) / (upper_value - lower_value)
    # Case 1: result = 0.5 * 30 + 0.5 * 50 = 40
    # Case 2: result = 0 * 70 + 1 * 90 = 90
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
    # After the loops:
    # Case 1: x0 = 0, x1 = 1, y0 = 5, y1 = 10
    # Case 2: x0 = 1, x1 = 2, y0 = 5, y1 = 10
        
    if print_details:
        print(f"\nStep 1: Identify the nearest tabulated values")
        print(f"For zh: zh_low = {x0}, zh_high = {x1}")
        print(f"For pad: pad_low = {y0}, pad_high = {y1}")
        
        print(f"\nStep 2: Calculate correction factors for the four corner points")
        print(f"1. (zh={x0}, pad={y0}): Cf1 = {z_data[i][j]}")
        print(f"2. (zh={x0}, pad={y1}): Cf2 = {z_data[i][j+1]}")
        print(f"3. (zh={x1}, pad={y0}): Cf3 = {z_data[i+1][j]}")
        print(f"4. (zh={x1}, pad={y1}): Cf4 = {z_data[i+1][j+1]}")
    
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
    return interpolate_1d(zh, zh_values, cp_values, print_details=False, case="calculate_cf_alpha(leeward)")

def calculate_cf_pad(zh, pad):
    """Calculate correction factor for plan area density."""
    zh_values = pad_coeff['zh']

    # Calculate Cp for each zh value
    cp_values = []
    for zh_val in zh_values:
        a5 = pad_coeff['a5'][zh_values.index(zh_val)]
        a4 = pad_coeff['a4'][zh_values.index(zh_val)]
        a3 = pad_coeff['a3'][zh_values.index(zh_val)]
        a2 = pad_coeff['a2'][zh_values.index(zh_val)]
        a1 = pad_coeff['a1'][zh_values.index(zh_val)]
        a0 = pad_coeff['a0'][zh_values.index(zh_val)]
        cp_values.append(a0 + a1 * pad + a2 * pad**2 + a3 * pad**3 + a4 * pad**4 + a5 * pad**5)

    # Interpolate Cp value for the given zh
    return interpolate_1d(zh, zh_values, cp_values, print_details=False, case="calculate_cf_pad(leeward)")

def calculate_cf_rbh(zh, pad, rbh):
    """Calculate correction factor for relative building height."""
    zh_values = list(rbh_coeff.keys())
    pad_values = rbh_coeff[zh_values[0]]['pad']

    # Calculate Cp for each zh-pad combination
    cp_values = [[0 for _ in pad_values] for _ in zh_values]
    for i, zh_val in enumerate(zh_values):
        for j, pad_val in enumerate(pad_values):
            a2 = rbh_coeff[zh_val]['a2'][j]
            a1 = rbh_coeff[zh_val]['a1'][j]
            a0 = rbh_coeff[zh_val]['a0'][j]
            cp_values[i][j] = a0 + a1 * rbh + a2 * rbh**2


    # Interpolate Cp value for the given zh and pad
    return interpolate_2d(zh, pad, zh_values, pad_values, cp_values, print_details=False, case="calculate_cf_rbh(leeward)")

def calculate_cf_far(zh, xl, pad, far):
    """Calculate correction factor for frontal aspect ratio."""
    if far < 0.5 or far > 4:
        # print(f"Warning: Frontal aspect ratio (far) = {far} for (zh) = {zh}, (xl) = {xl} is outside the valid range [0.5, 4] for the cpcalc method (leeward).")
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
                    print(f"ERROR: Negative value under square root for far={far}, pad={pad}, zh={zh} during far cals(leeward), aspect ratios (far, sar) should not less than 0.5 (slender) or greater than 4 (chunky).")
                    print(f"ERROR: using abs(under_sqrt) instead to handle these cases at cp_values[x][y], x(outer_range)={i}, y(inner_range)={j}") 
                    under_sqrt = abs(under_sqrt)
                cp_values[i][j] = np.sqrt(under_sqrt)

    # Interpolate Cp value for the given zh and pad
    # pad is x and zh is y, different from rbh because pad is outer list and zh is inner list now, so interpolate zh first then pad
    return interpolate_2d(pad, zh, pad_values, zh_values, cp_values, print_details=False, case="calculate_cf_far(leeward)")

def calculate_cf_sar(zh, xl, pad, sar):
    """Calculate correction factor for side aspect ratio."""
    if sar < 0.5 or sar > 4:
        # print(f"Warning: Side aspect ratio (sar) = {sar} for (zh) = {zh}, (xl) = {xl} is outside the valid range [0.5, 4] for the cpcalc method (leeward).")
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
                    print(f"ERROR: Negative value under square root for sar={sar}, pad={pad}, zh={zh} during sar cals(leeward), aspect ratios (far, sar) should not less than 0.5 (slender) or greater than 4 (chunky)..")
                    print(f"ERROR: using abs(under_sqrt) instead to handle these cases at cp_values[x][y], x(outer_range)={i}, y(inner_range)={j}") 
                    under_sqrt = abs(under_sqrt)
                cp_values[i][j] = np.sqrt(under_sqrt)

    # Interpolate Cp value for the given zh and pad
    # pad is x and zh is y, different from rbh because pad is outer list and zh is inner list now, so interpolate zh first then pad
    return interpolate_2d(pad, zh, pad_values, zh_values, cp_values, print_details=False, case="calculate_cf_sar(leeward)")

def calculate_cf_anw(zh, anw, xl):
    """Calculate correction factor for wind direction using 2D interpolation."""
    # 90° ≤ anw ≤ 180°
    if not 90 <= anw <= 180:
        raise ValueError("Wind angle (anw) for leeward cals must be between 90 and 180 degrees.")

    zh_values = list(anw_coeff.keys())
    anw_values = anw_coeff[zh_values[0]]['anw']

    # Calculate Cp for each anw-zh combination
    cp_values = [[0 for _ in anw_values] for _ in zh_values]
    for i, zh_val in enumerate(zh_values):
        for j, anw_val in enumerate(anw_values):
            a4 = anw_coeff[zh_val]['a4'][j]
            a3 = anw_coeff[zh_val]['a3'][j]
            a2 = anw_coeff[zh_val]['a2'][j]
            a1 = anw_coeff[zh_val]['a1'][j]
            a0 = anw_coeff[zh_val]['a0'][j]
            cp_values[i][j] = a0 + a1 * xl + a2 * xl**2 + a3 * xl**3 + a4 * xl**4

    # print(f"calculate_cf_anw: zh={zh}, xl={xl}, anw={anw}")
    # print(f"zh_values: {zh_values}")
    # print(f"anw_values: {anw_values}")
    # print(f"cp_values shape: {len(cp_values)}x{len(cp_values[0])}")

    # Interpolate Cp value for the given anw and zh
    return interpolate_2d(zh, anw, zh_values, anw_values, cp_values, print_details=False, case="calculate_cf_anw(leeward)")

def calculate_final_cp(reference_cp, cf_alpha, cf_pad, cf_rbh, cf_far, cf_sar, cf_anw):
    """Calculate the final Cp value by multiplying the reference Cp with all correction factors."""
    return reference_cp * cf_alpha * cf_pad * cf_rbh * cf_far * cf_sar * cf_anw

def calculate_cp_leeward(building_height, building_width, building_length, 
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

    # Step 3: Calculate correction factors for each point, function similar to Step 2 but in dictionary comprehension
    # zh is clamped in range [0.1, 0.9]
    cf_alphas = {(zh, xl): calculate_cf_alpha(zh, terrain_roughness) for zh, xl in calculation_points}
    # zh is clamped in range [0.07, 0.93]
    cf_pads = {(zh, xl): calculate_cf_pad(zh, pad) for zh, xl in calculation_points}
    # pad values are clapmed in range [0, 12.5], zh_values are clamped in range [0.07, 0.93]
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
    wind_angle = 120  # degrees, must be between 90 and 180 for leeward side
    # (zh, xl) pairs, all should within [0, 1], zh is the relative height, xl is the horizontal displacement
    calculation_points = [(0.1, 0.5), (0.5, 0.5), (0.9, 0.5)]  

    # Calculate Cp values
    cp_values = calculate_cp_leeward(building_height, building_width, building_length,
                             surrounding_height, surrounding_density,
                             terrain_roughness, wind_angle,
                             calculation_points)

    # Print results
    print("Calculated Cp values:")
    for point, cp in cp_values.items():
        print(f"Point (zh={point[0]}, xl={point[1]}): Cp = {cp:.4f}")