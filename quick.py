"""Quantity-based quick actions; never alter price, allocations or engineering status."""
import core

def received_update(r,amount):
    incoming=core.calc(r)[1]
    if r['archived'] or not core.known(incoming) or incoming<=0:raise ValueError('No confirmed outstanding order. Use Quick Update to enter actual totals.')
    if not core.known(amount) or not 0<amount<=incoming:raise ValueError('Receipt must be greater than zero and no more than outstanding quantity.')
    new=dict(r,received=r['received']+amount)
    return core.validate(new)

def totals_update(r,purchased,received,used):
    if r['archived']:raise ValueError('Restore the component before updating quantities.')
    new=dict(r,purchased=purchased,received=received,used=used)
    return core.validate(new)
