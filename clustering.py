import pandas as pd
import os
import numpy as np
from sklearn.preprocessing import StandardScaler
import matplotlib.pyplot as plt
from sklearn.decomposition import PCA
from sklearn.cluster import DBSCAN, KMeans, AgglomerativeClustering, OPTICS, SpectralClustering, AffinityPropagation
from sklearn.mixture import GaussianMixture

def preprocess_data(input_path, features):
    # Read the CSV file, skipping the last few rows containing summary statistics
    df = pd.read_csv(input_path, skipfooter=10, engine='python')
    
    # Create a unique identifier for each grid position
    df['GridID'] = df['UniqueID'].astype(int).astype(str) + '_' + df['Facade_Index'].astype(str) + '_' + df['Relative_Height'].astype(str) + '_' + df['Relative_Horizontal_Position'].astype(str)
    
    # Convert 'Windward/Leeward' to numeric if feature contains it
    if 'Windward/Leeward' in features:
        df['Windward/Leeward'] = df['Windward/Leeward'].map({'Windward': 1, 'Leeward': 0})

    # Create a mapping of Class Numeric to Class Name
    class_mapping = df[['Class Numeric', 'Class Name']].drop_duplicates().set_index('Class Numeric')['Class Name'].to_dict()

    # Prepare the feature matrix
    X = df[features]
    
    # Normalize the features, with a mean of 0 and a standard deviation of 1
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    return df, X_scaled, class_mapping

def print_cluster_stats(df, cluster_labels):
    n_clusters = len(set(cluster_labels)) - (1 if -1 in cluster_labels else 0)
    print(f"Number of clusters: {n_clusters}")
    
    for cluster in set(cluster_labels):
        cluster_data = df[df['Cluster'] == cluster]
        print(f"\nCluster {cluster}:")
        print(f"Number of points: {len(cluster_data)}")
        print(f"Average Solar Potential: {cluster_data['Solar_Potential (%)'].mean():.2f}%")
        print(f"Average Surrounding Density: {cluster_data['Surrounding Density'].mean():.4f}")

def visualize_clusters(df, X_scaled, output_dir, algorithm_name):
    # Create a colormap with discrete colors
    unique_clusters = sorted(df['Cluster'].unique())
    colors = plt.cm.rainbow(np.linspace(0, 1, len(unique_clusters)))
    color_dict = dict(zip(unique_clusters, colors))
    
    # 3D scatter plot
    fig = plt.figure(figsize=(12, 10))
    ax = fig.add_subplot(111, projection='3d')
    
    for cluster in unique_clusters:
        cluster_data = df[df['Cluster'] == cluster]
        ax.scatter(cluster_data['Solar_Potential (%)'], 
                   cluster_data['Windward/Leeward'], 
                   cluster_data['Cp_0'],
                   c=[color_dict[cluster]], 
                   label=f'Cluster {cluster}')
    
    ax.set_xlabel('Solar Potential (%)')
    ax.set_ylabel('Windward/Leeward')
    ax.set_zlabel('Cp_0')
    ax.set_title(f'{algorithm_name} Clustering Results (3D)')
    ax.legend()
    
    plt.savefig(os.path.join(output_dir, f'cluster_3d_{algorithm_name}.png'))
    plt.close()
    
    # PCA visualization
    pca = PCA(n_components=2)
    X_pca = pca.fit_transform(X_scaled)
    
    plt.figure(figsize=(12, 10))
    for cluster in unique_clusters:
        cluster_data = df[df['Cluster'] == cluster]
        plt.scatter(X_pca[df['Cluster'] == cluster, 0], 
                    X_pca[df['Cluster'] == cluster, 1], 
                    c=[color_dict[cluster]], 
                    label=f'Cluster {cluster}')
    
    plt.xlabel('First Principal Component')
    plt.ylabel('Second Principal Component')
    plt.title(f'{algorithm_name} Clustering Results (PCA)')
    plt.legend()
    plt.savefig(os.path.join(output_dir, f'cluster_pca_{algorithm_name}.png'))
    plt.close()

