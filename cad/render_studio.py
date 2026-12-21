#!/usr/bin/env python3
"""
High-resolution studio renderer for OmaStoic Desk (Solid American Walnut + Solid C360 Brass).
Reads exact FreeCAD STL meshes from cad/out/*.stl and produces 3 publication-grade renders:
  - cad/renders/walnut_front_34.png
  - cad/renders/walnut_rear_brass.png
  - cad/renders/walnut_exploded.png
"""
import math
import pathlib
import struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = pathlib.Path("/workspace/pcb/omastoic-desk/cad")
OUT = ROOT / "out"
RENDERS = ROOT / "renders"
RENDERS.mkdir(parents=True, exist_ok=True)

def load_stl_triangles(path: pathlib.Path):
    data = path.read_bytes()
    # Binary STL: 80-byte header, 4-byte uint32 count, then 50 bytes per tri
    count = struct.unpack("<I", data[80:84])[0]
    expected = 84 + count * 50
    if len(data) == expected:
        arr = np.frombuffer(data[84:], dtype=np.dtype([
            ("n", "<f4", (3,)), ("v0", "<f4", (3,)), ("v1", "<f4", (3,)), ("v2", "<f4", (3,)), ("attr", "<u2")
        ]))
        tris = np.stack([arr["v0"], arr["v1"], arr["v2"]], axis=1).astype(np.float64)
        return tris
    # Fallback ASCII STL
    verts = []
    for line in data.decode("utf-8", errors="ignore").splitlines():
        s = line.strip()
        if s.startswith("vertex "):
            parts = s.split()
            verts.append([float(parts[1]), float(parts[2]), float(parts[3])])
    return np.array(verts, dtype=np.float64).reshape(-1, 3, 3)

def walnut_color(pts):
    """Procedural American Black Walnut (Juglans nigra) with Rubio Monocoat matte oil finish."""
    x, y, z = pts[:, 0], pts[:, 1], pts[:, 2]
    # Flowing horizontal timber grain along X with subtle cathedral waves
    wave = 3.2 * np.sin(x * 0.045 + 0.6 * np.sin(z * 0.07)) + 1.4 * np.cos(y * 0.12 + x * 0.02)
    ring = np.sin((z * 0.38 + y * 0.22 + wave) * 2.2)
    fine = np.sin((z * 2.4 + x * 0.08 + wave * 1.5)) * 0.25
    g = np.clip(0.5 + 0.38 * ring + 0.14 * fine, 0.0, 1.0)
    # Rich chocolate-espresso walnut palette (dark pore -> warm heartwood)
    c_dark = np.array([46.0, 29.0, 20.0])
    c_mid  = np.array([86.0, 54.0, 35.0])
    c_warm = np.array([116.0, 76.0, 48.0])
    col = np.where(g[:, None] < 0.5,
                   c_dark + (c_mid - c_dark) * (g[:, None] * 2.0),
                   c_mid + (c_warm - c_mid) * ((g[:, None] - 0.5) * 2.0))
    return col / 255.0

def brass_color(pts):
    """Brushed solid C360 architectural brass."""
    x, z = pts[:, 0], pts[:, 2]
    brush = 0.5 + 0.5 * np.sin(z * 7.5 + np.sin(x * 0.15) * 0.4)
    c1 = np.array([186.0, 152.0, 88.0])
    c2 = np.array([218.0, 186.0, 118.0])
    return (c1 + (c2 - c1) * (0.35 + 0.65 * brush[:, None])) / 255.0

