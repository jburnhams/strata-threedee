# Implementation plan

- [x] **1. Library and viewer**: packs of CC0 models by name, thumbnails, the API other apps use, and the Library and Model pages.
- [ ] **2. Rendering**: done: `realistic` pictures from the standard view, drawn on first ask. To do: Blender as a background job. Named views (front, side, three-quarter, top) at any size, as pictures Etch and Flashtap can use. GPU time is shared through strata-models.
- [ ] **3. Models made by agents**: an agent writes a Blender script from a brief, code checks the result (size, triangles, floating parts), a second model judges the pictures, and a person approves it here.
- [ ] **4. Scenes**: several models placed together, described as data rather than one large file.
- [ ] **5. Movement**: animations that come with a model, and simple ones of our own.

Gaps in step 1's library: no apple. Look for another CC0 pack, or make them in step 3.