def clustering_dbscan(input_path, output_dir, features, eps=0.5, min_samples=5):
    # Preprocess data
    df, X_scaled, class_mapping = preprocess_data(input_path, features)
    
    for class_numeric, class_name in class_mapping.items():
        print("-" * 20)
        print(f"\nProcessing Class {class_numeric}: {class_name}")
        
        # Filter data for the current class
        class_mask = df['Class Numeric'] == class_numeric
        df_class = df[class_mask].copy()  # Create an explicit copy
        X_scaled_class = X_scaled[class_mask]
        
        # Perform DBSCAN clustering
        dbscan = DBSCAN(eps=eps, min_samples=min_samples)
        df_class['Cluster'] = dbscan.fit_predict(X_scaled_class)
        
        # Print cluster statistics
        print_cluster_stats(df_class, df_class['Cluster'])
        
        # Create output directory for the class if it doesn't exist
        class_output_dir = os.path.join(output_dir, f"class_{class_numeric}_{class_name}")
        os.makedirs(class_output_dir, exist_ok=True)
        
        # Save results
        output_path = os.path.join(class_output_dir, 'dbscan_clusters.csv')
        df_class.to_csv(output_path, index=False)
        print(f"Results saved to {output_path}")
        
        # Visualize clusters
        visualize_clusters(df_class, X_scaled_class, class_output_dir, 'DBSCAN')


def clustering_kmeans(input_path, output_dir, features, n_clusters=5):
    # Preprocess data
    df, X_scaled, class_mapping = preprocess_data(input_path, features)
    
    for class_numeric, class_name in class_mapping.items():
        print("-" * 20)
        print(f"\nProcessing Class {class_numeric}: {class_name}")
        
        # Filter data for the current class
        class_mask = df['Class Numeric'] == class_numeric
        df_class = df[class_mask].copy()  # Create an explicit copy
        X_scaled_class = X_scaled[class_mask]
        
        # Perform K-means clustering
        kmeans = KMeans(n_clusters=n_clusters, random_state=42)
        df_class['Cluster'] = kmeans.fit_predict(X_scaled_class)
        
        # Print cluster statistics
        print_cluster_stats(df_class, df_class['Cluster'])
        
        # Create output directory for the class if it doesn't exist
        class_output_dir = os.path.join(output_dir, f"class_{class_numeric}_{class_name}")
        os.makedirs(class_output_dir, exist_ok=True)
        
        # Save results
        output_path = os.path.join(class_output_dir, 'kmeans_clusters.csv')
        df_class.to_csv(output_path, index=False)
        print(f"Results saved to {output_path}")
        
        # Visualize clusters
        visualize_clusters(df_class, X_scaled_class, class_output_dir, 'K-means')
        
        # Print additional information about the clustering
        print(f"\nK-means Clustering Information:")
        print(f"Inertia: {kmeans.inertia_:.2f}")
        print(f"Number of iterations: {kmeans.n_iter_}")


def clustering_kmeans_plus_plus(input_path, output_dir, features, n_clusters=5, n_init=10):
    df, X_scaled, class_mapping = preprocess_data(input_path, features)
    
    for class_numeric, class_name in class_mapping.items():
        print("-" * 20)
        print(f"\nProcessing Class {class_numeric}: {class_name}")
        
        class_mask = df['Class Numeric'] == class_numeric
        df_class = df[class_mask].copy()  # Create an explicit copy
        X_scaled_class = X_scaled[class_mask]
        
        kmeans_pp = KMeans(n_clusters=n_clusters, init='k-means++', n_init=n_init, random_state=42)
        df_class['Cluster'] = kmeans_pp.fit_predict(X_scaled_class)
        
        print_cluster_stats(df_class, df_class['Cluster'])
        
        class_output_dir = os.path.join(output_dir, f"class_{class_numeric}_{class_name}")
        os.makedirs(class_output_dir, exist_ok=True)
        
        output_path = os.path.join(class_output_dir, 'kmeans_plus_plus_clusters.csv')
        df_class.to_csv(output_path, index=False)
        print(f"Results saved to {output_path}")
        
        visualize_clusters(df_class, X_scaled_class, class_output_dir, 'K-means++')
        
        print(f"\nK-means++ Clustering Information:")
        print(f"Inertia: {kmeans_pp.inertia_:.2f}")
        print(f"Number of iterations: {kmeans_pp.n_iter_}")


