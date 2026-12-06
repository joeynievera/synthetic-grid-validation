import pandas as pd
import numpy as np
import networkx as nx
from types import SimpleNamespace
from scipy.spatial import Delaunay, ConvexHull, cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import minimum_spanning_tree, connected_components

busFile = pd.read_csv("EastWest_Buses.csv", skiprows=1)
substationFile = pd.read_csv("EastWest_Substations.csv", skiprows=1)
generatorFile = pd.read_csv("EastWest_Generators.csv", skiprows=1)
# The bus export with SubNumber has no coordinates, so SubLatitude / SubLongitude come
# from a second bus export and are matched by bus number.
coordinateFile = pd.read_csv("EastWest_Buses_Coordinates.csv", skiprows=1)
busFile = busFile.merge(coordinateFile[['Number', 'SubLatitude', 'SubLongitude']], on='Number', how='left')


# Reads one table from a PowerWorld .AUX file into a DataFrame, e.g.
# "Branch (BusNumFrom, BusNumTo, ...) { ... }". Quoted values are unquoted and
# numeric columns are converted.
def read_aux_table(path, table):
    import re
    with open(path, newline='', encoding='cp1252') as f:
        text = f.read()
    m = re.search(r'^' + table + r'\s*\((.*?)\)\s*\{(.*?)^\}', text, re.S | re.M)
    fields = [s.strip() for s in m.group(1).replace('\r', '').replace('\n', '').split(',')]
    rows = []
    for line in m.group(2).splitlines():
        line = line.strip()
        if line:
            rows.append([t.strip('"') for t in re.findall(r'"[^"]*"|\S+', line)])
    df = pd.DataFrame(rows, columns=fields)
    for col in df.columns:
        converted = pd.to_numeric(df[col], errors='coerce')
        if converted.notna().sum() == df[col].ne('').sum():
            df[col] = converted
    return df


branchFile = read_aux_table("Synthetic_East_West_US.aux", "Branch")

