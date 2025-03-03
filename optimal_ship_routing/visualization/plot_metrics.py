import matplotlib.pyplot as plt

def plot_fuel_vs_time(fuel, time):
    plt.plot(time, fuel, marker='o')
    plt.xlabel('Time (hours)')
    plt.ylabel('Fuel Consumption (tons)')
    plt.title('Fuel Consumption vs. Travel Time')
    plt.grid(True)
    plt.savefig("data/outputs/fuel_vs_time.png")
    plt.show()