def clustering_agglomerative(input_path, output_dir, features, n_clusters=5, linkage='ward'):
    df, X_scaled, class_mapping = preprocess_data(input_path, features)
    
    for class_numeric, class_name in class_mapping.items():
        print("-" * 20)
        print(f"\nProcessing Class {class_numeric}: {class_name}")
        
        class_mask = df['Class Numeric'] == class_numeric
        df_class = df[class_mask].copy()  # Create an explicit copy
        X_scaled_class = X_scaled[class_mask]
        
        agglomerative = AgglomerativeClustering(n_clusters=n_clusters, linkage=linkage)
        df_class['Cluster'] = agglomerative.fit_predict(X_scaled_class)
        
        print_cluster_stats(df_class, df_class['Cluster'])
        
        class_output_dir = os.path.join(output_dir, f"class_{class_numeric}_{class_name}")
        os.makedirs(class_output_dir, exist_ok=True)
        
        output_path = os.path.join(class_output_dir, 'agglomerative_clusters.csv')
        df_class.to_csv(output_path, index=False)
        print(f"Results saved to {output_path}")
        
        visualize_clusters(df_class, X_scaled_class, class_output_dir, 'Agglomerative')
        
        print(f"\nAgglomerative Clustering Information:")
        print(f"Number of clusters: {n_clusters}")
        print(f"Linkage: {linkage}")


def clustering_optics(input_path, output_dir, features, min_samples=5, xi=0.05, min_cluster_size=None):
    df, X_scaled, class_mapping = preprocess_data(input_path, features)
    
    for class_numeric, class_name in class_mapping.items():
        print("-" * 20)
        print(f"\nProcessing Class {class_numeric}: {class_name}")
        
        class_mask = df['Class Numeric'] == class_numeric
        df_class = df[class_mask].copy()  # Create an explicit copy
        X_scaled_class = X_scaled[class_mask]
        
        optics = OPTICS(min_samples=min_samples, xi=xi, min_cluster_size=min_cluster_size)
        df_class['Cluster'] = optics.fit_predict(X_scaled_class)
        
        print_cluster_stats(df_class, df_class['Cluster'])
        
        class_output_dir = os.path.join(output_dir, f"class_{class_numeric}_{class_name}")
        os.makedirs(class_output_dir, exist_ok=True)
        
        output_path = os.path.join(class_output_dir, 'optics_clusters.csv')
        df_class.to_csv(output_path, index=False)
        print(f"Results saved to {output_path}")
        
        visualize_clusters(df_class, X_scaled_class, class_output_dir, 'OPTICS')
        
        print(f"\nOPTICS Clustering Information:")
        print(f"Min samples: {min_samples}")
        print(f"Xi: {xi}")
        print(f"Min cluster size: {min_cluster_size}")


def clustering_gaussian_mixture(input_path, output_dir, features, n_components=5, covariance_type='full'):
    df, X_scaled, class_mapping = preprocess_data(input_path, features)
    
    for class_numeric, class_name in class_mapping.items():
        print("-" * 20)
        print(f"\nProcessing Class {class_numeric}: {class_name}")
        
        class_mask = df['Class Numeric'] == class_numeric
        df_class = df[class_mask].copy()  # Create an explicit copy
        X_scaled_class = X_scaled[class_mask]
        
        gm = GaussianMixture(n_components=n_components, covariance_type=covariance_type, random_state=42)
        df_class['Cluster'] = gm.fit_predict(X_scaled_class)
        
        print_cluster_stats(df_class, df_class['Cluster'])
        
        class_output_dir = os.path.join(output_dir, f"class_{class_numeric}_{class_name}")
        os.makedirs(class_output_dir, exist_ok=True)
        
        output_path = os.path.join(class_output_dir, 'gaussian_mixture_clusters.csv')
        df_class.to_csv(output_path, index=False)
        print(f"Results saved to {output_path}")
        
        visualize_clusters(df_class, X_scaled_class, class_output_dir, 'Gaussian Mixture')
        
        print(f"\nGaussian Mixture Clustering Information:")
        print(f"Number of components: {n_components}")
        print(f"Covariance type: {covariance_type}")
        print(f"Lower bound: {gm.lower_bound_:.2f}")


