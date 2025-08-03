from matplotlib.ticker import MaxNLocator
import matplotlib.pyplot as plt
import numpy as np
import os
import pandas as pd
from scipy.stats import gaussian_kde

plt.rcParams['font.family'] = 'Times New Roman'

def load_city_data(base_path):
    """Load data for all cities and return a dictionary of dataframes."""
    city_paths = {
        'Hong Kong': f'{base_path}/HK/HK_4_N/segments_results/building_level_summary.csv',
        'Paris': f'{base_path}/PAR/PAR_6_N/segments_results/building_level_summary.csv',
        'San Francisco': f'{base_path}/SF/SF_3_N/segments_results/building_level_summary.csv',
        'Singapore': f'{base_path}/SG/SG_7/segments_results/building_level_summary.csv'
    }
    
    city_data = {}
    for city, path in city_paths.items():
        try:
            df = pd.read_csv(path)
            df['City'] = city
            # Add specific handling for Hong Kong NOT_IDENTIFIED buildings
            if city == 'Hong Kong':
                df['Class Name'] = df['Class Name'].replace('NOT_IDENTIFIED', 'UNCLASSIFIED')            
            city_data[city] = df
        except Exception as e:
            print(f"Error loading data for {city}: {e}")
    
    return city_data

def visualize_multi_city_eui(city_data, num_bins=20, output_dir=None):
    """Generate EUI distribution visualization for multiple cities."""
    category_colors = {
        'Heating': '#FF6B6B',
        'Cooling': '#4ECDC4',
        'Lighting': '#FFD93D',
        'Equipment': '#95A5A6'
    }
    
# Create figure
    fig = plt.figure(figsize=(16, 22))
        
    # First get the number of building types for each city
    num_types = {city: len(df['Class Name'].unique()) for city, df in city_data.items()}
    
    # Create the GridSpecs without extra row for title
    gridspecs = {
        'Hong Kong': plt.GridSpec(num_types['Hong Kong'], 1,  # Removed +1
                                left=0.12, right=0.48, top=0.95, bottom=0.55, hspace=0.25),
        'Paris': plt.GridSpec(num_types['Paris'], 1,  # Removed +1
                            left=0.58, right=0.94, top=0.95, bottom=0.55, hspace=0.25),
        'Singapore': plt.GridSpec(num_types['Singapore'], 1,  # Removed +1
                                left=0.12, right=0.48, top=0.5, bottom=0.05, hspace=0.5),
        'San Francisco': plt.GridSpec(num_types['San Francisco'], 1,  # Removed +1
                                    left=0.58, right=0.94, top=0.5, bottom=0.05, hspace=0.5)
    }
    
    def plot_building_type(ax, building_class, data):
        eui_values = data['EUI[kWh/m2]']
        n_buildings = len(data)
        
        bins = np.linspace(0, max(eui_values) * 1.05 + 1e-6, num_bins + 1)
        counts, bins, _ = ax.hist(eui_values, bins=bins)
        ax.clear()
        
        bin_indices = np.digitize(eui_values, bins, right=True) - 1
        bin_indices[bin_indices == -1] = 0
        bin_indices[bin_indices == len(bins) - 1] = len(bins) - 2
        
        bottom = np.zeros(len(counts))
        for category, color in category_colors.items():
            category_proportions = data[f'{category}_Intensity_[kWh/m2]'] / data['EUI[kWh/m2]']
            next_counts = np.zeros(len(counts))
            
            for i in range(len(counts)):
                bin_mask = bin_indices == i
                if np.any(bin_mask):
                    next_counts[i] = counts[i] * np.mean(category_proportions[bin_mask])
            
            ax.bar(bins[:-1], next_counts, width=np.diff(bins)[0],
                  bottom=bottom, alpha=0.8, label=category,
                  color=color, edgecolor='black', linewidth=0.5)
            bottom += next_counts
        
        if len(eui_values) > 1:
            kde = gaussian_kde(eui_values)
            x_range = np.linspace(0, max(bins), 200)
            kde_values = kde(x_range)
            scaling_factor = max(counts) / max(kde_values) if max(kde_values) > 0 else 1
            ax.plot(x_range, kde_values * scaling_factor, '-',
                   color='black', linewidth=2)
        
        weighted_mean = data['Building_Energy_[kWh](/2)'].sum() / data['Conditioned_Area_[m2](/2)'].sum()
        ax.axvline(x=weighted_mean, color='black', linestyle='--', 
                  label=f'Mean: {weighted_mean:.1f}', linewidth=2)
        
        # Remove all axis labels from individual plots
        ax.set_xlabel('')
        ax.set_ylabel('')
        ax.set_title(f'{building_class} (n={n_buildings})',
                    fontsize=10, pad=5, y=1.0, fontfamily='Times New Roman')
        
        ax.set_xlim(left=0)
        ax.set_ylim(bottom=0)
        ax.tick_params(labelsize=8)
        ax.grid(True, linestyle='--', alpha=0.3)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))

        # # Remove spines/frames from individual subplots
        # ax.spines['top'].set_visible(False)
        # ax.spines['right'].set_visible(False)
        # ax.spines['left'].set_visible(False)
        # ax.spines['bottom'].set_visible(False)

        return ax
    
    # Plot each city
    for city, df in city_data.items():
        gs = gridspecs[city]
        
        # Add city title as text in figure coordinates instead of as a subplot
        if city in ['Hong Kong', 'Paris']:
            y_pos = 0.97  # Top row titles
        else:
            y_pos = 0.52  # Bottom row titles
            
        x_pos = 0.3 if city in ['Hong Kong', 'Singapore'] else 0.76
        fig.text(x_pos, y_pos, city, ha='center', va='center', 
                fontsize=20, fontweight='bold', fontfamily='Times New Roman')
        
        # Plot building types
        building_types = sorted(df['Class Name'].unique())
        for idx, building_class in enumerate(building_types):
            class_data = df[df['Class Name'] == building_class]
            ax = fig.add_subplot(gs[idx])  # Changed from idx + 1
            
            ax = plot_building_type(ax, building_class, class_data)

            legend = ax.legend(fontsize=9,
                                bbox_to_anchor=(1, 1),
                                loc='upper left',
                                borderaxespad=0.)
            legend.get_frame().set_alpha(0.0)
    
    # Add shared axis labels with bold text and adjusted positioning
    # X-axis label at the bottom
    fig.text(0.5, 0.01, 'EUIs [kWh/m²]', ha='center', va='bottom', 
             fontsize=30, fontweight='bold', fontfamily='Times New Roman')
    # Y-axis label on the left
    fig.text(0.06, 0.5, 'Number of Buildings', va='center', ha='left', 
             rotation='vertical', fontsize=30, fontweight='bold', fontfamily='Times New Roman')

    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        output_path = os.path.join(output_dir, 'multi_city_eui_distribution.svg')
        plt.savefig(output_path, format='svg', transparent=True, 
                   bbox_inches='tight', dpi=600)
        plt.close()
    else:
        plt.show()

if __name__ == "__main__":
    base_path = "results"
    city_data = load_city_data(base_path)
    visualize_multi_city_eui(city_data, num_bins=20, output_dir='UDSEM/plots')