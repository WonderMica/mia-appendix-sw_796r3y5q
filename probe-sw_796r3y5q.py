#!/usr/bin/env python3
"""Stdlib-only arithmetic probe for campaign sw_796r3y5q.

Models only the integer formulas read as text at commit d55a268:
  vault ask-of(mid)      = mid * (10000 - leeway_bps) // 10000
  vault floor-of(mid)    = mid * (10000 - slippage_bps) // 10000
  vault floor-out(a, p)  = a * p // (100000000 * 100)
  market pegged-ask      = mid * (10000 + spread_bps) // 10000
                           if that is >= floor, else MAX_UINT (ask off)

Production/activation constants: leeway 1000 bps, slippage 100 bps,
maker spread 1 bp, max chunk 1,000,000 sats. The mid is an illustrative
25,000,000,000,000 (uSTX per sat * 1e10), i.e. 2,500 STX per 1,000,000 sats
at mid. No repository code is imported or executed.
"""

BPS = 10_000
LEEWAY_BPS = 1_000
SLIPPAGE_BPS = 100
SPREAD_BPS = 1
RESTING_SATS = 1_000_000
DUST_SATS = 1
MID0 = 25_000_000_000_000
MAX_UINT = 2**128 - 1


def ask_of(mid: int) -> int:
    return mid * (BPS - LEEWAY_BPS) // BPS


def floor_of(mid: int) -> int:
    return mid * (BPS - SLIPPAGE_BPS) // BPS


def pegged_ask(mid: int, floor: int) -> int:
    pegged = mid * (BPS + SPREAD_BPS) // BPS
    return pegged if pegged >= floor else MAX_UINT


def floor_out(amount_sats: int, price: int) -> int:
    return amount_sats * price // (100_000_000 * 100)


def stx(ustx: int) -> str:
    return f"{ustx / 1_000_000:,.6f} STX ({ustx:,} uSTX)"


print("constants: leeway=1000bps slippage=100bps spread=1bp "
      f"resting={RESTING_SATS:,} sats dust={DUST_SATS} sat")
print(f"dust/resting ratio = {DUST_SATS / RESTING_SATS:.8%}")
print(f"mid0={MID0:,}  initial floor ask-of(mid0)={ask_of(MID0):,}")
print(f"maker proceeds at mid0+1bp for resting: "
      f"{stx(floor_out(RESTING_SATS, pegged_ask(MID0, ask_of(MID0))))}")
print()

# Direction 1: dust place at a peak raises the floor; back at mid0 the ask
# is off although the original floor would have kept it live.
mid_peak = MID0 * 120 // 100
floor_peak = ask_of(mid_peak)
print("DIRECTION 1: raise floor at +20% peak, then mid returns to mid0")
print(f"  mid_peak={mid_peak:,}  dust-place floor={floor_peak:,}")
print(f"  pegged ask at mid0 with original floor: "
      f"{pegged_ask(MID0, ask_of(MID0)):,} (live)")
print(f"  pegged ask at mid0 with dust-raised floor: "
      f"{'MAX_UINT (off)' if pegged_ask(MID0, floor_peak) == MAX_UINT else pegged_ask(MID0, floor_peak)}")
maker = floor_out(RESTING_SATS, pegged_ask(MID0, ask_of(MID0)))
router_floor = floor_out(RESTING_SATS, floor_of(MID0))
print(f"  maker sale at mid0+1bp: {stx(maker)}")
print(f"  router floor at mid0-1% after window: {stx(router_floor)}")
print(f"  difference if forced from maker to router floor: {stx(maker - router_floor)}")
print()

# Direction 2: after a -20% crash the ask is off under the original floor;
# a 1-sat dust place lowers the floor and turns it back on at the crashed mid.
mid_crash = MID0 * 80 // 100
floor_crash = ask_of(mid_crash)
print("DIRECTION 2: lower floor after -20% crash")
print(f"  mid_crash={mid_crash:,}  original floor={ask_of(MID0):,}")
print(f"  pegged ask at crash with original floor: "
      f"{'MAX_UINT (off)' if pegged_ask(mid_crash, ask_of(MID0)) == MAX_UINT else pegged_ask(mid_crash, ask_of(MID0))}")
print(f"  dust-place floor={floor_crash:,}")
print(f"  pegged ask at crash with dust-lowered floor: "
      f"{pegged_ask(mid_crash, floor_crash):,} (live)")
crash_proceeds = floor_out(RESTING_SATS, pegged_ask(mid_crash, floor_crash))
print(f"  sale proceeds at crashed mid+1bp: {stx(crash_proceeds)}")
print(f"  vs maker proceeds at original mid0+1bp: {stx(maker)}")
print(f"  shortfall vs waiting for recovery to mid0: {stx(maker - crash_proceeds)}")