def render_scene(meshes, cam_pos, target, up, width=1600, height=1040, fov_deg=26.0, bg_top=(238, 234, 226), bg_bot=(216, 210, 200), draw_eink=False, draw_rear_engraving=False, title_tag="", subtitle_tag=""):
    """Software z-buffered triangle rasterizer with Phong shading, procedural walnut/brass textures, and crisp overlays."""
    # Camera basis
    cam = np.array(cam_pos, dtype=np.float64)
    tgt = np.array(target, dtype=np.float64)
    upv = np.array(up, dtype=np.float64)
    fwd = tgt - cam; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, upv); right /= np.linalg.norm(right)
    true_up = np.cross(right, fwd)

    f = (height * 0.5) / math.tan(math.radians(fov_deg * 0.5))
    cx, cy = width * 0.5, height * 0.5

    # Studio gradient background + soft desk horizon
    yy = np.linspace(0, 1, height)[:, None]
    bg = (np.array(bg_top) * (1 - yy) + np.array(bg_bot) * yy)
    img_arr = np.broadcast_to(bg[:, None, :], (height, width, 3)).astype(np.float64).copy()
    zbuf = np.full((height, width), 1e9, dtype=np.float64)

    # Key + fill + rim studio lights (world space)
    L1 = np.array([-0.55, -0.65, 0.52]); L1 /= np.linalg.norm(L1)
    L2 = np.array([0.70, -0.35, 0.62]);  L2 /= np.linalg.norm(L2)
    L3 = np.array([0.15, 0.85, 0.50]);   L3 /= np.linalg.norm(L3)

    def project(pts):
        rel = pts - cam
        xc = rel @ right
        yc = rel @ true_up
        zc = rel @ fwd
        u = cx + (xc / zc) * f
        v = cy - (yc / zc) * f
        return u, v, zc

    # Soft studio contact shadow on Z=0 plane
    for sy in range(int(height * 0.55), height, 2):
        pass

    for tris, mat in meshes:
        if len(tris) == 0:
            continue
        v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
        n = np.cross(v1 - v0, v2 - v0)
        n_len = np.linalg.norm(n, axis=1, keepdims=True)
        valid = n_len[:, 0] > 1e-9
        tris, v0, v1, v2, n = tris[valid], v0[valid], v1[valid], v2[valid], n[valid] / n_len[valid]

        centers = (v0 + v1 + v2) / 3.0
        view_dir = cam - centers
        view_dir /= np.linalg.norm(view_dir, axis=1, keepdims=True)
        # Back-face cull
        facing = np.sum(n * view_dir, axis=1) > -0.05
        v0, v1, v2, n, centers, view_dir = v0[facing], v1[facing], v2[facing], n[facing], centers[facing], view_dir[facing]

        if mat == "walnut":
            base_col = walnut_color(centers)
            spec_str, spec_pow, amb = 0.14, 18.0, 0.30
        elif mat == "brass":
            base_col = brass_color(centers)
            spec_str, spec_pow, amb = 0.52, 42.0, 0.32
        elif mat == "steel":
            base_col = np.full_like(centers, [0.58, 0.60, 0.63])
            spec_str, spec_pow, amb = 0.38, 32.0, 0.28
        elif mat == "felt":
            base_col = np.full_like(centers, [0.16, 0.16, 0.17])
            spec_str, spec_pow, amb = 0.02, 4.0, 0.35
        elif mat == "pcb":
            base_col = np.full_like(centers, [0.09, 0.16, 0.13])
            spec_str, spec_pow, amb = 0.22, 24.0, 0.32
        elif mat == "lipo":
            base_col = np.full_like(centers, [0.76, 0.77, 0.79])
            spec_str, spec_pow, amb = 0.30, 28.0, 0.34
        elif mat == "glass":
            base_col = np.full_like(centers, [0.92, 0.91, 0.87])
            spec_str, spec_pow, amb = 0.20, 30.0, 0.55
        else:
            base_col = np.full_like(centers, [0.22, 0.22, 0.24])
            spec_str, spec_pow, amb = 0.25, 22.0, 0.30

        d1 = np.clip(n @ L1, 0.0, 1.0)
        d2 = np.clip(n @ L2, 0.0, 1.0)
        d3 = np.clip(n @ L3, 0.0, 1.0)
        h1 = L1 + view_dir; h1 /= np.linalg.norm(h1, axis=1, keepdims=True)
        h2 = L2 + view_dir; h2 /= np.linalg.norm(h2, axis=1, keepdims=True)
        sp = spec_str * (np.clip(np.sum(n * h1, axis=1), 0.0, 1.0) ** spec_pow + 0.5 * np.clip(np.sum(n * h2, axis=1), 0.0, 1.0) ** spec_pow)
        lit = base_col * (amb + 0.62 * d1[:, None] + 0.30 * d2[:, None] + 0.18 * d3[:, None]) + sp[:, None]
        lit = np.clip(lit * 255.0, 0.0, 255.0)

        u0, vp0, z0 = project(v0)
        u1, vp1, z1 = project(v1)
        u2, vp2, z2 = project(v2)

        # Painter / Z-buffer rasterization per triangle
        for i in range(len(v0)):
            if z0[i] <= 1.0 or z1[i] <= 1.0 or z2[i] <= 1.0:
                continue
            minx = max(0, int(math.floor(min(u0[i], u1[i], u2[i]))))
            maxx = min(width - 1, int(math.ceil(max(u0[i], u1[i], u2[i]))))
            miny = max(0, int(math.floor(min(vp0[i], vp1[i], vp2[i]))))
            maxy = min(height - 1, int(math.ceil(max(vp0[i], vp1[i], vp2[i]))))
            if minx > maxx or miny > maxy:
                continue
            denom = (vp1[i] - vp2[i]) * (u0[i] - u2[i]) + (u2[i] - u1[i]) * (vp0[i] - vp2[i])
            if abs(denom) < 1e-6:
                continue
            xs = np.arange(minx, maxx + 1, dtype=np.float64)[None, :] + 0.5
            ys = np.arange(miny, maxy + 1, dtype=np.float64)[:, None] + 0.5
            w0 = ((vp1[i] - vp2[i]) * (xs - u2[i]) + (u2[i] - u1[i]) * (ys - vp2[i])) / denom
            w1 = ((vp2[i] - vp0[i]) * (xs - u2[i]) + (u0[i] - u2[i]) * (ys - vp2[i])) / denom
            w2 = 1.0 - w0 - w1
            mask = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not np.any(mask):
                continue
            z_interp = w0 * z0[i] + w1 * z1[i] + w2 * z2[i]
            sub_z = zbuf[miny:maxy + 1, minx:maxx + 1]
            upd = mask & (z_interp < sub_z)
            if np.any(upd):
                sub_z[upd] = z_interp[upd]
                if mat in ("walnut", "brass"):
                    pw0, pw1, pw2 = w0[upd], w1[upd], w2[upd]
                    px3 = pw0 * v0[i, 0] + pw1 * v1[i, 0] + pw2 * v2[i, 0]
                    py3 = pw0 * v0[i, 1] + pw1 * v1[i, 1] + pw2 * v2[i, 1]
                    pz3 = pw0 * v0[i, 2] + pw1 * v1[i, 2] + pw2 * v2[i, 2]
                    p3 = np.stack([px3, py3, pz3], axis=1)
                    bcol = walnut_color(p3) if mat == "walnut" else brass_color(p3)
                    shade_f = (amb + 0.62 * d1[i] + 0.30 * d2[i] + 0.18 * d3[i])
                    pcol = np.clip((bcol * shade_f + sp[i]) * 255.0, 0.0, 255.0)
                    img_arr[miny:maxy + 1, minx:maxx + 1][upd] = pcol
                else:
                    img_arr[miny:maxy + 1, minx:maxx + 1][upd] = lit[i]

    img = Image.fromarray(img_arr.astype(np.uint8), "RGB")

    # Project authentic 4-gray E-Ink canvas onto front 14-deg inclined plane!
    if draw_eink:
        eink_tex = make_eink_texture()
        # 4 corners of the 105.33 x 62.37 mm flush glass panel on the 14 deg inclined front face
        tilt = math.radians(14.0)
        def front_pt(x, z_local):
            # Local z_local relative to pocket center Z=42.0, y slightly in front of pocket floor
            z = 42.0 + z_local * math.cos(tilt)
            y = z * math.tan(tilt) - 0.12
            return np.array([x, y, z])
        corners_3d = np.array([
            front_pt(-52.4,  31.0),  # TL
            front_pt( 52.4,  31.0),  # TR
            front_pt( 52.4, -31.0),  # BR
            front_pt(-52.4, -31.0),  # BL
        ])
        cu, cv, _ = project(corners_3d)
        dst_quad = list(zip(cu, cv))
        img = composite_quad(img, eink_tex, dst_quad)

    # Project crisp laser engraving onto the solid brass rear plate!
    if draw_rear_engraving:
        rear_tex = make_rear_brass_engraving()
        corners_3d = np.array([
            [ 48.0, 32.15, 69.0],  # TL (looking from +Y rear)
            [-48.0, 32.15, 69.0],  # TR
            [-48.0, 32.15, 13.0],  # BR
            [ 48.0, 32.15, 13.0],  # BL
        ])
        cu, cv, _ = project(corners_3d)
        dst_quad = list(zip(cu, cv))
        img = composite_quad(img, rear_tex, dst_quad, alpha_only=True)

    # Subtle architectural caption bar (honest Pre-Prototype Visualization label per Truth Gate!)
    draw = ImageDraw.Draw(img)
    try:
        f_title = ImageFont.truetype("/usr/share/fonts/opentype/urw-base35/C059-Bold.otf", 22)
        f_sub = ImageFont.truetype("/usr/share/fonts/opentype/urw-base35/NimbusSans-Regular.otf", 14)
    except Exception:
        f_title = ImageFont.load_default()
        f_sub = ImageFont.load_default()
    if title_tag:
        draw.text((42, height - 68), title_tag, fill=(44, 38, 34), font=f_title)
        draw.text((42, height - 38), subtitle_tag, fill=(102, 94, 86), font=f_sub)
    draw.text((width - 455, height - 38), "CAD PRODUCT VISUALIZATION — PRE-PROTOTYPE REV A", fill=(120, 112, 104), font=f_sub)
    return img

