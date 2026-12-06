import powerio

module = powerio.parse("Hawaii40_20231026.aux")
network = module.value
assert isinstance(network, powerio.BalancedNetwork)
module.diagnostics                          # the reader's findings
powerio.emit(module, "matpower", "copy.m")  # the source bytes, unchanged
print("i did something")
