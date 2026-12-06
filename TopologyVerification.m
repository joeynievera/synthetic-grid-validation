% results = rundcopf('Hawaii40_20231026.m');
% results = rundcopf('case_ACTIVSg200.m');
% plot_mpc('Hawaii40_20231026.m');
%mpc = loadcase ('Hawaii40_20231026.m');
mpc = loadcase ('case_ACTIVSg200.m');

busNum = mpc.bus(:,1);
kV = mpc.bus(:,10);

%coords = readtable('Hawaii40_bus_substation_map.csv'); % Hawaii case
%voltageLevels = [69 138]; % Hawaii test case, two possible line levels
coords = readtable('ACTIVSg200_bus_substation_map.csv'); % Illinois case
voltageLevels = [115 230]; % Illinois/ACTIVSg200 test case


% only include buses with no coordinates (this data hasn't been missing so
% far with IL and HI so might not ever need but just in case)
[~,idx] = ismember(busNum, coords.BusNum);
valid = idx > 0;
busNum = busNum(valid);
kV = kV(valid);
idx = idx(valid);

subNum = coords.SubNum(idx);
lat = coords.Latitude(idx);
lon = coords.Longitude(idx);

% unique substation-level coordinate list (not duplicates)
[uniqueSub, ia] = unique(subNum);
subLat = lat(ia);
subLon = lon(ia);


% transmission lines from matpower file
% define kV and substation number for each node
fromBus = mpc.branch(:,1);
toBus   = mpc.branch(:,2);

[~,fromIdx] = ismember(fromBus,busNum);
[~,toIdx]   = ismember(toBus,busNum);

fromKV = kV(fromIdx);
toKV   = kV(toIdx);

fromSub = subNum(fromIdx);
toSub   = subNum(toIdx);

lat1 = lat(fromIdx); lat2 = lat(toIdx);
lon1 = lon(fromIdx); lon2 = lon(toIdx);
lat1 = lat1(:); lat2 = lat2(:); lon1 = lon1(:); lon2 = lon2(:);

% converting coordinates to km
R = 6371; % earth radius
dLat = deg2rad(lat2 - lat1);
dLon = deg2rad(lon2 - lon1);
a = sin(dLat/2).^2 + cos(deg2rad(lat1)).*cos(deg2rad(lat2)).*sin(dLon/2).^2;
c = 2*atan2(sqrt(a),sqrt(1-a));
actualDistance_km = R*c;





