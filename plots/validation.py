import matplotlib.pyplot as plt
import numpy as np

# Labels and title
plt.rcParams['font.family'] = 'Times New Roman'

# Data with correct error percentages from the table
hong_kong_data = {
    'predicted': [159.1],
    'actual': [154.2],
    'type': ['Private Residential'],
    'error': [3.2]  # Error from table
}

paris_data = {
    'predicted': [286.8, 198.7],
    'actual': [283.2, 182.7],
    'type': ['Public', 'Residential'],
    'error': [1.3, 8.8]  # Errors from table
}

san_francisco_data = {
    'predicted': [120.4, 109.0],
    'actual': [113.5, 112.5],
    'type': ['Commercial', 'Residential'],
    'error': [6.1, -3.1]  # Errors from table
}

singapore_data = {
    'predicted': [190.1, 168.6, 403.6, 243.4, 216.1],
    'actual': [227.0, 159.4, 371.0, 187.0, 218.0],
    'type': ['Mixed Use', 'Residential', 'Healthcare', 'Education', 'Civic'],
    'error': [-16.3, 5.8, 8.8, 30.2, -0.9]  # Errors from table
}

# Create figure with specific size and DPI
plt.figure(figsize=(12, 9), dpi=800)
plt.style.use('grayscale')
# ['Solarize_Light2', '_classic_test_patch', '_mpl-gallery', '_mpl-gallery-nogrid', 'bmh', 'classic', 'dark_background', 'fast', 
# 'fivethirtyeight', 'ggplot', 'grayscale', 'seaborn-v0_8', 'seaborn-v0_8-bright', 'seaborn-v0_8-colorblind', 'seaborn-v0_8-dark', 
# 'seaborn-v0_8-dark-palette', 'seaborn-v0_8-darkgrid', 'seaborn-v0_8-deep', 'seaborn-v0_8-muted', 'seaborn-v0_8-notebook', 'seaborn-v0_8-paper', 
# 'seaborn-v0_8-pastel', 'seaborn-v0_8-poster', 'seaborn-v0_8-talk', 'seaborn-v0_8-ticks', 'seaborn-v0_8-white', 'seaborn-v0_8-whitegrid', 
# 'tableau-colorblind10']
# print(plt.style.available)

# Create shaded area for ±10% region (but don't add to legend)
x = np.array([0, 500])
y1 = x * 0.9
y2 = x * 1.1
plt.fill_between(x, y1, y2, alpha=0.2, color='gray')

# Plot the perfect prediction line and bounds
plt.plot([0, 500], [0, 500], 'k-', linewidth=2, label='Perfect Prediction')
plt.plot([0, 500], [0, 450], 'k--', linewidth=1.5, dashes=(3, 3), label='±10% Bounds')
plt.plot([0, 500], [0, 550], 'k--', linewidth=1.5, dashes=(3, 3))

def plot_jurisdiction(data, color, label):
    for i in range(len(data['predicted'])):
        plt.scatter(data['predicted'][i], data['actual'][i],
                   c=color, s=200, alpha=0.7,
                   edgecolors='white', linewidth=1,
                   label=label if i == 0 else "")
        
        error = data['error'][i]
        pred, act = data['predicted'][i], data['actual'][i]
        building_type = data['type'][i]
        label_text = f"{building_type}\n({pred:.1f}, {act:.1f})\n{error:+.1f}%"
        
        # Refined positioning with smaller offsets
        if pred > 350:  # Healthcare in Singapore
            xy_offset = (12, -15)
        elif 285 < pred < 290:  # Paris public
            xy_offset = (12, -8)
        elif 240 < pred < 250:  # Education in Singapore
            xy_offset = (12, 12)
        elif 210 < pred < 220:  # Singapore Civic
            xy_offset = (-35, 35)
        elif 195 < pred < 200:  # Paris residential
            xy_offset = (8, -25)
        elif 190 < pred < 195:  # Mixed use Singapore
            xy_offset = (-75, -5)
        elif 165 < pred < 170:  # Singapore residential
            xy_offset = (0, -35)
        elif 155 < pred < 160:  # Hong Kong residential
            xy_offset = (-85, 10)
        elif 120 < pred < 121:  # SF commercial
            xy_offset = (5, -25)
        elif 105 < pred < 110:  # SF residential
            xy_offset = (-75, 10)

        plt.annotate(label_text,
                    (pred, act),
                    xytext=xy_offset,
                    textcoords='offset points',
                    fontsize=12,
                    color='darkslategray',
                    va='center', 
                    fontweight='bold',
                    fontfamily='Times New Roman')

# Plot each jurisdiction
plot_jurisdiction(hong_kong_data, '#fd8d3c', 'Hong Kong')
plot_jurisdiction(paris_data, '#4575b4', 'Paris')
plot_jurisdiction(san_francisco_data, '#74c476', 'San Francisco')
plot_jurisdiction(singapore_data, '#df65b0', 'Singapore')

# Set plot limits and aspect ratio
plt.xlim(0, 500)
plt.ylim(0, 500)
plt.gca().set_aspect('equal')

# Customize grid
plt.grid(True, linestyle=':', alpha=0.4, color='gray')


plt.xlabel('Predicted EUI (kWh/m²)', fontsize=18, fontweight='bold', fontfamily='Times New Roman')
plt.ylabel('Actual EUI (kWh/m²)', fontsize=18, fontweight='bold', fontfamily='Times New Roman')
plt.title('Hypercube Validation', fontsize=20, fontweight='bold', pad=20, fontfamily='Times New Roman')

# Enhance tick labels
plt.xticks(fontsize=14)
plt.yticks(fontsize=14)

# Create legend with consistent marker sizes
legend = plt.legend(loc='center left', bbox_to_anchor=(1.02, 0.5), 
                   frameon=False,
                   title='Legend',
                   edgecolor='gray',
                   scatterpoints=1,
                   markerscale=1,
                   prop={'family': 'Times New Roman'})
# Customize legend text
plt.setp(legend.get_texts(), fontsize=14, fontfamily='Times New Roman')  # for legend text
plt.setp(legend.get_title(), fontsize=18, fontfamily='Times New Roman', fontweight='bold') # for legend title

legend.get_title().set_fontfamily('Times New Roman')

legend.get_frame().set_alpha(0.9)

# Adjust layout
plt.tight_layout()

# plt.show()
plt.savefig('UDSEM/plots/validation.svg', format='svg', transparent=True, bbox_inches='tight')