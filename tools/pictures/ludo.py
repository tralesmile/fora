"""3D pictures for Ludo Finds: our own generic objects on a transparent background, so the page colour shows through."""
import random
from kit import *
import bpy, bmesh, math, sys


def noisy(c1, c2, scale=5, lo=.45, hi=.6, rough=.6, bump=0, coat=0):
    m = mat(c1, rough, coat=coat); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord'); t = nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 5
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = lo; r.color_ramp.elements[1].position = hi; r.color_ramp.elements[0].color = srgb(c1); r.color_ramp.elements[1].color = srgb(c2)
    L = nt.links.new; L(tc.outputs['Object'], t.inputs['Vector']); L(t.outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs['Base Color'])
    if bump:
        p = nt.nodes.new('ShaderNodeBump'); p.inputs['Strength'].default_value = bump; p.inputs['Distance'].default_value = .03; L(t.outputs[0], p.inputs['Height']); L(p.outputs[0], b.inputs['Normal'])
    return m


def cloth_mat(c):
    return mat(c, .95, bump=.5, scale=140)


def blob(parts, m, voxel=.035, smooth=8):
    """Melts balls (x,y,z,rx,ry,rz) into one body."""
    obs = []
    for q in parts:
        o = ball(q[0], q[1], q[2], 1, None, (q[3], q[4], q[5]), q[6] if len(q) > 6 else (0, 0, 0)); o.modifiers.clear(); obs.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); o = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel; r.use_smooth_shade = True
    s = o.modifiers.new('s', 'SMOOTH'); s.factor = .5; s.iterations = smooth
    o.data.materials.clear(); o.data.materials.append(m); return o


def strip(pts, width, th, m, axis='y'):
    """A ribbon along pts (x,z), extruded in y."""
    vs = []; fs = []
    for x, z in pts: vs += [(x, -width / 2, z), (x, width / 2, z)]
    for i in range(len(pts) - 1): fs.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    me = bpy.data.meshes.new('st'); me.from_pydata(vs, [], fs); o = bpy.data.objects.new('st', me); bpy.context.collection.objects.link(o)
    s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = th; b = o.modifiers.new('b', 'BEVEL'); b.width = th * .3; b.segments = 3
    me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    return o


def prism(pts, h, m, z=0, bev=.04):
    n = len(pts); vs = [(x, y, z) for x, y in pts] + [(x, y, z + h) for x, y in pts]
    fs = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    me = bpy.data.meshes.new('p'); me.from_pydata(vs, [], fs); o = bpy.data.objects.new('p', me); bpy.context.collection.objects.link(o)
    if bev: b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 4
    return fin(o, m)


def stage(target=(0, 0, .8), dist=9, az=-26, el=20, lens=78, power=1.0, floor=True):
    s = bpy.context.scene; s.render.film_transparent = True; s.render.image_settings.color_mode = 'RGBA'
    if floor:
        bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.is_shadow_catcher = True
    area((-5, -4, 7), (0, 0, .6), 2.4, 640 * power, (1, .97, .93)); area((6, -3, 4), (0, 0, .8), 4, 130 * power, (.92, .95, 1)); area((1.5, 5, 6), (0, 0, .8), 2.5, 300 * power)
    a, e = R(az), R(el); t = Vector(target); cam(t + Vector((dist * math.sin(a) * math.cos(e), -dist * math.cos(a) * math.cos(e), dist * math.sin(e))), target, lens)


def pickle(m, loc=(0, 0, 0), rot=(0, 0, 0), k=1):
    random.seed(4); parts = []
    for i in range(15):
        t = i / 14; x = -1.55 + 3.1 * t; r = .56 * math.sin(math.pi * (.13 + .74 * t)) ** .55; parts.append((x, 0, .16 * math.cos((t - .5) * 3) * 2, .34, r, r))
    for i in range(75):
        t = random.uniform(.05, .95); a = random.random() * 6.283; x = -1.55 + 3.1 * t; r = .55 * math.sin(math.pi * (.13 + .74 * t)) ** .55; c = .32 * math.cos((t - .5) * 3)
        parts.append((x, r * math.cos(a), c + r * math.sin(a), .085, .085, .085))
    b = blob(parts, m, .03, 5); return b


def baguette(L=1.7, r=.55, flat=.72, loc=(0, 0, 0), rot=(0, 0, 0), n=5):
    crust = noisy('#b8651c', '#dc9a3e', 3.2, .35, .7, .6, .25); crumb = noisy('#f0cf94', '#fbe7bf', 6, .3, .7, .85, .5)
    pts = [(r * math.sin(math.pi * (i / 40)) ** .42, -L + 2 * L * i / 40) for i in range(41)]
    b = lathe(pts, crust, (0, 0, 0), (0, 90, 0)); b.scale = (flat, 1, 1); gs = [b]
    for i in range(n):
        x = -L * .68 + i * L * 1.36 / (n - 1); o = ball(x, 0, r * flat * .84, 1, crumb, (.3, .1, .09), (0, 0, 62)); gs.append(o)
    return group(gs, loc, rot)


