# Rideline: Beyond the Roads
3D motorcycle adventure for the browser (Playgama). Three.js, TypeScript, Vite, Rapier.
- `docs/CONTRACT.md` is the agreement between the parts. `docs/DEVELOPMENT_ROADMAP.md`: the milestones; now: Milestone 1 (one bike, one rider, a test road, two cameras).
- Order of importance: riding feel, look, exploration, variety, progression, speed on phones. Never a car with a motorcycle on top.
- Playgama rules that shape the code: no Esc key, saves only through the Bridge, no sound made in code, no real brands, no requests to other servers, stock assets not used as they are.
- Plain, short comments that say why. No placeholder modules, no fake functions. Relative imports with `.ts`, so that Node can run the tests (`npm test`) without a build.
- Models come from Blender scripts in `assets-src/` (`pip install bpy` works), so that they can be changed and built again.
- No personal data, real names or model identifiers of AI tools in files or commit texts (the fixed attribution lines at the end of a commit are fine).