def clustering_spectral(input_path, output_dir, features, n_clusters=5, affinity='rbf'):
    df, X_scaled, class_mapping = preprocess_data(input_path, features)
    
    for class_numeric, class_name in class_mapping.items():
        print("-" * 20)
        print(f"\nProcessing Class {class_numeric}: {class_name}")
        
        class_mask = df['Class Numeric'] == class_numeric
        df_class = df[class_mask].copy()  # Create an explicit copy
        X_scaled_class = X_scaled[class_mask]
        
        spectral = SpectralClustering(n_clusters=n_clusters, affinity=affinity, random_state=42)
        df_class['Cluster'] = spectral.fit_predict(X_scaled_class)
        
        print_cluster_stats(df_class, df_class['Cluster'])
        
        class_output_dir = os.path.join(output_dir, f"class_{class_numeric}_{class_name}")
        os.makedirs(class_output_dir, exist_ok=True)
        
        output_path = os.path.join(class_output_dir, 'spectral_clusters.csv')
        df_class.to_csv(output_path, index=False)
        print(f"Results saved to {output_path}")
        
        visualize_clusters(df_class, X_scaled_class, class_output_dir, 'Spectral')
        
        print(f"\nSpectral Clustering Information:")
        print(f"Number of clusters: {n_clusters}")
        print(f"Affinity: {affinity}")


def clustering_affinity_propagation(input_path, output_dir, features, damping=0.5, max_iter=200):
    df, X_scaled, class_mapping = preprocess_data(input_path, features)
    
    for class_numeric, class_name in class_mapping.items():
        print("-" * 20)
        print(f"\nProcessing Class {class_numeric}: {class_name}")
        
        class_mask = df['Class Numeric'] == class_numeric
        df_class = df[class_mask].copy()  # Create an explicit copy
        X_scaled_class = X_scaled[class_mask]
        
        af = AffinityPropagation(damping=damping, max_iter=max_iter, random_state=42)
        df_class['Cluster'] = af.fit_predict(X_scaled_class)
        
        print_cluster_stats(df_class, df_class['Cluster'])
        
        class_output_dir = os.path.join(output_dir, f"class_{class_numeric}_{class_name}")
        os.makedirs(class_output_dir, exist_ok=True)
        
        output_path = os.path.join(class_output_dir, 'affinity_propagation_clusters.csv')
        df_class.to_csv(output_path, index=False)
        print(f"Results saved to {output_path}")
        
        visualize_clusters(df_class, X_scaled_class, class_output_dir, 'Affinity Propagation')
        
        print(f"\nAffinity Propagation Clustering Information:")
        print(f"Number of clusters: {len(af.cluster_centers_indices_)}")
        print(f"Damping: {damping}")
        print(f"Number of iterations: {af.n_iter_}")


if __name__ == "__main__":
    input_file = "results/combined_cp_context_results.csv"
    output_dir = "results/clustered_results"
    # Define the features for clustering
    features =  ['Building Height', 'Solar_Potential (%)', 'Avg_Obstructed_Distance', 'Surrounding Density', 'Surrounding Height', 'Windward/Leeward', 
                                 'Cp_0', 'Cp_45', 'Cp_90', 'Cp_135', 'Cp_180', 'Cp_225', 'Cp_270', 'Cp_315']
    
    
    # DBSCAN
    # DBSCAN assigns -1 to points that are not part of any cluster (noise points).
    # A large number of points in cluster -1 usually means:
    # The eps (epsilon) value is too small, Increase the eps value will expand the neighborhood for each point, potentially including more points in clusters.
    # The min_samples value is too large, Decrease the min_samples value will reduce the number of points required to form a core point, potentially creating more clusters.
    # clustering_dbscan(input_file, output_dir, features, eps=1.0, min_samples=3)
    
    # K-means
    # clustering_kmeans(input_file, output_dir, features, n_clusters=5)

    # K-means++
    clustering_kmeans_plus_plus(input_file, output_dir, features, n_clusters=5, n_init="auto")

    # Agglomerative Clustering
    # clustering_agglomerative(input_file, output_dir, features, n_clusters=5, linkage='ward')

    # OPTICS
    # clustering_optics(input_file, output_dir, features, min_samples=5, xi=0.05, min_cluster_size=None)

    # Gaussian Mixture
    # clustering_gaussian_mixture(input_file, output_dir, features, n_components=5, covariance_type='full')

    # Spectral Clustering
    # clustering_spectral(input_file, output_dir, features, n_clusters=5, affinity='rbf')

    # Affinity Propagation
    # clustering_affinity_propagation(input_file, output_dir, features, damping=0.5, max_iter=200)