# powerio can't read this .pwb (too large, and an unsupported PowerWorld version), and
# only the Branch State table can be exported, so the branches come from that table in
# the .AUX. They are put in the same form powerio gives the other grids (per unit on the
# 100 MVA system base, rate_a = normal MVA limit) so the criteria functions are unchanged.
# The default Branch State columns have no R or X; if those columns are added to the
# export they are used, otherwise criteria 11-14 are reported as not evaluated.
hasImpedance = 'R' in branchFile.columns and 'X' in branchFile.columns
network = SimpleNamespace(
    base_mva=100.0,
    buses=[{'id': n, 'base_kv': kV} for n, kV in zip(busFile['Number'], busFile['NomkV'])],
    branches=[
        {'from_id': f, 'to_id': t, 'rate_a': mva,
         'r': r if hasImpedance else np.nan, 'x': x if hasImpedance else np.nan}
        for f, t, mva, r, x in zip(
            branchFile['BusNumFrom'], branchFile['BusNumTo'], branchFile['LimitMVANormal'].fillna(0),
            branchFile['R'] if hasImpedance else [np.nan] * len(branchFile),
            branchFile['X'] if hasImpedance else [np.nan] * len(branchFile))
    ],
)
with open("validation_output_eastwest.md", "w", encoding="utf-8") as file:


    # Debug Print Statements:
    # print(busFile.info(show_counts=True, memory_usage=True, verbose=True))
    # print(generatorFile.columns.tolist())

    # global variables for the validation criteria
    criteriaMet = 0
    criteriaNotMet = 0
    summaryRows = [] # (criteria, "Met" or "Not Met") for the summary table


    # Setup for the topology and kV level based criteria (13, 15-18)
    # These are checked separately at every line voltage level, and a criteria is
    # only met if every voltage level meets it.
    # East West test case line levels (1-24 kV buses are generator terminals / low side)
    voltageLevels = [69, 100, 115, 138, 161, 230, 345, 500, 765]

    R = 6371  # earth radius (km)

    # bus/substation lookups
    bus_kv_map = dict(zip(busFile['Number'], busFile['NomkV']))
    bus_sub_map = dict(zip(busFile['Number'], busFile['SubNumber']))

    # The East West bus export already has each bus's substation coordinates
    # (SubLatitude / SubLongitude), so they are read from there instead of the .AUX.
    subCoords = busFile.groupby('SubNumber')[['SubLatitude', 'SubLongitude']].first()
    sub_lat_map = subCoords['SubLatitude'].to_dict()
    sub_lon_map = subCoords['SubLongitude'].to_dict()
    bus_lat_map = {b: sub_lat_map.get(s, np.nan) for b, s in bus_sub_map.items()}
    bus_lon_map = {b: sub_lon_map.get(s, np.nan) for b, s in bus_sub_map.items()}

    # transmission lines from powerio
    fromBus = [br['from_id'] for br in network.branches] # start and end locations
    toBus = [br['to_id'] for br in network.branches]
    branchX = np.array([br['x'] for br in network.branches], dtype=float)

    # Helps return coordinates to pair with kV/substation data
    def lookup(mapping, keys):
        # dict lookup that returns NaN for anything missing (e.g. no coordinates)
        return np.array([mapping.get(k, np.nan) for k in keys], dtype=float)

    fromKV = lookup(bus_kv_map, fromBus)
    toKV = lookup(bus_kv_map, toBus)
    fromSub = lookup(bus_sub_map, fromBus)
    toSub = lookup(bus_sub_map, toBus)

    lat1 = lookup(bus_lat_map, fromBus)
    lon1 = lookup(bus_lon_map, fromBus)
    lat2 = lookup(bus_lat_map, toBus)
    lon2 = lookup(bus_lon_map, toBus)

    # conversion of coordinates to distance with Haversine formula
    def haversine_km(lat1, lon1, lat2, lon2):
        dLat = np.deg2rad(lat2 - lat1)
        dLon = np.deg2rad(lon2 - lon1)
        a = np.sin(dLat / 2) ** 2 + np.cos(np.deg2rad(lat1)) * np.cos(np.deg2rad(lat2)) * np.sin(dLon / 2) ** 2
        c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
        return R * c

    actualDistance_km = haversine_km(lat1, lon1, lat2, lon2)

    allBusKV = busFile['NomkV'].to_numpy(dtype=float)
    allBusSub = busFile['SubNumber'].to_numpy(dtype=float)
    # substations with at least one bus at 115 kV or higher; [7] applies
    # criteria 15 and 18 only to networks with at least 50 of these
    numSubsAtLeast115 = len(np.unique(allBusSub[np.round(allBusKV) >= 115]))


    # Transmission line per-unit X per km (100 MVA base) by voltage level (kV)
    # for the Eastern Interconnection, from [7] Table 3.
    # kV: (10%, median, 90%)
    LINE_X_PER_KM_REF = {
        115: (0.000796, 0.003398, 0.006387),
        138: (0.000596, 0.002471, 0.006295),
        161: (0.000517, 0.001828, 0.003780),
        230: (0.000343, 0.000945, 0.001550),
        345: (0.000198, 0.000360, 0.000518),
        500: (0.000121, 0.000155, 0.000210),
    }

    # Calculates the values used by Validation Criteria 13 and 15-18 at one
    # voltage level. A branch is a line at that voltage if both of its buses are
    # at that voltage and they are in different substations (branches inside one
    # substation are bus ties, not lines).
    def kVTopology(v):
        # substations that have at least one bus at that voltage level
        subsAtV = np.unique(allBusSub[allBusKV == v])
        voltageLat = np.array([sub_lat_map.get(s, np.nan) for s in subsAtV], dtype=float)
        voltageLon = np.array([sub_lon_map.get(s, np.nan) for s in subsAtV], dtype=float)
        hasCoords = ~np.isnan(voltageLat) & ~np.isnan(voltageLon)
        voltageBuses = subsAtV[hasCoords] # substation IDs
        voltageLat = voltageLat[hasCoords]
        voltageLon = voltageLon[hasCoords]
        nNodes = len(voltageBuses)

        actualLineMask = (fromKV == v) & (toKV == v) & (fromSub != toSub) & ~np.isnan(actualDistance_km)
        actualFrom = fromSub[actualLineMask] # substation IDs
        actualTo = toSub[actualLineMask]
        actualLengths = actualDistance_km[actualLineMask]
        nActualLines = len(actualFrom)

        # Minimum spanning tree. The other grids build the complete graph, but at
        # East West size (thousands of substations per kV) that needs tens of GB, so
        # only candidate edges that can be on the MST are built. Great-circle distance
        # increases with straight-line (chord) distance between points on the unit
        # sphere, so the MST is a subgraph of the spherical Delaunay triangulation,
        # which is the convex hull of the points on the sphere. Nearest-neighbor
        # edges are added too, in case the hull drops any near-duplicate points.
        latR, lonR = np.deg2rad(voltageLat), np.deg2rad(voltageLon)
        xyz = np.column_stack((np.cos(latR) * np.cos(lonR), np.cos(latR) * np.sin(lonR), np.sin(latR)))
        candidates = set()
        for simplex in ConvexHull(xyz).simplices:
            for p, q in ((0, 1), (1, 2), (0, 2)):
                candidates.add(tuple(sorted((int(simplex[p]), int(simplex[q])))))
        _, nearest = cKDTree(xyz).query(xyz, k=min(11, nNodes))
        for i, row in enumerate(nearest):
            for j in row[1:]:
                if i != j:
                    candidates.add(tuple(sorted((i, int(j)))))
        ci, cj = np.array(sorted(candidates)).T
        # tiny offset so substations at identical coordinates keep their 0 km edge
        weights = haversine_km(voltageLat[ci], voltageLon[ci], voltageLat[cj], voltageLon[cj]) + 1e-9
        candidateGraph = coo_matrix((weights, (ci, cj)), shape=(nNodes, nNodes))
        assert connected_components(candidateGraph, directed=False)[0] == 1
        T = minimum_spanning_tree(candidateGraph).tocoo()
        MST_length_km = T.data.sum() - 1e-9 * len(T.data)

        MST_edges = {tuple(sorted((voltageBuses[i], voltageBuses[j]))) for i, j in zip(T.row, T.col)}
        actual_edges = [tuple(sorted(e)) for e in zip(actualFrom, actualTo)]
        isOnMST = np.array([e in MST_edges for e in actual_edges], dtype=bool)

        # Delaunay on unique substation points
        DT = Delaunay(np.column_stack((voltageLat, voltageLon)))
        GD = nx.Graph()
        GD.add_nodes_from(range(nNodes))
        for simplex in DT.simplices:
            for p, q in ((0, 1), (1, 2), (0, 2)):
                GD.add_edge(int(simplex[p]), int(simplex[q]))

        subToLocal = {s: i for i, s in enumerate(voltageBuses)}
        actualFromLocal = [subToLocal[s] for s in actualFrom]
        actualToLocal = [subToLocal[s] for s in actualTo]

        # number of Delaunay hops between the two ends of each actual line. Only
        # 1, 2, and 3+ are needed, so each search stops at 2 hops instead of storing
        # every pair (anything not reached within 2 hops counts as 3rd or further).
        hops = {f: nx.single_source_shortest_path_length(GD, f, cutoff=2) for f in set(actualFromLocal)}
        delaunayNeighborOrder = np.array(
            [hops[f].get(t, np.inf) for f, t in zip(actualFromLocal, actualToLocal)]
        )

        # line p.u. X per km
        with np.errstate(divide='ignore', invalid='ignore'):
            Xpu_per_km = branchX / actualDistance_km
        # lines only (same mask as topology), compared to [7] Table 3 EI 10%-90% range
        vals13 = Xpu_per_km[actualLineMask & (actualDistance_km > 0)]
        # [7] Table 3 has no reference for this kV (e.g. 69, 100, 765 kV), or there are
        # no lines with a length: criteria 13 is not applicable at this level (NaN)
        if v in LINE_X_PER_KM_REF and len(vals13) > 0:
            ref10, refMedian, ref90 = LINE_X_PER_KM_REF[v]
            withinRange = (vals13 >= ref10) & (vals13 <= ref90)
            pctWithin = 100 * withinRange.sum() / len(vals13)
        else:
            pctWithin = np.nan

        return {
            'linesPerSub': nActualLines / nNodes,
            'MST_percent': 100 * isOnMST.sum() / nActualLines,
            'percentFirst': 100 * np.sum(delaunayNeighborOrder == 1) / nActualLines,
            'percentSecond': 100 * np.sum(delaunayNeighborOrder == 2) / nActualLines,
            'percentThird': 100 * np.sum(delaunayNeighborOrder >= 3) / nActualLines,
            'lengthRatio': actualLengths.sum() / MST_length_km,
            'pctWithin': pctWithin,
        }


    topology = {v: kVTopology(v) for v in voltageLevels}


    # Calculates Validation Criteria 1:
    # If the average number of buses per substation is between 
    # 1.7 and 3.5, then the validation criteria is met. Otherwise, 
    # it is not met.
    def busesPerSubstation(busFile):
        global criteriaMet
        global criteriaNotMet
        count = 0
        substation_dict = {}
        for value in busFile['SubNumber']:
            if value in substation_dict:
                substation_dict[value] += 1
            else:
                substation_dict[value] = 1
        for key, value in substation_dict.items():
            count += value
        final = count/len(substation_dict)
        if final >= 1.7 and final <= 3.5:
            criteriaMet += 1
            summaryRows.append(("1. Buses per substation", "Met"))
            file.write("#### Validation Criteria 1: Buses per substation\n")
            file.write(f"Average number of buses per substation: {final}\n")
            file.write("Expected range: 1.7 - 3.5\n")
            file.write("Validation Criteria 1: **Met**\n")
            file.write("\n")
            return #"1. Buses per substation --> met "
        else:
            criteriaNotMet += 1
            summaryRows.append(("1. Buses per substation", "Not Met"))
            file.write("#### Validation Criteria 1: Buses per substation\n")
            file.write(f"Average number of buses per substation: {final}\n")
            file.write("Expected range: 1.7 - 3.5\n")
            file.write(f"Off by: {((final - 3.5) / 3.5 if final > 3.5 else (1.7 - final) / 1.7) * 100:.2f}%\n")
            file.write("Validation Criteria 1: **Not Met**\n")
            file.write("\n")
            return #"1. Buses per substation --> not met"

    # Calculates Validation Criteria 2:
    # If 85% - 100% of substations have at least one bus with a nominal voltage
    # below 200 kV, and 7% - 25% of substations have at least one bus with a
    # nominal voltage at or above 201 kV, then the validation criteria is met.
    # Otherwise, it is not met. A substation can count in both.
    def busesNomKV(busFile):
        global criteriaMet
        global criteriaNotMet
        # [7]: share of SUBSTATIONS with at least one bus < 200 kV, and share with at
        # least one bus >= 201 kV. A substation can count in both.
        below200 = 0
        above201 = 0
        subGroups = busFile.groupby('SubNumber')['NomkV']
        for sub, kVs in subGroups:
            if (kVs < 200).any():
                below200 += 1
            if (kVs >= 201).any():
                above201 += 1
        numSubs = subGroups.ngroups
        pctLow = below200 / numSubs * 100
        pctHigh = above201 / numSubs * 100
        lowMet = 85 <= pctLow <= 100
        highMet = 7 <= pctHigh <= 25
        if lowMet and highMet:
            criteriaMet += 1
            summaryRows.append(("2. Buses Nom kV", "Met"))
            file.write(f"#### Validation Criteria 2: Buses Nom KV\n")
            file.write(f"Percentage of substations with at least one bus below 200 kV: {pctLow:.2f}%\n")
            file.write(f"Percentage of substations with at least one bus at or above 201 kV: {pctHigh:.2f}%\n")
            file.write(f"Expected range: below 200 kV 85% - 100%, at or above 201 kV 7% - 25%\n")
            file.write(f"Validation Criteria 2: **Met**\n")
            file.write(f"\n")
            return "2. Buses Nom KV --> met (below200 and above201)"
        elif lowMet:
            criteriaNotMet += 1 # marked as not met because not 100% of criteria was met, so overall still a mark against
            summaryRows.append(("2. Buses Nom kV", "Not Met"))
            file.write(f"#### Validation Criteria 2: Buses Nom KV\n")
            file.write(f"Percentage of substations with at least one bus below 200 kV: {pctLow:.2f}%\n")
            file.write(f"Percentage of substations with at least one bus at or above 201 kV: {pctHigh:.2f}%\n")
            file.write(f"Expected range: below 200 kV 85% - 100%, at or above 201 kV 7% - 25%\n")
            file.write(f"Off by: {((pctHigh - 25) / 25 if pctHigh > 25 else (7 - pctHigh) / 7) * 100:.2f}%\n")
            file.write(f"Validation Criteria 2: **Not Met**\n")
            file.write(f"\n")
            return "2. Buses Nom KV --> met (below200), not met (above201)"
        elif highMet:
            criteriaNotMet += 1
            summaryRows.append(("2. Buses Nom kV", "Not Met"))
            file.write(f"#### Validation Criteria 2: Buses Nom KV\n")
            file.write(f"Percentage of substations with at least one bus below 200 kV: {pctLow:.2f}%\n")
            file.write(f"Percentage of substations with at least one bus at or above 201 kV: {pctHigh:.2f}%\n")
            file.write(f"Expected range: below 200 kV 85% - 100%, at or above 201 kV 7% - 25%\n")
            file.write(f"Off by: {(85 - pctLow) / 85 * 100:.2f}%\n")
            file.write(f"Validation Criteria 2: **Not Met**\n")
            file.write(f"\n")
            return "2. Buses Nom KV --> not met (below200), met (above201)"
        else:
            criteriaNotMet += 1
            summaryRows.append(("2. Buses Nom kV", "Not Met"))
            file.write(f"#### Validation Criteria 2: Buses Nom KV\n")
            file.write(f"Percentage of substations with at least one bus below 200 kV: {pctLow:.2f}%\n")
            file.write(f"Percentage of substations with at least one bus at or above 201 kV: {pctHigh:.2f}%\n")
            file.write(f"Expected range: below 200 kV 85% - 100%, at or above 201 kV 7% - 25%\n")
            file.write(f"Off by (below 200 kV): {(85 - pctLow) / 85 * 100:.2f}%\n")
            file.write(f"Off by (above 201 kV): {((pctHigh - 25) / 25 if pctHigh > 25 else (7 - pctHigh) / 7) * 100:.2f}%\n")
            file.write(f"Validation Criteria 2: **Not Met**\n")
            file.write(f"\n")
            return "2. Buses Nom KV --> not met"

    # Calculates Validation Criteria 3:
    # If the number of substations with a load greater than 0 MW is between
    # 75% and 90% of the total number of substations, then the validation
    # criteria is met. Otherwise, it is not met.
    def substationsWithLoad(substationFile):
        global criteriaMet
        global criteriaNotMet
        count = 0
        total = 0
        for value in substationFile['LoadMW']:
            total += 1
            if value > 0:
                count += 1
        if round(count / total, 2) >= 0.75 and round(count / total , 2) <= 0.90:
            criteriaMet += 1
            summaryRows.append(("3. Substations with load", "Met"))
            file.write(f"#### Validation Criteria 3: Substations with load\n")
            file.write(f"Percentage of substations with load greater than 0 MW: {count / total * 100:.2f}%\n")
            file.write(f"Expected range: 75% - 90%\n")
            file.write(f"Validation Criteria 3: **Met**\n")
            file.write(f"\n")
            return # "3. Substations with load --> met "
        else:
            criteriaNotMet += 1
            summaryRows.append(("3. Substations with load", "Not Met"))
            file.write(f"#### Validation Criteria 3: Substations with load\n")
            file.write(f"Percentage of substations with load greater than 0 MW: {count / total * 100:.2f}%\n")
            file.write(f"Expected range: 75% - 90%\n")
            file.write(f"Off by: {((count / total * 100 - 90) / 90 if count / total * 100 > 90 else (75 - count / total * 100) / 75) * 100:.2f}%\n")
            file.write(f"Validation Criteria 3: **Not Met**\n")
            file.write(f"\n")
            return #"3. Substations with load --> not met"

    # Calculates Validation Criteria 4:
    # If the average load per bus is between 6 MW and 18 MW, then the validation
    # criteria is met. Otherwise, it is not met.
    def loadPerBus(busFile):
        global criteriaMet
        global criteriaNotMet
        avg = busFile['FNB_LoadMW'].fillna(0).mean()
        if avg >= 6 and avg <= 18:
            criteriaMet += 1
            summaryRows.append(("4. Load per bus", "Met"))
            file.write(f"#### Validation Criteria 4: Load per bus\n")
            file.write(f"Average load per bus: {avg:.2f} MW\n")
            file.write(f"Expected range: 6 MW - 18 MW\n")
            file.write(f"Validation Criteria 4: **Met**\n")
            file.write(f"\n")
            return #"4. Load per bus --> met "
        else:
            criteriaNotMet += 1
            summaryRows.append(("4. Load per bus", "Not Met"))
            file.write(f"#### Validation Criteria 4: Load per bus\n")
            file.write(f"Average load per bus: {avg:.2f} MW\n")
            file.write(f"Expected range: 6 MW - 18 MW\n")
            file.write(f"Off by: {(((avg - 18) / 18) if avg > 18 else ((6 - avg) / 6)) * 100:.2f}%\n")
            file.write(f"Validation Criteria 4: **Not Met**\n")
            file.write(f"\n")
            return #"4. Load per bus --> not met"

    # Calculates Validation Criteria 5:
    # If the ratio of the total generation capacity (sum of MWMax) to the total
    # load (sum of bus LoadMW) is between 1.2 and 1.6, then the validation
    # criteria is met. Otherwise, it is not met.
    def generatorCapacityvLoad(generatorFile):
        global criteriaMet
        global criteriaNotMet
        result = generatorFile['MWMax'].sum() / busFile['FNB_LoadMW'].fillna(0).sum()
        if result >= 1.2 and result <= 1.6:
            criteriaMet += 1
            summaryRows.append(("5. Generator capacity vs load", "Met"))
            file.write(f"#### Validation Criteria 5: Generator capacity vs load\n")
            file.write(f"Ratio of total generation capacity to total load: {result:.3f}\n")
            file.write(f"Expected range: 1.2 - 1.6\n")
            file.write(f"Validation Criteria 5: **Met**\n")
            file.write(f"\n")
            return #"5. Generator capacity vs load --> met "
        else:
            criteriaNotMet += 1
            summaryRows.append(("5. Generator capacity vs load", "Not Met"))
            file.write(f"#### Validation Criteria 5: Generator capacity vs load\n")
            file.write(f"Ratio of total generation capacity to total load: {result:.3f}\n")
            file.write(f"Expected range: 1.2 - 1.6\n")
            file.write(f"Off by: {(((result - 1.6) / 1.6) if result > 1.6 else ((1.2 - result) / 1.2)) * 100:.2f}%\n")
            file.write(f"Validation Criteria 5: **Not Met**\n")
            file.write(f"\n")
            return #"5. Generator capacity vs load --> not met"

    # Calculates Validation Criteria 6:
    # If the number of substations with at least one generator is between 5% and 25% 
    # of the total number of substations, then the validation criteria is met. 
    # Otherwise, it is not met.
    def substationsWithGenerators(substationFile, generatorFile):
        global criteriaMet
        global criteriaNotMet
        bus_substation_dict = dict(zip(busFile['Number'], busFile['SubNumber']))
        substations_with_gens = set()
        for busNum in generatorFile['BusNum']:
            if busNum in bus_substation_dict:
                substations_with_gens.add(bus_substation_dict[busNum])
        count = len(substations_with_gens)
        if count / substationFile['Number'].count() >= .05 and count / substationFile['Number'].count() <= .25:
            criteriaMet += 1
            summaryRows.append(("6. Substations with generators", "Met"))
            file.write(f"#### Validation Criteria 6: Substations with generators\n")
            file.write(f"Percentage of substations with at least one generator: {count / substationFile['Number'].count() * 100:.2f}%\n")
            file.write(f"Expected range: 5% - 25%\n")
            file.write(f"Validation Criteria 6: **Met**\n")
            file.write(f"\n")
            return #"6. Substations with generators --> met "
        else:
            criteriaNotMet += 1
            summaryRows.append(("6. Substations with generators", "Not Met"))
            file.write(f"#### Validation Criteria 6: Substations with generators\n")
            file.write(f"Percentage of substations with at least one generator: {count / substationFile['Number'].count() * 100:.2f}%\n")
            file.write(f"Expected range: 5% - 25%\n")
            file.write(f"Off by: {((count / substationFile['Number'].count() * 100 - 25) / 25 if count / substationFile['Number'].count() * 100 > 25 else (5 - count / substationFile['Number'].count() * 100) / 5) * 100:.2f}%\n")
            file.write(f"Validation Criteria 6: **Not Met**\n")
            file.write(f"\n")
            return #"6. Substations with generators --> not met"

    # Calculates Validation Criteria 7:
    # If the number of generators with a maximum capacity between 25 and 200 MW is at
    # least 40% of the total number of generators, and the number of generators with a
    # maximum capacity greater than 200 MW is between 5% and 20% of the total number of
    # generators, then the validation criteria is met. Otherwise, it is not met.
    # The two bands are separate ([7]): a unit > 200 MW is not counted in 25-200 MW.
    def generatorCapacities(generatorFile):
        global criteriaMet
        global criteriaNotMet
        between25and200 = 0
        above200 = 0
        for capacity in generatorFile['MWMax']:
            if capacity > 200:
                above200 += 1
            elif capacity >= 25:
                between25and200 += 1
        total = len(generatorFile['MWMax'])
        if between25and200 / total >= .40 and above200 / total <= .20 and above200 / total >= .05:
            criteriaMet += 1
            summaryRows.append(("7. Generator capacities", "Met"))
            file.write(f"#### Validation Criteria 7: Generator capacities\n")
            file.write(f"Percentage of generators with maximum capacity between 25 and 200 MW: {between25and200 / total * 100:.2f}%\n")
            file.write(f"Percentage of generators with maximum capacity greater than 200 MW: {above200 / total * 100:.2f}%\n")
            file.write(f"Expected range: 25-200 MW >= 40%, > 200 MW between 5% and 20%\n")
            file.write(f"Validation Criteria 7: **Met**\n")
            file.write(f"\n")
            return #"7. Generator capacities --> met (25-200MV and above 200MV)"
        elif between25and200 / total >= .40:
            criteriaNotMet += 1
            summaryRows.append(("7. Generator capacities", "Not Met"))
            file.write(f"#### Validation Criteria 7: Generator capacities\n")
            file.write(f"Percentage of generators with maximum capacity between 25 and 200 MW: {between25and200 / total * 100:.2f}%\n")
            file.write(f"Percentage of generators with maximum capacity greater than 200 MW: {above200 / total * 100:.2f}%\n")
            file.write(f"Expected range: 25-200 MW >= 40%, > 200 MW between 5% and 20%\n")
            file.write(f"Off by (25-200 MW): 0.00%\n")
            file.write(f"Off by (> 200 MW): {((above200 / total * 100 - 20) / 20 if above200 / total * 100 > 20 else (5 - above200 / total * 100) / 5) * 100:.2f}%\n")
            file.write(f"Validation Criteria 7: **Not Met**\n")
            file.write(f"\n")
            return #"7. Generator capacities --> met (25-200MV), not met (above 200MV)"
        elif above200 / total <= .20 and above200 / total >= .05:
            criteriaNotMet += 1
            summaryRows.append(("7. Generator capacities", "Not Met"))
            file.write(f"#### Validation Criteria 7: Generator capacities\n")
            file.write(f"Percentage of generators with maximum capacity between 25 and 200 MW: {between25and200 / total * 100:.2f}%\n")
            file.write(f"Percentage of generators with maximum capacity greater than 200 MW: {above200 / total * 100:.2f}%\n")
            file.write(f"Expected range: 25-200 MW >= 40%, > 200 MW between 5% and 20%\n")
            file.write(f"Off by (25-200 MW): {(40 - between25and200 / total * 100) / 40 * 100:.2f}%\n")
            file.write(f"Off by (> 200 MW): 0.00%\n")
            file.write(f"Validation Criteria 7: **Not Met**\n")
            file.write(f"\n")
            return #"7. Generator capacities --> not met (25-200MV), met (above 200MV)"
        else:
            criteriaNotMet += 1
            summaryRows.append(("7. Generator capacities", "Not Met"))
            file.write(f"#### Validation Criteria 7: Generator capacities\n")
            file.write(f"Percentage of generators with maximum capacity between 25 and 200 MW: {between25and200 / total * 100:.2f}%\n")
            file.write(f"Percentage of generators with maximum capacity greater than 200 MW: {above200 / total * 100:.2f}%\n")
            file.write(f"Expected range: 25-200 MW >= 40%, > 200 MW between 5% and 20%\n")
            file.write(f"Off by (25-200 MW): {(40 - between25and200 / total * 100) / 40 * 100:.2f}%\n")
            file.write(f"Off by (> 200 MW): {((above200 / total * 100 - 20) / 20 if above200 / total * 100 > 20 else (5 - above200 / total * 100) / 5) * 100:.2f}%\n")
            file.write(f"Validation Criteria 7: **Not Met**\n")
            file.write(f"\n")
            return #"7. Generator capacities --> not met"

    # Calculates Validation Criteria 8:
    # A generator is committed if it is connected (Status == "Closed") and
    # producing positive real power (MW > 0), as in [7]. If 60% - 80% of
    # generators are committed, then the validation criteria is met.
    # Otherwise, it is not met.
    def commitedGenerators(generatorFile):
        global criteriaMet
        global criteriaNotMet
        count = 0
        for status, mw in zip(generatorFile['Status'], generatorFile['MW']):
            if status == "Closed" and mw > 0:
                count += 1
        if count / generatorFile['Status'].count() >= .6 and count / generatorFile['Status'].count() <= .8:
            criteriaMet += 1
            summaryRows.append(("8. Committed generators", "Met"))
            file.write(f"#### Validation Criteria 8: Committed generators\n")
            file.write(f"Percentage of committed generators: {count / generatorFile['Status'].count() * 100:.2f}%\n")
            file.write(f"Expected range: 60% - 80%\n")
            file.write(f"Validation Criteria 8: **Met**\n")
            file.write(f"\n")
            return # "8. Committed generators --> met "
        else:
            criteriaNotMet += 1
            summaryRows.append(("8. Committed generators", "Not Met"))
            file.write(f"#### Validation Criteria 8: Committed generators\n")
            file.write(f"Percentage of committed generators: {count / generatorFile['Status'].count() * 100:.2f}%\n")
            file.write(f"Expected range: 60% - 80%\n")
            file.write(f"Off by: {((count / generatorFile['Status'].count() * 100 - 80) / 80 if count / generatorFile['Status'].count() * 100 > 80 else (60 - count / generatorFile['Status'].count() * 100) / 60) * 100:.2f}%\n")
            file.write(f"Validation Criteria 8: **Not Met**\n")
            file.write(f"\n")
            return # "8. Committed generators --> not met"


    # Calculates Validation Criteria 9:
    def dispatchedGenerators(generatorFile):
        global criteriaMet
        global criteriaNotMet
        count = 0
        committed = 0
        # Only committed (Closed) generators count; Open units are offline with MW = 0
        for status, setPoint, value in zip(generatorFile['Status'], generatorFile['MW'], generatorFile['MWMax']):
            if status == "Closed":
                committed += 1
                if setPoint / value >= .80:
                    count += 1
        if count / committed >= .5:
            criteriaMet += 1
            summaryRows.append(("9. Dispatched generators", "Met"))
            file.write(f"#### Validation Criteria 9: Dispatched generators\n")
            file.write(f"Percentage of dispatched generators: {count / committed * 100:.2f}%\n")
            file.write(f"Expected range: >= 50%\n")
            file.write(f"Validation Criteria 9: **Met**\n")
            file.write(f"\n")
            return # "9. Dispatched generators --> met "
        else:
            criteriaNotMet += 1
            summaryRows.append(("9. Dispatched generators", "Not Met"))
            file.write(f"#### Validation Criteria 9: Dispatched generators\n")
            file.write(f"Percentage of dispatched generators: {count / committed * 100:.2f}%\n")
            file.write(f"Expected range: >= 50%\n")
            file.write(f"Off by: {max(0, (50 - count / committed * 100) / 50) * 100:.2f}%\n")
            file.write(f"Validation Criteria 9: **Not Met**\n")
            file.write(f"\n")
            return # "9. Dispatched generators --> not met"

    # Calculates Validation Criteria 10:
    def generatorPQ(generatorFile):
        global criteriaMet
        global criteriaNotMet
        inRange = 0
        total = 0
        for maxP, maxQ in zip(generatorFile['MWMax'], generatorFile['MvarMax']):
            if pd.isna(maxP) or pd.isna(maxQ) or maxP == 0:
                continue
            total += 1
            if maxQ/maxP >= 0.4 and maxQ/maxP <= .55:
                inRange += 1
        if total > 0 and inRange / total >= .7:
            criteriaMet += 1
            summaryRows.append(("10. Generator PQ", "Met"))
            file.write(f"#### Validation Criteria 10: Generator PQ\n")
            file.write(f"Percentage of generators with PQ ratio between 0.4 and 0.55: {inRange / total * 100:.2f}%\n")
            file.write(f"Expected range: >= 70%\n")
            file.write(f"Validation Criteria 10: **Met**\n")
            file.write(f"\n")
            return # "10. Generator PQ --> met "
        else:
            criteriaNotMet += 1
            summaryRows.append(("10. Generator PQ", "Not Met"))
            file.write(f"#### Validation Criteria 10: Generator PQ\n")
            file.write(f"Percentage of generators with PQ ratio between 0.4 and 0.55: {inRange / total * 100:.2f}%\n")
            file.write(f"Expected range: >= 70%\n")
            file.write(f"Off by: {max(0, (70 - inRange / total * 100) / 70) * 100:.2f}%\n")
            file.write(f"Validation Criteria 10: **Not Met**\n")
            file.write(f"\n")
            return # "10. Generator PQ --> not met"

    # Calculates Validation Criteria 11:
    # powerio reads each branch's x on the system base (100 MVA), so it is
    # converted to the transformer's own base using its MVA rating:
    # x * rate_a / system base. A branch is a transformer if its two
    # buses have different nominal voltages, and its voltage level is its high
    # side kV ([7]). Transformers with no MVA rating (rate_a <= 0) are skipped,
    # since x cannot be converted to their own base. If at least 80% of transformers have
    # a per unit X between 0.05 and 0.2, then the validation criteria is met.
    # Otherwise, it is not met.
    def transformerX(network):
        global criteriaMet
        global criteriaNotMet
        busKV = {bus['id']: bus['base_kv'] for bus in network.buses}
        transformerkVLevel = {kV: {'total':0, 'inRange':0} for kV in voltageLevels}
        noRating = 0

        for branch in network.branches:
            from_kV=busKV[branch['from_id']]
            to_kV=busKV[branch['to_id']]
            if from_kV == to_kV:
                continue

            voltage = round(max(from_kV, to_kV))
            if voltage not in transformerkVLevel:
                continue
            if branch['rate_a'] <= 0:
                noRating += 1
                continue
            transformerkVLevel[voltage]['total'] += 1
            x = branch['x'] * branch['rate_a'] / network.base_mva
            if x >= 0.05 and x <= 0.2:
                transformerkVLevel[voltage]['inRange'] += 1

        results = []
        file.write(f"#### Validation Criteria 11: Transformer X\n")
        if noRating > 0:
            file.write(f"Skipped {noRating} transformer(s) with no MVA rating (rate_a <= 0)\n")
        for voltage in voltageLevels:
            total = transformerkVLevel[voltage]['total']
            inRange = transformerkVLevel[voltage]['inRange']
            if total > 0 and inRange / total >= .8:
                criteriaMet += 1
                summaryRows.append((f"11. Transformer X ({voltage} kV)", "Met"))
                file.write(f"Percentage of transformers at {voltage} kV with per unit X between 0.05 and 0.2: {inRange / total * 100:.2f}%\n")
                file.write(f"Expected range: >= 80%\n")
                file.write(f"Validation Criteria 11 at {voltage} kV: **Met**\n")
                file.write(f"\n")
                results.append(f"11. Transformer X --> met ({voltage} kV)")
            else:
                criteriaNotMet += 1
                summaryRows.append((f"11. Transformer X ({voltage} kV)", "Not Met"))
                if total == 0:
                    file.write(f"No transformers found at {voltage} kV\n")
                else:
                    file.write(f"Percentage of transformers at {voltage} kV with per unit X between 0.05 and 0.2: {inRange / total * 100:.2f}%\n")
                    file.write(f"Expected range: >= 80%\n")
                    file.write(f"Off by: {max(0, (80 - inRange / total * 100) / 80) * 100:.2f}%\n")
                file.write(f"Validation Criteria 11 at {voltage} kV: **Not Met**\n")
                file.write(f"\n")
                results.append(f"11. Transformer X --> not met ({voltage} kV)")

        return #"\n".join(results)

    # Transformer MVA limit and X/R ratio statistics by high voltage level (kV)
    # for the Eastern Interconnection (EI) and WECC, from Birchfield et al.
    # kV: (MVA 10%, MVA median, MVA 90%, X/R 10%, X/R median, X/R 90%)
    transformerEI = {
        69: (10, 42, 115, 10, 20, 50),
        115: (22, 53, 140, 16, 25, 48),
        138: (39, 83, 239, 19, 30, 54),
        161: (48, 100, 276, 18, 32, 68),
        230: (63, 203, 470, 25, 44, 84),
        345: (200, 444, 702, 35, 60, 157),
        500: (215, 812, 1383, 44, 70, 119),
    }
    transformerWECC = {
        69: (7, 26, 83, 10, 20, 37),
        115: (17, 37, 118, 15, 25, 50),
        138: (15, 35, 90, 18, 25, 38),
        161: (30, 63, 125, 19, 27, 46),
        230: (50, 162, 304, 21, 37, 79),
        345: (160, 336, 672, 33, 59, 139),
        500: (150, 600, 1233, 32, 70, 140),
    }

    # Checks a list of (value, 10th percentile, median, 90th percentile). Returns
    # True if at least 80% of values are within the 10th and 90th percentiles and
    # at least 40% are above and 40% are below the median.
    def percentileCheck(checks):
        total = len(checks)
        within = 0
        above = 0
        below = 0
        for value, low, median, high in checks:
            if value >= low and value <= high:
                within += 1
            if value > median:
                above += 1
            if value < median:
                below += 1
        return total > 0 and within / total >= .8 and above / total >= .4 and below / total >= .4

    # Calculates Validation Criteria 12:
    # A branch is a transformer if its two buses have different nominal voltages,
    # and its voltage level is its high side kV. At each voltage level, the
    # transformers' MVA limits and X/R ratios are compared to the 10th percentile,
    # median, and 90th percentile for that level. If at least 80% of transformers
    # are within the 10th and 90th percentiles, and at least 40% are above and 40%
    # are below the median, for both MVA limit and X/R ratio at every voltage
    # level, then the validation criteria is met. Otherwise, it is not met. The
    # less constrained of the EI and WECC values is used, so each one passes if it
    # passes with either. Transformers with a voltage level not in the table are
    # skipped, and transformers with R = 0 are skipped for X/R ratio.
    def transformerMVAandXR(network):
        global criteriaMet
        global criteriaNotMet
        busKV = {bus['id']: bus['base_kv'] for bus in network.buses}
        # group the transformers by high side voltage level
        transformers = {kV: [] for kV in voltageLevels}
        for branch in network.branches:
            fromkV=busKV[branch['from_id']]
            tokV=busKV[branch['to_id']]
            if fromkV == tokV:
                continue
            highkV = round(max(tokV, fromkV))
            if highkV in transformers:
                transformers[highkV].append(branch)

        results = []
        file.write(f"#### Validation Criteria 12: Transformer MVA and X/R\n")
        for highkV in voltageLevels:
            if highkV not in transformerEI:
                file.write(f"{highkV} kV not in the transformer tables\n")
                file.write(f"\n")
                continue
            branches = transformers[highkV]
            mvaMet=False
            xrMet=False

            if len(branches) > 0:
                for table in (transformerEI, transformerWECC):
                    mva10, mvaMedian, mva90, xr10, xrMedian, xr90 = table[highkV]
                    mvaChecks = []
                    xrChecks = []
                    for branch in branches:
                        mvaChecks.append((branch['rate_a'], mva10, mvaMedian, mva90))
                        if branch['r'] > 0:
                            xrChecks.append((branch['x'] / branch['r'], xr10, xrMedian, xr90))

                    if percentileCheck(mvaChecks):
                        mvaMet = True
                    if percentileCheck(xrChecks):
                        xrMet = True

            # unsure if how to return these values without changing the logic of the function.
            if mvaMet and xrMet: 
                criteriaMet += 1
                summaryRows.append((f"12. Transformer MVA and X/R ({highkV} kV)", "Met"))
                file.write(f"Validation Criteria 12 at {highkV} kV: **Met**\n")
                file.write(f"\n")
                results.append(f"12. Transformer MVA and X/R --> met ({highkV} kV)")
            else:
                criteriaNotMet += 1
                summaryRows.append((f"12. Transformer MVA and X/R ({highkV} kV)", "Not Met"))
                file.write(f"Validation Criteria 12 at {highkV} kV: **Not Met**\n")
                file.write(f"\n")
                results.append(f"12. Transformer MVA and X/R --> not met ({highkV} kV)")

        return # "\n".join(results)

    # Calculates Validation Criteria 13:
    # If at least 70% of lines have a p.u. reactance per km between the 10th and
    # 90th percentile of [7] Table 3 (EI) at every voltage level, then the validation criteria is met.
    # Otherwise, it is not met.
    def lineReactancePerKm(topology):
        global criteriaMet
        global criteriaNotMet
        results = []
        file.write(f"#### Validation Criteria 13: Line reactance per km\n")
        for kV in voltageLevels:
            values = topology[kV]
            if np.isnan(values['pctWithin']):
                file.write(f"Validation Criteria 13 at {kV} kV: **Not Applicable** (no [7] Table 3 reference or no lines at this level)\n")
                file.write(f"\n")
                continue
            if values['pctWithin'] >= 70:
                criteriaMet += 1
                summaryRows.append((f"13. Line reactance per km ({kV} kV)", "Met"))
                file.write(f"Percentage of lines at {kV} kV with p.u. reactance per km between the [7] Table 3 10th and 90th percentile: {values['pctWithin']:.2f}%\n")
                file.write(f"Expected range: >= 70%\n")
                file.write(f"Validation Criteria 13 at {kV} kV: **Met**\n")
                file.write(f"\n")
                results.append(f"13. Line reactance per km --> met ({kV} kV)")
            else:
                criteriaNotMet += 1
                summaryRows.append((f"13. Line reactance per km ({kV} kV)", "Not Met"))
                file.write(f"Percentage of lines at {kV} kV with p.u. reactance per km between the [7] Table 3 10th and 90th percentile: {values['pctWithin']:.2f}%\n")
                file.write(f"Expected range: >= 70%\n")
                file.write(f"Off by: {max(0, (70 - values['pctWithin']) / 70) * 100:.2f}%\n")
                file.write(f"Validation Criteria 13 at {kV} kV: **Not Met**\n")
                file.write(f"\n")
                results.append(f"13. Line reactance per km --> not met ({kV} kV)")

        return # "\n".join(results)
                

    # Transmission line X/R ratio and MVA limit statistics by voltage level (kV)
    # for the Eastern Interconnection (EI), from Birchfield et al.
    # kV: (X/R 10%, X/R median, X/R 90%, MVA 10%, MVA median, MVA 90%)
    lineEI = {
        115: (2.5, 4.6, 8.3, 92, 160, 255),
        138: (3.0, 5.7, 9.1, 141, 223, 344),
        161: (4.1, 6.0, 10.0, 176, 265, 410),
        230: (6.4, 9.0, 12.5, 327, 541, 797),
        345: (9.0, 12.0, 16.0, 897, 1195, 1494),
        500: (11.0, 17.0, 26.0, 1732, 2598, 3464),
    }

    # Calculates Validation Criteria 14:
    # A branch is a line at a voltage level if both of its buses are at that
    # voltage and they are in different substations. If at least 70% of lines have
    # an X/R ratio between the 10th and 90th percentile, and at least 70% have an
    # MVA limit between the 10th and 90th percentile, at every voltage level, then
    # the validation criteria is met. Otherwise, it is not met. Lines at a voltage
    # level not in the table are skipped, and lines with R = 0 or an MVA limit of 0
    # are skipped since their values are not given.
    def lineXRandMVA(network):
        global criteriaMet
        global criteriaNotMet
        busKV = {bus['id']: bus['base_kv'] for bus in network.buses}
        file.write(f"#### Validation Criteria 14: Line X/R and MVA\n")

        results = []
        for kV in voltageLevels:
            if kV not in lineEI:
                file.write(f"{kV} kV not in the Eastern Interconnection table\n")
                results.append(f"14. Line X/R and MVA --> data not available ({kV} kV)")
                continue
            
            xr10, xrMedian, xr90, mva10, mvaMedian, mva90=lineEI[kV]
            xrTotal = 0
            xrWithin = 0
            mvaTotal = 0
            mvaWithin = 0
            
            for branch in network.branches:
                fromBus = branch['from_id']
                toBus = branch['to_id']
                if round(busKV[fromBus]) != kV or round(busKV[toBus]) != kV:
                    continue
                if bus_sub_map[fromBus] == bus_sub_map[toBus]:
                    continue
                if branch['r'] > 0:
                    xrTotal += 1
                    if branch['x'] / branch['r'] >= xr10 and branch['x'] / branch['r'] <= xr90:
                        xrWithin += 1
                if branch['rate_a'] > 0:
                    mvaTotal += 1
                    if branch['rate_a'] >= mva10 and branch['rate_a'] <= mva90:
                        mvaWithin += 1

            xrPass = xrTotal > 0 and xrWithin / xrTotal >= .7
            mvaPass = mvaTotal > 0 and mvaWithin / mvaTotal >= .7

            if xrPass and mvaPass:
                criteriaMet += 1
                summaryRows.append((f"14. Line X/R and MVA ({kV} kV)", "Met"))
                file.write(f"Percentage of lines at {kV} kV with X/R ratio between the 10th and 90th percentile: {xrWithin / xrTotal * 100:.2f}%\n")
                file.write(f"Percentage of lines at {kV} kV with MVA limit between the 10th and 90th percentile: {mvaWithin / mvaTotal * 100:.2f}%\n")
                file.write(f"Expected range: >= 70%\n")
                file.write(f"Validation Criteria 14: **Met**\n")
                file.write(f"\n")
                #results.append(f"14. Line X/R and MVA --> met ({kV} kV)")
            else:
                criteriaNotMet += 1
                summaryRows.append((f"14. Line X/R and MVA ({kV} kV)", "Not Met"))
                file.write(f"Percentage of lines at {kV} kV with X/R ratio between the 10th and 90th percentile: {xrWithin / xrTotal * 100:.2f}%\n")
                file.write(f"Percentage of lines at {kV} kV with MVA limit between the 10th and 90th percentile: {mvaWithin / mvaTotal * 100:.2f}%\n")
                file.write(f"Expected range: >= 70%\n")
                file.write(f"Validation Criteria 14: **Not Met**\n")
                file.write(f"\n")
                #results.append(f"14. Line X/R and MVA --> not met ({kV} kV)")

        return #"\n".join(results)

    # Calculates Validation Criteria 15:
    # If the number of lines divided by the number of substations is between
    # 1.1 and 1.4 at every voltage level, then the validation criteria is met.
    # Otherwise, it is not met. Only applies to voltage levels of 115 kV and
    # above, in grids with at least 50 substations at 115 kV or higher ([7]).
    def linesPerSubstationByKV(topology):
        global criteriaMet
        global criteriaNotMet

        file.write(f"#### Validation Criteria 15: Lines per substation by kV\n")
        results = []
        if numSubsAtLeast115 < 50:
            file.write(f"Grid has {numSubsAtLeast115} substations at 115 kV or higher; criteria only applies to grids with at least 50\n")
            file.write(f"Validation Criteria 15: **Not Applicable**\n")
            return
        for kV in voltageLevels:
            if kV < 115:
                file.write(f"Validation Criteria 15 at {kV} kV: **Not Applicable** (only applies at 115 kV and above)\n")
                continue
            values = topology[kV]
            
            if 1.1 <= values['linesPerSub'] <= 1.4:
                criteriaMet += 1
                summaryRows.append((f"15. Lines per substation by kV ({kV} kV)", "Met"))
                file.write(f"Lines per substation at {kV} kV: {values['linesPerSub']:.2f}\n")
                file.write(f"Expected range: 1.1 - 1.4\n")
                file.write(f"Validation Criteria 15 at {kV} kV: **Met**\n")
                file.write(f"\n")
                results.append(f"15. Lines per substation by kV --> met ({kV} kV)\n")
            else:
                criteriaNotMet += 1
                summaryRows.append((f"15. Lines per substation by kV ({kV} kV)", "Not Met"))
                file.write(f"Lines per substation at {kV} kV: {values['linesPerSub']:.2f}\n")
                file.write(f"Expected range: 1.1 - 1.4\n")
                file.write(f"Off by: {(((values['linesPerSub'] - 1.4) / 1.4) if values['linesPerSub'] > 1.4 else ((1.1 - values['linesPerSub']) / 1.1)) * 100:.2f}%\n")
                file.write(f"Validation Criteria 15 at {kV} kV: **Not Met**\n")
                file.write(f"\n")
                results.append(f"15. Lines per substation by kV --> not met ({kV} kV)")

        return #"\n".join(results)

    # Calculates Validation Criteria 16:
    # If between 45% and 55% of lines are on the minimum spanning tree of the
    # substations at every voltage level, then the validation criteria is met.
    # Otherwise, it is not met.
    def linesOnMST(topology):
        global criteriaMet
        global criteriaNotMet

        file.write(f"\n")
        file.write(f"#### Validation Criteria 16: Lines on MST\n")
        file.write(f"Expected range: 45% - 55%\n")
        file.write(f"\n")

        results = []
        for kV in voltageLevels:
            values = topology[kV]
            if 45 <= values['MST_percent'] <= 55:
                criteriaMet += 1
                summaryRows.append((f"16. Lines on MST ({kV} kV)", "Met"))
                file.write(f"Percentage of lines at {kV} kV on the minimum spanning tree: {values['MST_percent']:.2f}%\n")
                file.write(f"Validation Criteria 16 at {kV} kV: **Met**\n")
                file.write(f"\n")
                results.append(f"16. Lines on MST --> met ({kV} kV)")
            else:
                criteriaNotMet += 1
                summaryRows.append((f"16. Lines on MST ({kV} kV)", "Not Met"))
                file.write(f"Percentage of lines at {kV} kV on the minimum spanning tree: {values['MST_percent']:.2f}%\n")
                file.write(f"Off by: {(((values['MST_percent'] - 55) / 55) if values['MST_percent'] > 55 else ((45 - values['MST_percent']) / 45)) * 100:.2f}%\n")
                file.write(f"Validation Criteria 16 at {kV} kV: **Not Met**\n")
                file.write(f"\n")
                results.append(f"16. Lines on MST --> not met ({kV} kV)")

        return #"\n".join(results)

    # Calculates Validation Criteria 17:
    # If 65% to 80% of lines connect 1st Delaunay neighbors, 15% to 25% connect
    # 2nd neighbors, and 3% to 10% connect 3rd or further neighbors at every
    # voltage level, then the validation criteria is met. Otherwise, it is not met.
    def delaunayNeighbors(topology):
        global criteriaMet
        global criteriaNotMet

        file.write(f"#### Validation Criteria 17: Delaunay neighbors\n")
        results = []
        for kV in voltageLevels:
            values = topology[kV]
        
            firstMet = (65 <= values['percentFirst'] <= 80)
            secondMet = (15 <= values['percentSecond'] <= 25)
            thirdMet = (3 <= values['percentThird'] <= 10)
                
            if firstMet:
                file.write(f"Percentage of lines at {kV} kV connecting 1st Delaunay neighbors: {values['percentFirst']:.2f}%\n")
                file.write(f"Expected range: 65% - 80%\n")
                file.write(f"Validation Criteria 17 (1st neighbor) at {kV} kV: **Met**\n")
                file.write(f"\n")
                results.append(f"17. Delaunay neighbors (1st neighbor) --> met ({kV} kV)")
            else:
                file.write(f"Percentage of lines at {kV} kV connecting 1st Delaunay neighbors: {values['percentFirst']:.2f}%\n")
                file.write(f"Expected range: 65% - 80%\n")
                file.write(f"Off by: {(((values['percentFirst'] - 80) / 80) if values['percentFirst'] > 80 else ((65 - values['percentFirst']) / 65)) * 100:.2f}%\n")
                file.write(f"Validation Criteria 17 (1st neighbor) at {kV} kV: **Not Met**\n")
                file.write(f"\n")
                results.append(f"17. Delaunay neighbors (1st neighbor) --> not met ({kV} kV)")

            if secondMet:
                file.write(f"Percentage of lines at {kV} kV connecting 2nd Delaunay neighbors: {values['percentSecond']:.2f}%\n")
                file.write(f"Expected range: 15% - 25%\n")
                file.write(f"Validation Criteria 17 (2nd neighbor) at {kV} kV: **Met**\n")
                file.write(f"\n")
                results.append(f"17. Delaunay neighbors (2nd neighbor) --> met ({kV} kV)")
            else:
                file.write(f"Percentage of lines at {kV} kV connecting 2nd Delaunay neighbors: {values['percentSecond']:.2f}%\n")
                file.write(f"Expected range: 15% - 25%\n")
                file.write(f"Off by: {(((values['percentSecond'] - 25) / 25) if values['percentSecond'] > 25 else ((15 - values['percentSecond']) / 15)) * 100:.2f}%\n")
                file.write(f"Validation Criteria 17 (2nd neighbor) at {kV} kV: **Not Met**\n")
                file.write(f"\n")
                results.append(f"17. Delaunay neighbors (2nd neighbor) --> not met ({kV} kV)")

            if thirdMet:
                file.write(f"Percentage of lines at {kV} kV connecting 3rd Delaunay neighbors: {values['percentThird']:.2f}%\n")
                file.write(f"Expected range: 3% - 10%\n")
                file.write(f"Validation Criteria 17 (3rd neighbor) at {kV} kV: **Met**\n")
                file.write(f"\n")
                results.append(f"17. Delaunay neighbors (3rd neighbor) --> met ({kV} kV)")
            else:
                file.write(f"Percentage of lines at {kV} kV connecting 3rd Delaunay neighbors: {values['percentThird']:.2f}%\n")
                file.write(f"Expected range: 3% - 10%\n")
                file.write(f"Off by: {(((values['percentThird'] - 10) / 10) if values['percentThird'] > 10 else ((3 - values['percentThird']) / 3)) * 100:.2f}%\n")
                file.write(f"Validation Criteria 17 (3rd neighbor) at {kV} kV: **Not Met**\n")
                file.write(f"\n")
                results.append(f"17. Delaunay neighbors (3rd neighbor) --> not met ({kV} kV)")

            if firstMet and secondMet and thirdMet:
                criteriaMet += 1
                summaryRows.append((f"17. Delaunay neighbors ({kV} kV)", "Met"))
            else:
                criteriaNotMet +=1
                summaryRows.append((f"17. Delaunay neighbors ({kV} kV)", "Not Met"))

        return #"\n".join(results)

    # Calculates Validation Criteria 18:
    # If the total line length divided by the minimum spanning tree length is
    # between 1.2 and 2.2 ([7] Table 6) at every voltage level, then the validation
    # criteria is met. Otherwise, it is not met. The 1.4 - 2.6 range from the [7]
    # text is also printed for reference but not scored. Not applicable below
    # 100 kV or in grids with fewer than 50 substations at 115 kV or higher.
    def lineLengthVsMST(topology):
        global criteriaMet
        global criteriaNotMet

        file.write(f"#### Validation Criteria 18: Line length vs MST\n")

        results = []
        if numSubsAtLeast115 < 50:
            file.write(f"Grid has {numSubsAtLeast115} substations at 115 kV or higher; criteria does not apply to grids with fewer than 50\n")
            file.write(f"Validation Criteria 18: **Not Applicable**\n")
            file.write(f"\n")
            return
        for kV in voltageLevels:
            if kV < 100:
                file.write(f"Validation Criteria 18 at {kV} kV: **Not Applicable** (does not apply below 100 kV)\n")
                file.write(f"\n")
                continue
            values = topology[kV]
            textRange = "Met" if 1.4 <= values['lengthRatio'] <= 2.6 else "Not Met"
            if 1.2 <= values['lengthRatio'] <= 2.2:
                criteriaMet += 1
                summaryRows.append((f"18. Line length vs MST ({kV} kV)", "Met"))
                file.write(f"Line length to MST length ratio at {kV} kV: {values['lengthRatio']:.2f}\n")
                file.write(f"Expected range: 1.2 - 2.2 ([7] Table 6)\n")
                file.write(f"[7] text range 1.4 - 2.6 (not scored): {textRange}\n")
                file.write(f"Validation Criteria 18 at {kV} kV: **Met**\n")
                file.write(f"\n")
                results.append(f"18. Line length vs MST --> met ({kV} kV)")
            else:
                criteriaNotMet += 1
                summaryRows.append((f"18. Line length vs MST ({kV} kV)", "Not Met"))
                file.write(f"Line length to MST length ratio at {kV} kV: {values['lengthRatio']:.2f}\n")
                file.write(f"Expected range: 1.2 - 2.2 ([7] Table 6)\n")
                file.write(f"[7] text range 1.4 - 2.6 (not scored): {textRange}\n")
                file.write(f"Off by: {(((values['lengthRatio'] - 2.2) / 2.2) if values['lengthRatio'] > 2.2 else ((1.2 - values['lengthRatio']) / 1.2)) * 100:.2f}%\n")
                file.write(f"Validation Criteria 18 at {kV} kV: **Not Met**\n")
                file.write(f"\n")
                results.append(f"18. Line length vs MST --> not met ({kV} kV)")

        return # "\n".join(results)


    busesPerSubstation(busFile)
    busesNomKV(busFile)
    substationsWithLoad(substationFile)
    loadPerBus(busFile)
    generatorCapacityvLoad(generatorFile)
    substationsWithGenerators(substationFile, generatorFile)
    generatorCapacities(generatorFile)
    commitedGenerators(generatorFile)
    dispatchedGenerators(generatorFile)
    generatorPQ(generatorFile)
    if hasImpedance:
        transformerX(network)
        transformerMVAandXR(network)
        lineReactancePerKm(topology)
        lineXRandMVA(network)
    else:
        file.write("#### Validation Criteria 11-14: Not evaluated\n")
        file.write("The Branch table in Synthetic_East_West_US.aux has no R and X columns, which criteria 11-14 need.\n")
        file.write("\n")
    linesPerSubstationByKV(topology)
    linesOnMST(topology)
    delaunayNeighbors(topology)
    lineLengthVsMST(topology)

    # Summary table of every validation criteria result
    metCount = sum(1 for _, result in summaryRows if result == "Met")
    notMetCount = len(summaryRows) - metCount
    file.write("## Summary\n")
    file.write("| Validation Criteria | Result |\n")
    file.write("| --- | --- |\n")
    for criteria, result in summaryRows:
        file.write(f"| {criteria} | **{result}** |\n")
    file.write("\n")
    file.write("| | Count | Percentage |\n")
    file.write("| --- | --- | --- |\n")
    file.write(f"| Criteria Met | {metCount} | {metCount / len(summaryRows) * 100:.2f}% |\n")
    file.write(f"| Criteria Not Met | {notMetCount} | {notMetCount / len(summaryRows) * 100:.2f}% |\n")
