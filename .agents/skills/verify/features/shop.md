# Comic shop

Players can spend royalties on permanent upgrades and reclaim them with a refund.

## Sub-features

- `shop-buy` buys one Training Montage rank with exact funds.
- `shop-deny` rejects another purchase with an empty purse.
- `shop-refund` restores the original balance and price.

## How to get to it (user POV)

Choose **Comic shop** at the title. From results, **Back to the comic shop**
first returns to the title. Choose **Comic shop** there.

## Driving it with verify

Preconditions: Doctor passed. The shop command supplies a disposable save
with exactly 60 royalties and no ranks. Require that balance in `initial.cfg`.

- **Buy.** Run `.agents/skills/verify/verify shop`. The Training Montage price
  starts at 60 in dark ink. After one click expect 0 royalties, one filled pip
  and a red 96 price. Check `coins=0` and `training=1` in `purchased.cfg`.
- **Try again.** The second click must leave the balance, rank and price
  unchanged. Compare the unaffordable frame and the second save read in the log.
- **Refund.** Refund everything restores 60 royalties, no filled pips and
  the 60 price. Back returns to the title. Check `coins=60` and `training=0`
  in `shop.cfg`.
- **After results.** Run `.agents/skills/verify/verify issue`. The last two
  frames must show the returned title and then `THE COMIC SHOP`.

## Gotchas

An ordinary empty save cannot afford the first rank. Do not substitute a
staged gallery image or a player's save for the funded run.