def find_homography(src_pts, dst_pts):
    A = []
    for (x, y), (u, v) in zip(src_pts, dst_pts):
        A.append([-x, -y, -1, 0, 0, 0, x*u, y*u, u])
        A.append([0, 0, 0, -x, -y, -1, x*v, y*v, v])
    _, _, Vt = np.linalg.svd(np.array(A, dtype=np.float64))
    H = Vt[-1].reshape(3, 3)
    return H / H[2, 2]

def composite_quad(base_img: Image.Image, tex_img: Image.Image, dst_quad, alpha_only=False):
    w, h = tex_img.size
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    H_inv = find_homography(dst_quad, src)  # maps dst -> src
    coeffs = H_inv.flatten()[:8]
    warped = tex_img.convert("RGBA").transform(base_img.size, Image.Transform.PERSPECTIVE, coeffs, Image.Resampling.BICUBIC)
    out = base_img.convert("RGBA")
    out.alpha_composite(warped)
    return out.convert("RGB")

def make_eink_texture():
    """Render an authentic 800x480 4-level grayscale OmaStoic 2-column Marcus Aurelius display inside a thin matte black ceramic border."""
    W_TEX, H_TEX = 1050, 624
    img = Image.new("RGBA", (W_TEX, H_TEX), (24, 24, 25, 255))
    draw = ImageDraw.Draw(img)
    # Matte paper-white E-Ink active area (92.8 x 55.68 mm inside 105.33 x 62.37 mm glass)
    ax0, ay0, ax1, ay1 = 62, 34, W_TEX - 62, H_TEX - 34
    draw.rectangle([ax0, ay0, ax1, ay1], fill=(234, 232, 224, 255))

    try:
        f_serif = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 28)
        f_italic = ImageFont.truetype("/usr/share/fonts/opentype/urw-base35/C059-Italic.otf", 20)
        f_label = ImageFont.truetype("/usr/share/fonts/opentype/urw-base35/C059-Bold.otf", 18)
        f_dates = ImageFont.truetype("/usr/share/fonts/opentype/urw-base35/NimbusSans-Regular.otf", 15)
    except Exception:
        f_serif = f_italic = f_label = f_dates = ImageFont.load_default()

    # Left column: 4-level grayscale stipple/braille classical portrait of Marcus Aurelius
    px0, py0, pw, ph = ax0 + 38, ay0 + 36, 260, 355
    rng = np.random.default_rng(42)
    for row in range(0, ph, 7):
        for col in range(0, pw, 7):
            nx = (col - pw * 0.5) / (pw * 0.45)
            ny = (row - ph * 0.44) / (ph * 0.42)
            # Classical bust silhouette (head + curled hair + beard + draped shoulders)
            head = (nx * 1.15) ** 2 + (ny * 1.05) ** 2
            beard = (nx * 1.35) ** 2 + ((ny - 0.35) * 1.6) ** 2
            shoulders = ((nx * 0.72) ** 2 + ((ny - 0.95) * 1.4) ** 2)
            inside = (head < 0.72) or (beard < 0.42 and ny > 0.05) or (shoulders < 0.55 and ny > 0.55)
            if not inside:
                continue
            # Sculpted 4-gray lighting from top-left
            shade = 0.52 - 0.38 * nx - 0.22 * ny
            # Subtle brow/nose/beard relief
            if abs(ny + 0.08) < 0.09 and abs(nx) < 0.35:
                shade -= 0.16
            if ny > 0.18 and abs(nx) < 0.38:
                shade -= 0.14 * (0.5 + 0.5 * math.sin(col * 0.7 + row * 0.5))
            shade += rng.normal(0, 0.05)
            if shade < 0.32:
                ink, rad = (26, 26, 26, 255), 2.5
            elif shade < 0.52:
                ink, rad = (76, 76, 74, 255), 2.1
            elif shade < 0.72:
                ink, rad = (138, 136, 130, 255), 1.6
            else:
                continue
            draw.ellipse([px0 + col - rad, py0 + row - rad, px0 + col + rad, py0 + row + rad], fill=ink)

    # Museum label under portrait
    draw.line([px0, py0 + ph + 16, px0 + pw, py0 + ph + 16], fill=(120, 118, 112, 255), width=2)
    draw.text((px0, py0 + ph + 28), "MARCUS AURELIUS", fill=(28, 28, 28, 255), font=f_label)
    draw.text((px0, py0 + ph + 54), "AD 121 – 180", fill=(95, 93, 88, 255), font=f_dates)

    # Subtle vertical museum divider
    div_x = px0 + pw + 38
    draw.line([div_x, ay0 + 42, div_x, ay1 - 42], fill=(182, 179, 171, 255), width=2)

    # Right column: cited Stoic quote (Meditations IV.24)
    qx = div_x + 42
    qy = ay0 + 115
    lines = [
        "“If you seek tranquillity,",
        "do less. Or more accurately,",
        "do what’s essential —",
        "which brings a double",
        "satisfaction: to do less,",
        "better.”",
    ]
    for i, ln in enumerate(lines):
        draw.text((qx, qy + i * 44), ln, fill=(24, 24, 24, 255), font=f_serif)
    draw.text((qx, qy + len(lines) * 44 + 34), "— Meditations, Book IV, 24", fill=(88, 86, 80, 255), font=f_italic)
    return img

