import folium

def plot_route(route):
    m = folium.Map(location=[route[0][0], route[0][1]], zoom_start=5)
    for waypoint in route:
        folium.Marker([waypoint[0], waypoint[1]]).add_to(m)
    return m