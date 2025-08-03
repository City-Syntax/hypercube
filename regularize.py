import geopandas as gpd
import numpy as np
from shapely.geometry import Polygon, MultiPolygon
from scipy.spatial import ConvexHull

def minimum_bounding_rectangle(points):
    """
    Find the smallest bounding rectangle for a set of points.
    Returns a set of points representing the corners of the bounding box.
    :param points: an nx2 matrix of coordinates
    :rval: an nx2 matrix of coordinates
    """
    # Take only x and y coordinates if points are 3D
    if points.shape[1] > 2:
        points = points[:, :2]

    pi2 = np.pi / 2.

    # get the convex hull for the points
    hull_points = points[ConvexHull(points).vertices]
    
    # calculate edge angles
    edges = np.zeros((len(hull_points) - 1, 2))
    edges = hull_points[1:] - hull_points[:-1]

    angles = np.zeros((len(edges)))
    angles = np.arctan2(edges[:, 1], edges[:, 0])

    angles = np.abs(np.mod(angles, pi2))
    angles = np.unique(angles)

    # find rotation matrices
    rotations = np.vstack([
        np.cos(angles),
        np.cos(angles - pi2),
        np.cos(angles + pi2),
        np.cos(angles)]).T
    rotations = rotations.reshape((-1, 2, 2))

    # apply rotations to the hull
    rot_points = np.dot(rotations, hull_points.T)

    # find the bounding points
    min_x = np.nanmin(rot_points[:, 0], axis=1)
    max_x = np.nanmax(rot_points[:, 0], axis=1)
    min_y = np.nanmin(rot_points[:, 1], axis=1)
    max_y = np.nanmax(rot_points[:, 1], axis=1)

    # find the box with the best area
    areas = (max_x - min_x) * (max_y - min_y)
    best_idx = np.argmin(areas)

    # return the best box
    x1 = max_x[best_idx]
    x2 = min_x[best_idx]
    y1 = max_y[best_idx]
    y2 = min_y[best_idx]
    r = rotations[best_idx]

    rval = np.zeros((4, 2))
    rval[0] = np.dot([x1, y2], r)
    rval[1] = np.dot([x2, y2], r)
    rval[2] = np.dot([x2, y1], r)
    rval[3] = np.dot([x1, y1], r)

    return rval
    
def process_single_polygon(polygon):
    """
    Convert a single polygon to its minimum bounding rectangle.
    
    :param polygon: A single Shapely Polygon
    :return: A rectangular Polygon
    """
    # Convert polygon coordinates to numpy array
    coords = np.array(list(polygon.exterior.coords))[:-1]  # Exclude the last point (same as first in shapefile)
    
    # Get the minimum bounding rectangle
    bbox_points = minimum_bounding_rectangle(coords)
    
    # Create a new polygon from the bounding rectangle
    # The .buffer(0) operation in Shapely is a geometric operation that helps ensure the validity of a polygon.
    # It's like a "cleaning" operation for polygon geometry
    return Polygon(bbox_points).buffer(0)  # buffer(0) ensures valid geometry

def regularize_geometry(geometry):
    """
    Apply regularization to geometries by finding their minimum bounding rectangles.
    
    :param geometry: Input geometry (can be either Polygon or MultiPolygon)
    :return: Regularized geometry with rectangular boundaries
    """
    if isinstance(geometry, MultiPolygon):
        # For MultiPolygon: process each polygon separately
        rectangles = []
        for poly in geometry.geoms:
            rect = process_single_polygon(poly)
            rectangles.append(rect)
        return MultiPolygon(rectangles)
    else:
        # For single Polygon: directly process it
        return process_single_polygon(geometry)

def Regularize_shapefile(input_path, output_path, regularize_flag):
    """
    Process a shapefile and optionally apply regularization to its geometries.
    
    :param input_path: Path to input shapefile
    :param output_path: Path to save the output shapefile
    :param regularize_flag: If True, apply regularization to the geometries
    :return: None
    """
    # Read the input shapefile
    gdf = gpd.read_file(input_path)
    
    if regularize_flag:
        print("Regularize geometries...")
        # Apply regularization to each geometry
        gdf['geometry'] = gdf.geometry.apply(regularize_geometry)
    
    # Save the processed geometries to a new shapefile
    gdf.to_file(output_path)

if __name__ == "__main__":
    input_shapefile = "/Users/t.wang/Desktop/Work packages/7_shoeboxer/code/UDSEM/shp/irregular/Building.shp"
    output_shapefile = "/Users/t.wang/Desktop/Work packages/7_shoeboxer/code/UDSEM/shp/regularized"
    
    # Process the shapefile with regularization
    Regularize_shapefile(input_shapefile, output_shapefile, regularize_flag=True)