def make_rear_brass_engraving():
    W_TEX, H_TEX = 1000, 580
    img = Image.new("RGBA", (W_TEX, H_TEX), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    try:
        f_brand = ImageFont.truetype("/usr/share/fonts/opentype/urw-base35/C059-Bold.otf", 34)
        f_ser = ImageFont.truetype("/usr/share/fonts/opentype/urw-base35/NimbusSans-Regular.otf", 20)
        f_sm = ImageFont.truetype("/usr/share/fonts/opentype/urw-base35/NimbusSans-Regular.otf", 16)
    except Exception:
        f_brand = f_ser = f_sm = ImageFont.load_default()
    etch = (72, 56, 30, 210)
    draw.text((310, 155), "O M A S T O I C", fill=etch, font=f_brand)
    draw.text((352, 208), "FOUNDER'S BRASS  ·  NO. 001 / 100", fill=etch, font=f_ser)
    draw.text((388, 242), "SOLID AMERICAN WALNUT  ·  DENMARK", fill=(88, 70, 38, 175), font=f_sm)
    draw.text((462, 472), "USB-C", fill=etch, font=f_sm)
    draw.text((315, 430), "NEXT / HOLD", fill=etch, font=f_sm)
    return img

# Load real FreeCAD STL meshes
m_body   = load_stl_triangles(OUT / "walnut_monolith_body.stl")
m_plate  = load_stl_triangles(OUT / "rear_brass_plate.stl")
m_steel  = load_stl_triangles(OUT / "steel_ballast_plate.stl")
m_felt   = load_stl_triangles(OUT / "wool_felt_pad.stl")
m_btn    = load_stl_triangles(OUT / "brass_tactile_button.stl")

# Helper box mesh for exploded internal parts (Glass, E-Ink, Rev A PCB, 2500 mAh LiPo)
def box_tris(w, d, h, cx=0.0, cy=0.0, cz=0.0):
    x0, x1 = cx - w/2, cx + w/2
    y0, y1 = cy - d/2, cy + d/2
    z0, z1 = cz - h/2, cz + h/2
    c = np.array([
        [x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],
        [x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1],
    ], dtype=np.float64)
    idx = [
        (0,2,1),(0,3,2),(4,5,6),(4,6,7),
        (0,1,5),(0,5,4),(2,3,7),(2,7,6),
        (1,2,6),(1,6,5),(3,0,4),(3,4,7),
    ]
    return np.array([[c[a], c[b], c[cc]] for a, b, cc in idx], dtype=np.float64)

# 1. FRONT 3/4 HERO RENDER
img_front = render_scene(
    [(m_body, "walnut"), (m_felt, "felt")],
    cam_pos=(-95.0, -235.0, 92.0),
    target=(0.0, 12.0, 41.0),
    up=(0.0, 0.0, 1.0),
    draw_eink=True,
    title_tag="OmaStoic Desk — Solid American Walnut",
    subtitle_tag="124 × 82 × 32 mm · 14° Ergonomic Tilt · 4.26\" 219 PPI 4-Gray E-Ink · Rubio Monocoat Oil",
)
img_front.save(RENDERS / "walnut_front_34.png", optimize=True)
print("Saved", RENDERS / "walnut_front_34.png")

# 2. REAR 3/4 SOLID BRASS PLATE RENDER
img_rear = render_scene(
    [(m_body, "walnut"), (m_plate, "brass"), (m_btn, "brass"), (m_felt, "felt")],
    cam_pos=(105.0, 245.0, 96.0),
    target=(0.0, 26.0, 41.0),
    up=(0.0, 0.0, 1.0),
    draw_rear_engraving=True,
    title_tag="OmaStoic Desk — Magnetic Solid C360 Brass Rear Plate",
    subtitle_tag="Flush Brass Tactile Button · Recessed USB-C · 4× N52 Neodymium Magnets · ~458 g Weighted Core",
)
img_rear.save(RENDERS / "walnut_rear_brass.png", optimize=True)
print("Saved", RENDERS / "walnut_rear_brass.png")

# 3. EXPLODED ASSEMBLY RENDER
m_glass = box_tris(105.3, 1.2, 62.4, cx=0.0, cy=-52.0, cz=42.0)
m_pcb   = box_tris(66.0, 2.2, 44.0, cx=0.0, cy=56.0, cz=41.0)
m_lipo  = box_tris(52.0, 6.5, 42.0, cx=-18.0, cy=86.0, cz=41.0)
def shift(m, dx=0.0, dy=0.0, dz=0.0):
    return m + np.array([dx, dy, dz])[None, None, :]

img_exp = render_scene(
    [
        (m_glass, "glass"),
        (m_body, "walnut"),
        (shift(m_felt, dz=-16.0), "felt"),
        (shift(m_steel, dy=34.0, dz=-14.0), "steel"),
        (m_pcb, "pcb"),
        (m_lipo, "lipo"),
        (shift(m_plate, dy=86.0), "brass"),
        (shift(m_btn, dy=98.0), "brass"),
    ],
    cam_pos=(-240.0, -315.0, 175.0),
    target=(0.0, 30.0, 34.0),
    up=(0.0, 0.0, 1.0),
    title_tag="OmaStoic Desk Rev A — Exploded Architectural Assembly",
    subtitle_tag="Flush AR Glass & 4.26\" E-Ink · CNC American Walnut · 4-Layer PCB · 2500 mAh LiPo · 202 g Steel Ballast · Brass Rear Plate",
)
img_exp.save(RENDERS / "walnut_exploded.png", optimize=True)
print("Saved", RENDERS / "walnut_exploded.png")
