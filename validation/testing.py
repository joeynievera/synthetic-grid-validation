from main import parse_case
# d = parse_case("data/kpg193_v2_0_0_2025.m")  
d = parse_case("data/kpg193_v2_0_0_2025.m")  

print(round(sum(b["Pd"] for b in d["buses"])), "MW")