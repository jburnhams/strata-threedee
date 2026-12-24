# Progress log

## 2026-12-24: the library and its viewer

- Started from python-app-template. The first use is simple objects for Flashtap and Etch, so the packs are low-detail and flat-coloured: they read at thumbnail size, and most files are 10 to 100 kB.
- The packs: three KayKit packs (Kay Lousberg) and mintdotgg/free-low-poly-models (Kenney and Quaternius), all CC0. Every still was looked at. Dropped because they were hard to recognise or wrongly named: a bin, a decorated fridge, a striped rug, a dirty bowl, a menu, a sunfish, a frog and a go-kart.
- No pack is to scale: a car is 0.8 m long, a tomato 0.75 m wide, and one pack stretches its files to 1.9 m. `real_size` is therefore false unless a pack's sizes were checked, and the page then shows no size.
- Importing all four from GitHub took about 40 seconds.
- Lighting was measured on a matt white cube in both the viewer and the stills: the top comes out at about 243 of 255, so a colour looks as it was painted. The first settings of both washed out pale parts.