for v = voltageLevels
    fprintf('Voltage level: %d kV\n', v);
    % Substations that have at least one bus at this voltage
    subsAtV = unique(subNum(kV == v));
    [~, locIdx] = ismember(subsAtV, uniqueSub);
    voltageLat = subLat(locIdx);
    voltageLon = subLon(locIdx);
    voltageBuses = subsAtV; % now substation IDs, not bus IDs
    nNodes = length(voltageBuses);
    fprintf('Number of substations: %d\n',nNodes);

    % Both ends same voltage, not doubling up on same one
    actualLineMask = (fromKV == v) & (toKV == v);
    actualFrom = fromSub(actualLineMask); % substation IDs now
    actualTo = toSub(actualLineMask);
    actualLengths = actualDistance_km(actualLineMask);
    nActualLines = length(actualFrom);
    fprintf('Number of actual transmission lines: %d\n', nActualLines);

    % Lines/Substation by kV level
    linesPerSub = nActualLines/nNodes;
    fprintf('Lines/Substation by kV level: %.2f\n', linesPerSub);

    % Pairwise geographic distance matrix
    D = zeros(nNodes,nNodes);
    for i = 1:nNodes
        for j = i+1:nNodes
            dLat = deg2rad(voltageLat(j)-voltageLat(i));
            dLon = deg2rad(voltageLon(j)-voltageLon(i));
            a = sin(dLat/2)^2 + cos(deg2rad(voltageLat(i)))*cos(deg2rad(voltageLat(j)))*sin(dLon/2)^2;
            c = 2*atan2(sqrt(a),sqrt(1-a));
            D(i,j) = R*c; D(j,i) = D(i,j);
        end
    end

    Gcomplete = graph(D);
    T = minspantree(Gcomplete);
    MST_length_km = sum(T.Edges.Weight);
    fprintf('\nMST length: %.3f km\n',MST_length_km);

    MST_nodes = T.Edges.EndNodes;
    MST_bus1 = voltageBuses(MST_nodes(:,1));
    MST_bus2 = voltageBuses(MST_nodes(:,2));
    MST_edges = sort([MST_bus1 MST_bus2],2);
    actual_edges = sort([actualFrom actualTo],2);

    isOnMST = false(nActualLines,1);
    for i = 1:nActualLines
        isOnMST(i) = ismember(actual_edges(i,:),MST_edges,'rows');
    end
    MST_percent = 100 * sum(isOnMST) / nActualLines;
    fprintf('Actual lines on MST: %d\n',sum(isOnMST));
    fprintf('Percent of actual lines on MST: %.2f %%\n', MST_percent);

    % Delaunay on unique substation points
    DT = delaunayTriangulation(voltageLat,voltageLon);
    delaunayEdges_idx = DT.edges;

    GD = graph(delaunayEdges_idx(:,1), delaunayEdges_idx(:,2));

    [~,actualFromLocal] = ismember(actualFrom,voltageBuses);
    [~,actualToLocal]   = ismember(actualTo,voltageBuses);

    delaunayNeighborOrder = zeros(nActualLines,1);
    for i = 1:nActualLines
        delaunayNeighborOrder(i) = distances(GD,actualFromLocal(i),actualToLocal(i));
    end

    nFirst  = sum(delaunayNeighborOrder == 1);
    nSecond = sum(delaunayNeighborOrder == 2);
    nThird  = sum(delaunayNeighborOrder >= 3);

    fprintf('\nDelaunay neighbor distribution:\n');
    fprintf('1st neighbor:  %d lines (%.2f %%)\n', nFirst,100*nFirst/nActualLines);
    fprintf('2nd neighbor:  %d lines (%.2f %%)\n', nSecond,100*nSecond/nActualLines);
    fprintf('3rd+ neighbor:  %d lines (%.2f %%)\n', nThird,100*nThird/nActualLines);

    totalActualLength_km = sum(actualLengths);
    lengthRatio = totalActualLength_km / MST_length_km;
    fprintf('\nTotal actual line length: %.3f km\n', totalActualLength_km);
    fprintf('MST length: %.3f km\n', MST_length_km);
    fprintf('Actual length / MST length: %.3f\n', lengthRatio);

    %% Birchfield verification requirement 13, Line p.u., per-dist. 
    % reactance, by kV level
    % branches from Matpower standard - col 3=BR_R, 4=BR_X 6=RATE_A, 9=TAP
    branchR = mpc.branch(:,3);
    branchX = mpc.branch(:,4);
    branchRate = mpc.branch(:,6); % MVA limit
    branchTap = mpc.branch(:,9); % transformer vs line
     
    XoR = branchX ./ branchR;
    Xpu_per_km = branchX ./ actualDistance_km;
    
    mask13 = (fromKV == v) & actualDistance_km > 0;
    vals13 = Xpu_per_km(mask13);
    p13 = prctile(vals13,[10 50 90]);
    fprintf('Line p.u. X per km @ %d kV (N=%d):\n', v, numel(vals13));
    fprintf('10%%: %.6f   Median: %.6f   90%%: %.6f\n', p13(1), p13(2), p13(3));
    withinWindow = vals13 >= p13(1) & vals13 <= p13(3);
    pctWithin = 100 * sum(withinWindow) / numel(vals13);
    fprintf('Percent of lines within 10-90%% window: %.2f %% (%d of %d)\n', ...
    pctWithin, sum(withinWindow), numel(vals13));
    % Verify this against Illinois later I don't think this is right but it
    % still fits the criteria threshholds?




%Step 14 stuff but not working right now :(
   % %% Birchfield verification requirement 14, Line X/R ratio and MVA Limits, by kV level
   %  fprintf('\nLine X/R ratio and MVA limit, by kV level\n');
   %  fprintf('%8s %6s | %9s %9s %9s | %9s %9s %9s | %14s\n', ...
   %      'kV','N','XR-10%','XR-Med','XR-90%','MVA-10%','MVA-Med','MVA-90%','%in10-90 (XR/MVA)');
   % 
   %  mask = (fromKV == v);
   %  xr  = XoR(mask);
   %  mva = branchRate(mask);
   % 
   %  pxr  = prctile(xr,[10 50 90]);
   %  pmva = prctile(mva,[10 50 90]);
   % 
   %  fprintf('%8d %6d | %9.2f %9.2f %9.2f | %9.0f %9.0f %9.0f\n', ...
   %      v, numel(xr), pxr(1), pxr(2), pxr(3), pmva(1), pmva(2), pmva(3));
   % 
   %  % Percent within the 10-90 window
   %  xrWithin10_90  = xr  >= pxr(1)  & xr  <= pxr(3);
   %  mvaWithin10_90 = mva >= pmva(1) & mva <= pmva(3);
   % 
   %  pctXR  = 100 * sum(xrWithin10_90) / numel(xr);
   %  pctMVA = 100 * sum(mvaWithin10_90) / numel(mva);
   % 
   %  fprintf('Percent within 10-90%% range for X/R: %.1f%% (%d of %d) and for MVA: %.1f%% (%d of %d)\n', ...
   %      pctXR, sum(xrWithin10_90), numel(xr), pctMVA, sum(mvaWithin10_90), numel(mva));
   %  fprintf('Result matching table: %.0f/%.0f\n', pctXR, pctMVA);

fprintf('________________\n________________\n________________\n');



end
