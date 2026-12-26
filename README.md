# Sagar Roadways

A 3D bus booking website for a demo Bengaluru to Goa coach line. Walk around five coaches, step inside, sit in any seat to see the view, and book it.

**Live site: https://sagarganiger07-ctrl.github.io/sagar-roadways/**

![The Vayu coach on the coast road at sunset](docs/hero.jpg)

| Walk down the aisle | See the view from your seat |
| --- | --- |
| ![Inside the coach](docs/inside.jpg) | ![View from a seat](docs/seat.jpg) |

Bookings are a demo: no payment is taken, and names stay in your browser.

Contact: [sagarganiger07@gmail.com](mailto:sagarganiger07@gmail.com)

## How it is made

- **Blender** (Python scripts in `blender/`) builds the coaches, road, sky and textures from code, and bakes the light.
- **Godot 4.8** (`godot/`) runs the 3D scene in the browser through WebGL 2.
- **HTML, CSS and JavaScript** (`site/`, `godot/shell.html`) make the page on top.

## Build it

You need Python with `bpy` 5.3.1, `numpy` and `pillow` in `tools/venv`, and Godot 4.8 with its web export templates. `tools/build.sh` expects Godot in `../tools/godot-4.8/`.

```bash
bash tools/build.sh                      # export the site to build/
python -m http.server 8795 -d build      # then open http://localhost:8795
```

Test it with Selenium in Chrome, at computer and phone size (`pip install selenium` first):

```bash
python tests/test_site.py
```

`bash blender/bake_all.sh` rebuilds the coaches. The finished site is on the `gh-pages` branch.
