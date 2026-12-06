import powerio

module = powerio.parse("CaliforniaTestSystem.m")
network = module.value
assert isinstance(network, powerio.BalancedNetwork)
module.diagnostics                          # the reader's findings
powerio.emit(module, "powerworld", "CaliforniaTestSystem.aux")  # the source bytes, unchanged
result = powerio.emit(module, "powerworld")       # text in memory plus findings
