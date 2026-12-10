import pandas as pd
import powerio as pio
import numpy as np
import networkx as nx
from scipy.spatial import Delaunay

busFile = pd.read_csv("Illinois_Buses.csv", skiprows=1)
substationFile = pd.read_csv("Illinois_Substations.csv", skiprows=1)
generatorFile = pd.read_csv("Illinois_Generators.csv", skiprows=1)
network = pio.parse("ACTIVSg200.aux").value

# First I want to calculate the easiest critiera 
# and optimize space and time complexity.

# Validation Criteria: Substations with Load
# O(n) time complexity and O(n) space complexity
def substationsWithLoad(substationFile):
    count = len(substationFile)
    avg = np.count_nonzero(substationFile['LoadMW'].to_numpy() > 0) / count
    if round(avg, 2) >= 0.75 and round(avg , 2) <= 0.90:
        return "Substations with load --> met"
    else:
        return "Substations with load --> not met"


# Validation Criteria: Load Per Bus
# O(n) time complexity and O(n) space complexity
def loadPerBus(busFile):
        count = len(busFile)
        if count == 0:
            return "Load per bus --> not met"
        avg = np.nansum(busFile['LoadMW'].to_numpy()) / count
        if avg >= 6 and avg <= 18:
            return "Load per bus --> met"
        else:
            return " Load per bus --> not met"




print(loadPerBus(busFile))
print(substationsWithLoad(substationFile))