def go(n, w=900, samples=110):
    s = reset(w, w, samples); random.seed(1); s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.look = 'None'; s.world.node_tree.nodes['Background'].inputs[1].default_value = .42
    white = mat('#f3f3f1', .35, coat=.3); black = mat('#1b1b1f', .4); steel = mat('#c9ccd0', .22, 1); red = mat('#d92f22', .32, coat=.5); glass = mat('#f7fbfb', .02, trans=1, ior=1.45)
    if n == 'yodeling-pickle':
        g = pickle(noisy('#3f7a1e', '#6ea52f', 2.4, .35, .7, .34, .0, .6)); btn = cyl(-.95, -.52, .28, .15, .12, red, .04, (90, 0, 0)); gr = [cyl(.55 + .13 * i, -.555, .33 + .13 * j - .02 * i, .038, .05, black, 0, (90, 0, 0), v=20) for i in range(4) for j in (-1, 0, 1)]
        group([g, btn] + gr, (0, 0, .62), (0, -26, 0)); stage((0, 0, .85), 9.4, -8, 12)
    if n == 'umbrella-hat':
        cols = ['#e23b2e', '#f7f5ef'] ; N = 8; H = .95; rr = 2.0
        for k in range(N):
            vs = []; fs = []; A = 10; B = 14
            for i in range(A + 1):
                for j in range(B + 1):
                    u = j / B; t = i / A; a = 2 * math.pi * (k + t) / N; sag = 1 - .075 * math.sin(math.pi * t) * u ** 2; r = rr * u * sag
                    vs.append((r * math.cos(a), r * math.sin(a), 1.75 + H * (1 - u ** 2.1) - .10 * math.sin(math.pi * t) * u))
            for i in range(A):
                for j in range(B): q = i * (B + 1) + j; fs.append((q, q + 1, q + B + 2, q + B + 1))
            me = bpy.data.meshes.new('u'); me.from_pydata(vs, [], fs); o = bpy.data.objects.new('u', me); bpy.context.collection.objects.link(o); me.materials.append(mat(cols[k % 2], .55)); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = .025
            for p in me.polygons: p.use_smooth = True
            a = 2 * math.pi * k / N; tube([(0, 0, 2.6), (rr * .55 * math.cos(a), rr * .55 * math.sin(a), 2.3), (rr * math.cos(a), rr * math.sin(a), 1.74)], .014, steel); ball(rr * math.cos(a), rr * math.sin(a), 1.74, .045, steel)
        ball(0, 0, 2.75, .09, red); cyl(0, 0, 2.05, .05, 1.2, steel, .01)
        lathe([(.74, .98), (.78, .98), (.78, 1.24), (.74, 1.24)], black, solid=.03)
        for k in range(4): a = k * math.pi / 2 + .4; tube([(.76 * math.cos(a), .76 * math.sin(a), 1.2), (.5 * math.cos(a), .5 * math.sin(a), 1.52), (0, 0, 1.62)], .035, black)
        tube([(-.76, 0, 1.0), (-.6, -.15, .4), (0, -.25, .1), (.6, -.15, .4), (.76, 0, 1.0)], .025, black); ball(0, -.25, .1, .07, red); stage((0, 0, 1.45), 12.2, -18, 5)
    if n == 'baguette-slippers':
        for sx, rz in ((-.72, 82), (.72, 98)):
            g = baguette(1.75, .72, .72, (sx, 0, .5), (0, 0, rz), 4)
            o = ball(sx * 1.02, -.62, .93, 1, cloth_mat('#5a3b23'), (.47, .72, .22)); lathe([(.46, 0), (.55, .02), (.56, .09), (.47, .1)], cloth_mat('#f6ead2'), (sx * 1.02, -.62, .98)).scale = (1, 1.5, 1)
        stage((0, 0, .5), 10.5, -30, 34)
    if n == 'toilet-golf':
        gr = cloth_mat('#2f9a4b'); pts = [(1.9 * math.cos(a) * (1 + .12 * math.cos(2 * a)), 1.15 * math.sin(a)) for a in [2 * math.pi * i / 60 for i in range(60)]]; prism(pts, .1, gr, 0, .03)
        cyl(.95, .25, .105, .19, .012, black, 0); cyl(.95, .25, .95, .018, 1.7, white, 0); prism([(0, 0), (.62, .2), (0, .4)], .02, red, 0, 0).matrix_world = __import__('mathutils').Matrix.Translation((.96, .25, 1.36)) @ __import__('mathutils').Matrix.Rotation(R(90), 4, 'X')
        ball(-.55, -.3, .21, .11, white); ball(-1.0, .35, .21, .11, white)
        tube([(-.85, -.42, .2), (-1.15, -.7, 1.2), (-1.42, -.95, 2.15)], .035, steel); tube([(-1.27, -.81, 1.65), (-1.35, -.88, 1.9), (-1.42, -.95, 2.15)], .065, black); box(-.8, -.38, .2, .12, .42, .15, steel, .03, (0, 0, -12));
        lathe([(.17, 0), (.42, 0), (.42, .8), (.17, .8), (.17, 0)], cloth_mat('#f7f6f2'), (1.45, -1.05, .0)); stage((-.05, -.1, .85), 12, -20, 24)
    if n == 'emergency-underpants':
        tin = mat('#d8dbdd', .28, 1); lab = mat('#d92f22', .4)
        cyl(0, 0, .45, 1.0, .9, tin, .04); cyl(0, 0, .45, 1.008, .62, lab, .0); lid = group([cyl(0, 0, 0, 1.03, .16, tin, .04), cyl(0, 0, .085, .82, .01, lab, 0)], (1.45, -.5, .92), (0, 62, -20))
        for i, a in enumerate((-32, 0, 32)): pass
        cw = cloth_mat('#fbfaf6'); random.seed(3)
        # briefs held up out of the tin
        vs = []; fs = []; W = 24; Hh = 22
        for j in range(Hh + 1):
            v = j / Hh
            for i in range(W + 1):
                u = -1 + 2 * i / W; half = .3 + .9 * min(1, v / .6) ** 2.6; x = u * half; z = v * 1.45; vs.append((x, .12 * math.cos(u * 1.4) + .05 * math.sin(7 * u + 3 * v) * v, z))
        for j in range(Hh):
            for i in range(W): q = j * (W + 1) + i; fs.append((q, q + 1, q + W + 2, q + W + 1))
        me = bpy.data.meshes.new('b'); me.from_pydata(vs, [], fs); o = bpy.data.objects.new('b', me); bpy.context.collection.objects.link(o); me.materials.append(cw); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = .06; sd.offset = 0; sb = o.modifiers.new('x', 'SUBSURF'); sb.render_levels = 1; o.location = (0, 0, .72)
        for p in me.polygons: p.use_smooth = True
        o.rotation_euler = (R(-8), 0, R(-6))
        tube([(-1.17, .06, 2.1), (0, -.06, 2.13), (1.17, .06, 2.1)], .055, mat('#d92f22', .7)).rotation_euler = (0, 0, R(-6))
        for sg in (-1, 1): tube([(sg * (.3 + .9 * min(1, v / .6) ** 2.6), .12 * math.cos(1.4) + .05 * math.sin(7 * sg + 3 * v) * v - .02, .72 + v * 1.45) for v in (.12, .25, .38, .5, .6)], .035, mat('#d92f22', .7)).rotation_euler = (R(0), 0, R(-6))
        text('EMERGENCY', 0, -1.013, .45, .2, mat('#ffffff', .5), (90, 0, 0)); stage((.15, 0, 1.05), 10.6, -10, 12)
    if n == 'giant-gummy-bear':
        g = mat('#e01f2d', .12, trans=.85, ior=1.33, coat=.7); b = next(q for q in g.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'); b.inputs['Subsurface Weight'].default_value = .3; b.inputs['Emission Color'].default_value = srgb('#c0101c'); b.inputs['Emission Strength'].default_value = .12
        blob([(0, 0, .95, .78, .62, .95), (0, -.03, 2.05, .66, .55, .6), (0, -.5, 1.93, .28, .24, .22), (-.48, 0, 2.55, .23, .17, .23), (.48, 0, 2.55, .23, .17, .23), (-.6, -.42, 1.28, .2, .36, .2, (0, 0, 24)), (.6, -.42, 1.28, .2, .36, .2, (0, 0, -24)), (-.48, -.48, .32, .3, .52, .3), (.48, -.48, .32, .3, .52, .3)], g, .03, 9)
        nr = noisy('#ffd23c', '#ffd23c'); y = mat('#ffc01e', .15, trans=.8, ior=1.33, coat=.7); gn = mat('#2fae3c', .15, trans=.8, ior=1.33, coat=.7)
        for x, yy, rz, m2 in ((1.45, -.6, 20, y), (1.85, -.15, -15, gn), (-1.45, -.75, 0, gn)):
            o = blob([(0, 0, .95, .78, .62, .95), (0, -.03, 2.05, .66, .55, .6), (0, -.5, 1.93, .28, .24, .22), (-.48, 0, 2.55, .23, .17, .23), (.48, 0, 2.55, .23, .17, .23), (-.6, -.42, 1.28, .2, .36, .2, (0, 0, 24)), (.6, -.42, 1.28, .2, .36, .2, (0, 0, -24)), (-.48, -.48, .32, .3, .52, .3), (.48, -.48, .32, .3, .52, .3)], m2, .05, 6); o.scale = (.17,) * 3; o.location = (x, yy, 0); o.rotation_euler = (0, 0, R(rz))
        stage((.1, 0, 1.3), 10.5, -16, 10)
    if n == 'bacon-bandages':
        def ph(x): return .11 * math.sin(x * 3.6)
        meat = noisy('#a92a20', '#7e1a14', 3, .4, .7, .45, .15); fat = noisy('#f3cfae', '#f8e3cb', 4, .4, .7, .5)
        def rasher(loc, rot):
            gs = []; ws = [(.15, meat), (.1, fat), (.17, meat), (.07, fat), (.13, meat)]; y = -.31
            for wd, mm in ws:
                pts = [(-1.5 + 3 * i / 60, ph(-1.5 + 3 * i / 60)) for i in range(61)]; o = strip(pts, wd, .05, mm); o.location = (0, y + wd / 2, 0); y += wd; gs.append(o)
            pad = [(-.42 + .84 * i / 16, ph(-.42 + .84 * i / 16) + .05) for i in range(17)]; gs.append(strip(pad, .5, .05, cloth_mat('#fbf6ec'))); return group(gs, loc, rot)
        rasher((-.35, -.75, .25), (0, 0, 18)); rasher((.2, .35, .25), (0, 0, 4));
        box(1.35, 1.35, .32, 1.7, 1.1, .6, mat('#d8dbdd', .28, 1), .12, (0, 0, -18)); box(1.35, 1.35, .63, 1.45, .85, .03, mat('#d92f22', .4), .01, (0, 0, -18)); stage((.35, .3, .2), 11.4, -14, 44)
    if n == 'toilet-night-light':
        s.world.node_tree.nodes['Background'].inputs[1].default_value = .35
        bowl = lathe([(0, .02), (.42, .02), (.46, .1), (.38, .5), (.48, .85), (.82, 1.25), (.92, 1.45), (.92, 1.5), (.7, 1.5), (.66, 1.38), (.42, .95), (0, .85)], white); bowl.scale = (1, 1.28, 1)
        seat = lathe([(.66, 1.52), (.95, 1.52), (.97, 1.56), (.94, 1.6), (.67, 1.6), (.64, 1.56), (.66, 1.52)], white); seat.scale = (1, 1.28, 1)
        lid = cyl(0, 0, 0, .96, .07, white, .03); lid.scale = (1, 1.25, 1); lid.rotation_euler = (R(80), 0, 0); lid.location = (0, 1.28, 2.75)
        box(0, 1.75, 2.25, 1.9, .62, 1.75, white, .12); box(0, 1.75, 3.17, 2.0, .7, .14, white, .05); box(0, 1.5, .6, .7, .9, 1.2, white, .15); tube([(-.72, 1.4, 2.8), (-.5, 1.36, 2.79), (-.42, 1.35, 2.76)], .04, steel)
        glow = mat('#19d5ff', .4, emit=9); w2 = lathe([(0, 0), (.44, 0)], glow, (0, 0, 1.0)); w2.scale = (1, 1.28, 1)
        l = bpy.data.lights.new('g', 'POINT'); l.energy = 130; l.color = (.05, .7, 1); l.shadow_soft_size = .2; lo = bpy.data.objects.new('g', l); bpy.context.collection.objects.link(lo); lo.location = (0, 0, 1.45)
        box(.93, -.2, 1.5, .1, .3, .42, black, .04); stage((0, .55, 1.7), 13.6, -30, 27, power=.55)
    if n == 'sauce-clip':
        for i in range(5): box(0, .35, .75 + i * .42, 4.2, .55, .09, black, .04, (-22, 0, 0))
        for x in (-2.12, 2.12): box(x, .38, 1.6, .16, .8, 2.7, mat('#3a3b41', .45), .07)
        for z in (.28, 2.92): box(0, .38, z, 4.4, .8, .18, mat('#3a3b41', .45), .07)
        cy = mat('#1fa3a8', .35, coat=.4)
        box(0, -.25, 1.62, .3, .9, .14, cy, .04); tubm = mat('#f5f3ee', .35)
        lathe([(.62, 1.42), (.86, 1.42), (.88, 1.47), (.86, 1.52), (.62, 1.52), (.6, 1.47), (.62, 1.42)], cy, (0, -1.35, 0)); box(0, -.55, 1.47, .5, .5, .1, cy, .04)
        lathe([(0, .86), (.46, .86), (.5, .92), (.62, 1.55), (.72, 1.58), (.72, 1.61), (.59, 1.61), (.47, .95), (0, .93)], tubm, (0, -1.35, 0)); lathe([(0, 1.4), (.55, 1.4)], mat('#b3170f', .12, coat=.8), (0, -1.35, .02))
        fr = noisy('#e9ad3d', '#f7cf6d', 5, .3, .7, .6, .2); box(.12, -1.2, 1.95, .15, .15, 1.35, fr, .025, (12, 16, 10)); box(-.12, -1.35, 1.85, .15, .15, 1.2, fr, .025, (-6, -20, 25)); stage((0, -.35, 1.55), 11.4, -26, 16, floor=False)
    if n == 'fry-holder':
        hold = mat('#25262c', .4); lathe([(0, 0), (.5, 0), (.55, .06), (.6, 1.1), (.55, 1.12), (0, 1.12)], hold);
        prism([(-1.0, -.62), (1.0, -.62), (1.12, .62), (-1.12, .62)], .12, hold, 1.12);
        for a in ((0, -.66, 2.1, .08, -8), (0, .66, 2.2, .08, 8)): box(a[0], a[1], 1.55, a[2], a[3], .85, hold, .03, (-a[4], 0, 0))
        for x in (-1.08, 1.08): box(x, 0, 1.55, .08, 1.35, .85, hold, .03, (0, 8 if x > 0 else -8, 0))
        rc = mat('#d92f22', .6); prism([(-.72, -.42), (.72, -.42), (.78, .42), (-.78, .42)], 1.05, rc, 1.25, .03)
        fr = [noisy('#e9ad3d', '#f7cf6d', 5, .3, .7, .6, .2), noisy('#dd9a2c', '#f3c45c', 5, .3, .7, .6, .2)]; random.seed(8)
        for i in range(46): box(random.uniform(-.62, .62), random.uniform(-.3, .3), random.uniform(2.1, 2.62), .13, .13, random.uniform(1.0, 1.5), fr[i % 2], .02, (random.uniform(-13, 13), random.uniform(-16, 16), random.uniform(0, 90)))
        stage((0, 0, 1.65), 11.4, -26, 14)
    if n == 'meat-claws':
        def claw(loc, rot, sg=1):
            gs = [tube([(-.75, 0, .05), (-.8, 0, .7), (0, 0, .98), (.8, 0, .7), (.75, 0, .05)], .13, black), box(0, 0, 0, 1.9, .3, .16, black, .07)]
            for i in range(6): x = -.78 + i * .312; gs.append(tube([(x, 0, 0), (x, .06, -.55), (x, -.14, -.8), (x, -.34, -1.0)], .05, steel))
            return group(gs, loc, rot)
        claw((-.95, -.1, 1.25), (28, 0, 14)); claw((1.2, .1, 1.25), (28, 0, -16));
        meat = noisy('#5a2314', '#a2512c', 3.5, .35, .65, .5, 1.0, .3); random.seed(5)
        blob([(.15 + random.uniform(-1.1, 1.1), -.75 + random.uniform(-.35, .45), .28 + random.uniform(-.05, .22), random.uniform(.3, .55), random.uniform(.2, .32), random.uniform(.2, .3), (0, 0, random.uniform(0, 180))) for i in range(22)], meat, .035, 3)
        cyl(.15, -.5, -.02, 2.35, .14, wood('#c9a272', '#a67c4d'), .04); stage((.15, -.2, .8), 13, -8, 24);
    if n == 'finger-covers':
        cs = ['#1fa3a8', '#f04e6b', '#ffb71f']
        for i, (x, y, a) in enumerate(((-1.15, .15, -8), (0, .35, 3), (1.15, .1, 10))):
            mm = mat(cs[i], .5); o = lathe([(.40, 0), (.45, 0), (.45, .06), (.40, .5), (.38, 1.1), (.33, 1.42), (.2, 1.6), (0, 1.66)], mm, (x, y, 0), (0, a, 0), solid=.03)
            for k in range(4): lathe([(.44 - .012 * k, .3 + k * .14), (.46 - .012 * k, .33 + k * .14), (.44 - .012 * k, .36 + k * .14)], mm, (x, y, 0), (0, a, 0))
        ch = noisy('#f07a12', '#ffa42b', 7, .35, .65, .85, .9); random.seed(12)
        for i in range(11): a = random.uniform(0, 360); x = random.uniform(-1.7, 1.7); y = -1.05 + random.uniform(-.45, .3); blob([(x + .17 * k * math.cos(R(a)), y + .17 * k * math.sin(R(a)), .15 + .05 * math.sin(k + i), .16, .16, .15) for k in range(-2, 3)], ch, .03, 2)
        stage((0, -.35, .7), 9.8, -14, 24)
    if n == 'shower-drink-holder':
        tile = mat('#dfeef0', .12, coat=.6);
        for i in range(-1, 2):
            for j in range(3): box(i * 1.02, .6, 1.18 + j * 1.02, .98, .12, .98, tile, .03)
        box(0, .66, 2.2, 3.1, .1, 3.1, mat('#ffffff', .8), 0)
        dk = mat('#23242a', .4); cyl(0, .47, 2.2, .5, .1, mat('#c8d6da', .15, trans=.5), .03, (90, 0, 0)); box(0, .3, 2.2, .7, .26, 1.0, dk, .1)
        lathe([(.5, 1.8), (.58, 1.8), (.58, 2.25), (.5, 2.25), (.5, 1.8)], dk, (0, -.42, 0)); lathe([(0, 1.74), (.5, 1.74), (.58, 1.8)], dk, (0, -.42, 0))
        cyl(0, -.42, 2.62, .46, 1.7, mat('#e8a81c', .25, .75), .07); cyl(0, -.42, 3.49, .4, .05, steel, .02); box(0, -.5, 3.525, .13, .26, .02, steel, .01); cyl(0, -.42, 2.75, .463, .55, white, 0)
        random.seed(2); wt = mat('#ffffff', .0, trans=1, ior=1.33)
        for i in range(0): a = random.uniform(math.pi, 2 * math.pi); ball(.462 * math.cos(a), -.42 + .462 * math.sin(a), random.uniform(2.35, 3.4), random.uniform(.012, .03), wt)
        stage((0, .2, 2.3), 12, -24, 6, floor=False)
    if n == 'pizza-pack':
        c = mat('#e5482c', .55); L = 2.7; tri = [(0, -1.45), (1.22, 1.05), (.7, 1.28), (0, 1.36), (-.7, 1.28), (-1.22, 1.05)]
        gs = [prism([(x * k, y * k) for x, y in tri], .12, c, z, .05) for z, k in ((0, .94), (.13, .98), (.26, 1.0), (.39, 1.0))]; prism(tri, .05, mat('#f7efe2', .5), .5, .02)
        cr = noisy('#c67a2f', '#e2a755', 4, .4, .7, .7, .3); ck = noisy('#f6c553', '#ef9f2f', 3, .4, .75, .4, .35, .3); pep = noisy('#a8241a', '#c5372a', 8, .4, .6, .4, .2, .3)
        prism([(x * .9, y * .86) for x, y in [(0, -1.4), (1.12, 1.0), (-1.12, 1.0)]], .1, ck, .56, .05); tube([(-1.0, .86, .68), (0, 1.12, .7), (1.0, .86, .68)], .15, cr)
        for x, y in ((0, -.45), (-.42, .3), (.42, .42), (.12, .02)): cyl(x, y, .68, .19, .05, pep, .02)
        stage((0, .15, .9), 11.6, -26, 32)
    if n == 'tortilla-blanket':
        t = noisy('#efd3a0', '#9a5420', 2.6, .5, .66, .95, .35); random.seed(6); N = 90; M2 = 30; vs = []; fs = []
        for j in range(M2 + 1):
            for i in range(N): a = 2 * math.pi * i / N; r = 2.05 * j / M2; x = r * math.cos(a); y = r * math.sin(a); vs.append((x, y, .06 + .16 * (r / 2.05) ** 2 * (math.sin(3 * a + .6) + .6 * math.sin(5 * a + 1.5) + .3 * math.sin(9 * a)) + .06 * math.sin(3 * x) * math.cos(2.4 * y)))
        for j in range(M2):
            for i in range(N): fs.append((j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i))
        me = bpy.data.meshes.new('t'); me.from_pydata(vs, [], fs); o = bpy.data.objects.new('t', me); bpy.context.collection.objects.link(o); me.materials.append(t); sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = .06; o.location = (0, .25, .3)
        for p in me.polygons: p.use_smooth = True
        o.rotation_euler = (R(12), 0, 0)
        pts = [(.09 + .062 * k * .35, 0) for k in range(1)]; sp = []; a = 0
        while a < 2 * math.pi * 3.6: r = .1 + .034 * a; sp.append((r * math.cos(a), r * math.sin(a))); a += .12
        ro = strip(sp, 2.5, .055, t); ro.rotation_euler = (0, 0, R(-52)); ro.location = (.55, -1.35, 1.0); ro.scale = (.8, .8, .8); stage((0, -.25, .55), 12.2, -12, 40)
    if n == 'mini-claw-machine':
        pk = mat('#ff5fa2', .32, coat=.4); wh = white
        box(0, 0, .55, 1.9, 1.7, 1.1, pk, .08); box(0, 0, 3.0, 1.9, 1.7, .5, pk, .08)
        for x in (-.88, .88):
            for y in (-.78, .78): box(x, y, 1.9, .1, .1, 1.9, pk, .03)
        for a in ((0, -.8, 1.66, .02), (0, .8, 1.66, .02)): box(a[0], a[1], 1.92, a[2], a[3], 1.7, mat('#ffffff', .02, trans=1, ior=1.02), 0)
        random.seed(9); cs = ['#ffce2b', '#35b7e8', '#f14b3a', '#46b75a', '#f3f1ec', '#8f6bea']
        for i in range(44): ball(random.uniform(-.68, .68), random.uniform(-.6, .6), 1.2 + random.uniform(0, .38), .16, mat(cs[i % 6], .3, coat=.5))
        cyl(.1, 0, 2.55, .025, .45, steel, 0); cyl(.1, 0, 2.3, .12, .14, steel, .03)
        for k in range(3): a = k * 2.094 + .4; tube([(.1 + .08 * math.cos(a), .08 * math.sin(a), 2.26), (.1 + .27 * math.cos(a), .27 * math.sin(a), 2.05), (.1 + .1 * math.cos(a), .1 * math.sin(a), 1.84)], .028, steel)
        box(0, -1.0, .92, 1.5, .5, .16, wh, .05); cyl(-.4, -1.02, 1.1, .03, .3, black, 0); ball(-.4, -1.02, 1.28, .1, red); cyl(.3, -1.02, 1.02, .11, .08, mat('#ffce2b', .3), .03); box(-.45, -.86, .4, .62, .04, .46, black, .04); box(.45, -.86, .45, .1, .04, .3, steel, .02)
        for i in range(7): ball(-.72 + i * .24, -.87, 3.0, .07, mat('#fff0b0', .3, emit=4))
        text('PLAY', 0, -.86, 2.98, .0001, wh, (90, 0, 0)); stage((0, 0, 1.65), 12.4, -26, 14)
    if n == 'wine-bottle-puzzle':
        w1 = wood('#c08a52', '#8a5a2d'); box(0, 0, .1, 2.4, 1.5, .2, w1, .04);
        for x in (-1.0, 1.0): box(x, 0, 1.0, .2, .5, 1.8, w1, .04)
        box(0, 0, 2.0, 2.4, 1.2, .2, w1, .04)
        gl = mat('#11351f', .06, trans=.55, coat=.6); lathe([(0, .22), (.5, .22), (.55, .28), (.55, 1.75), (.48, 2.05), (.22, 2.4), (.19, 2.5), (.19, 3.15), (0, 3.15)], gl); lathe([(.2, 2.72), (.22, 2.72), (.22, 3.18), (0, 3.2)], mat('#8e1f2e', .4)); cyl(0, 0, 1.15, .556, .8, mat('#f2ead8', .7), 0)
        rope = noisy('#caa36a', '#a87d44', 30, .4, .6, .9, .8); tube([(-1.12, 0, 1.6), (-.7, -.62, 1.75), (0, -.75, 1.3), (.7, -.62, 1.75), (1.12, 0, 1.6)], .05, rope); tube([(-1.12, -.05, 1.35), (-.5, -.75, .9), (.1, -.85, 1.1), (.5, -.72, .8), (1.12, -.05, 1.3)], .05, rope)
        lathe([(.17, -.04), (.23, -.04), (.23, .04), (.17, .04), (.17, -.04)], steel, (0, -.82, 1.28), (75, 0, 0)); ball(-.32, -.82, 1.05, .13, mat('#d92f22', .4)); stage((0, 0, 1.6), 12, -28, 14)
    if n == 'shot-roulette':
        cyl(0, 0, .16, 2.15, .3, wood('#8a4a25', '#5c2c13'), .06); cyl(0, 0, .33, 1.75, .06, black, .02);
        for k in range(16):
            a = 2 * math.pi * k / 16; vs = [(1.72 * math.cos(a + d), 1.72 * math.sin(a + d)) for d in (-.19, -.1, 0, .1, .19)] + [(.85 * math.cos(a + d), .85 * math.sin(a + d)) for d in (.19, 0, -.19)]; prism(vs, .03, mat('#c42a20' if k % 2 else '#17181c', .3, coat=.4), .355, 0)
            x, y = 1.93 * math.cos(a), 1.93 * math.sin(a); lathe([(0, .33), (.15, .33), (.2, .75), (.18, .75), (.135, .42), (0, .42)], mat('#c42a20', .05, trans=.8) if k % 2 else mat('#30333b', .05, trans=.6), (x, y, 0))
        lathe([(.0, .36), (.7, .36), (.6, .45), (.2, .55), (.14, .9), (.2, .98), (0, 1.05)], steel); [tube([(0, 0, .85), (.5 * math.cos(a), .5 * math.sin(a), .85)], .035, steel) for a in (0.3, 1.87, 3.44, 5.01)]; [ball(.5 * math.cos(a), .5 * math.sin(a), .85, .075, steel) for a in (0.3, 1.87, 3.44, 5.01)]; ball(1.05, -.55, .46, .085, white); stage((0, 0, .4), 12.2, -20, 36)
    if n == 'avocado-bowl':
        sk = noisy('#2e4a20', '#456a2a', 9, .35, .7, .45, .6, .3); fl = mat('#c9d878', .35, coat=.3); fl2 = mat('#eef0b0', .35, coat=.3)
        def shape(o):
            for v in o.data.vertices: y = v.co.y; v.co.x *= 1 - .2 * y; v.co.y = y * 1.32
        outer = lathe([(0, 0), (.5, 0), (.85, .16), (1.08, .5), (1.15, .95), (1.1, 1.02), (1.05, 1.0)], sk); shape(outer)
        inner = lathe([(1.07, 1.0), (1.02, 1.01), (.98, .97), (.88, .55), (.6, .28), (0, .2)], fl); shape(inner)
        gu = noisy('#8fae3a', '#b8cc5c', 5, .35, .7, .5, .9, .2); random.seed(4); blob([(random.uniform(-.55, .55), random.uniform(-.9, .55), .98 + random.uniform(-.02, .12), .28, .28, .13) for i in range(26)] + [(0, -.1, .85, .85, 1.05, .2)], gu, .035, 3)
        for i in range(12): box(random.uniform(-.6, .6), random.uniform(-.95, .5), 1.24, .09, .07, .06, red if i % 2 else mat('#3d8a35', .5), .015, (random.uniform(0, 60), 0, random.uniform(0, 90)))
        ch = noisy('#e9b24a', '#f4cd77', 6, .3, .7, .6, .25)
        for x, y, z, rx, ry, rz in ((-.35, .3, 1.55, 64, 6, 20), (.3, .42, 1.58, 60, -10, -24)): c = prism([(0, -.62), (.6, .42), (-.6, .42)], .05, ch, 0, .015); c.location = (x, y, z); c.rotation_euler = (R(rx), R(ry), R(rz))
        stage((0, .05, .85), 10.6, -32, 28)
    if n == 'desk-punching-bag':
        lathe([(0, 0), (.85, 0), (.85, .08), (.6, .2), (.2, .3), (.12, .34), (0, .34)], black);
        lathe([(.075 + .035 * (i % 2), .34 + i * .045) for i in range(30)], steel); lathe([(0, 1.62), (.3, 1.64), (.46, 1.74), (.5, 1.95), (.5, 2.5)], red);
        ball(0, 0, 2.45, .82, mat('#d92f22', .28, coat=.7), (1, 1, 1.12)); [lathe([(.822 * math.sin(R(a)), .92 * math.cos(R(a))) for a in range(12, 170, 3)], None) for _ in ()]
        for k in range(6): a = k * math.pi / 6; o = lathe([(.815, -.012), (.828, 0), (.815, .012)], mat('#8f160d', .5), (0, 0, 2.45), (90, 0, math.degrees(a))); o.scale = (1, 1.12, 1)
        cyl(0, 0, 3.36, .16, .06, black, .02); 
        stage((0, 0, 1.7), 12.6, -20, 10)
    if n == 'dance-button':
        cyl(0, 0, .22, 1.5, .44, black, .1); lathe([(1.12, .44), (1.4, .44), (1.4, .5), (1.12, .5), (1.12, .44)], mat('#ffffff', .4, emit=1.6));
        lathe([(0, 1.12), (.45, 1.09), (.8, .98), (1.02, .8), (1.08, .6), (1.08, .42), (0, .42)], mat('#ff2a2a', .22, coat=.8, emit=.5)); random.seed(3); cs = ['#ffce2b', '#35b7e8', '#ff6fb0', '#46b75a', '#ffffff']
        for i in range(46): a = random.random() * 6.283; r = random.uniform(1.6, 2.1); box(r * math.cos(a), r * math.sin(a), random.uniform(.03, 1.5), .16, .09, .012, mat(cs[i % 5], .4), 0, (random.uniform(0, 90), random.uniform(0, 90), random.uniform(0, 180)))
        ball(1.35, 1.3, 2.25, .62, None) if 0 else None; stage((0, 0, .75), 11.4, -18, 26)
    s.render.filepath = f'/home/claude/render/out/{n}.png'; t = time.time(); bpy.ops.render.render(write_still=True); print(n, round(time.time() - t), 's', flush=True)


ALL = 'yodeling-pickle umbrella-hat baguette-slippers toilet-golf emergency-underpants giant-gummy-bear bacon-bandages toilet-night-light sauce-clip fry-holder meat-claws finger-covers shower-drink-holder pizza-pack tortilla-blanket mini-claw-machine wine-bottle-puzzle shot-roulette avocado-bowl desk-punching-bag dance-button'.split()
if __name__ == '__main__':
    import traceback
    a = sys.argv[1:]; w, smp = int(a[0]), int(a[1])
    for q in a[2:] or ALL:
        try: go(q, w, smp)
        except Exception: print('FAILED', q); traceback.print_exc()
